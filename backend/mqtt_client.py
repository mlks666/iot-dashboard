import asyncio
import json
import os

import paho.mqtt.client as mqtt

import database


def on_connect(client, userdata, flags, rc):
    print(f"✅ 后端成功连接 MQTT Broker (返回码: {rc})")
    client.subscribe(os.getenv("MQTT_TOPIC", "iot/device/+/telemetry"))


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        device_id = payload.get("device_id")
        temp = payload.get("temperature")
        hum = payload.get("humidity")

        if not device_id or temp is None or hum is None:
            raise ValueError("消息必须包含 device_id、temperature 和 humidity")

        loop = userdata
        asyncio.run_coroutine_threadsafe(
            process_data(device_id, temp, hum), loop
        )
    except Exception as e:
        print(f"❌ 处理 MQTT 消息出错: {e}")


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
                sql = (
                    "INSERT INTO telemetry "
                    "(device_id, temperature, humidity) VALUES (%s, %s, %s)"
                )
                await cur.execute(sql, (device_id, temp, hum))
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
