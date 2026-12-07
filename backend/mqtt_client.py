import asyncio
import json
import os

import paho.mqtt.client as mqtt

import database


def on_connect(client, userdata, flags, rc):
    print(f"✅ 后端成功连接 MQTT Broker (返回码: {rc})")
    client.subscribe(os.getenv("MQTT_TOPIC", "iot/device/+/telemetry"))
    client.subscribe("$SYS/brokers/+/clients/+/disconnected")


def on_message(client, userdata, msg):
    try:
        if msg.topic.startswith("$SYS/brokers/") and msg.topic.endswith("/disconnected"):
            topic_parts = msg.topic.split("/")
            if len(topic_parts) == 6 and topic_parts[3] == "clients":
                client_id = topic_parts[4]
                asyncio.run_coroutine_threadsafe(
                    mark_device_offline(client_id), userdata
                )
            return

        payload = json.loads(msg.payload.decode())
        device_id = payload.get("device_id")
        temp = payload.get("temperature")
        hum = payload.get("humidity")

        if not device_id or temp is None or hum is None:
            raise ValueError("消息必须包含 device_id、temperature 和 humidity")
        temp = float(temp)
        hum = float(hum)

        asyncio.run_coroutine_threadsafe(
            process_data(device_id, temp, hum), userdata
        )
    except Exception as e:
        print(f"❌ 处理 MQTT 消息出错: {e}")


async def mark_device_offline(device_id):
    try:
        if database.redis_client is None or database.mysql_pool is None:
            raise RuntimeError("数据库连接尚未初始化")

        await database.redis_client.delete(f"device:{device_id}:online")
        async with database.mysql_pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "UPDATE devices SET status = 'offline' WHERE id = %s",
                    (device_id,),
                )
        print(f"设备离线: {device_id}")
    except Exception as e:
        print(f"❌ 更新设备离线状态出错: {e}")


async def process_data(device_id, temp, hum):
    try:
        if database.redis_client is None or database.mysql_pool is None:
            raise RuntimeError("数据库连接尚未初始化")

        await database.redis_client.hset(
            f"device:{device_id}:latest",
            mapping={"temperature": temp, "humidity": hum},
        )
        await database.redis_client.setex(f"device:{device_id}:online", 10, "1")

        async with database.mysql_pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "INSERT INTO devices (id, name, status) "
                    "VALUES (%s, %s, 'online') "
                    "ON DUPLICATE KEY UPDATE status = 'online'",
                    (device_id, device_id),
                )
                sql = (
                    "INSERT INTO telemetry "
                    "(device_id, temperature, humidity) VALUES (%s, %s, %s)"
                )
                await cur.execute(sql, (device_id, temp, hum))

                if temp > 28.0:
                    alert_msg = f"温度过高: {temp}℃"
                    await cur.execute(
                        "INSERT INTO alerts (device_id, alert_type, message) "
                        "VALUES (%s, %s, %s)",
                        (device_id, "HIGH_TEMP", alert_msg),
                    )
                    print(f"⚠️ 触发告警: {alert_msg} (设备: {device_id})")
    except Exception as e:
        print(f"❌ 数据落库出错: {e}")


def start_mqtt(loop):
    client = mqtt.Client(client_id="backend_fastapi_subscriber", userdata=loop)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(
        os.getenv("MQTT_BROKER", "127.0.0.1"),
        int(os.getenv("MQTT_PORT", "1883")),
        60,
    )
    client.loop_start()
    return client
