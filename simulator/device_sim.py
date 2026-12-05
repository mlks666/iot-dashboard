import time
import json
import random
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "iot/device/device_001/telemetry"
CLIENT_ID = "simulator_device_001"

client = mqtt.Client(client_id=CLIENT_ID)

try:
    print(f"正在连接到 {BROKER}:{PORT} ...")
    client.connect(BROKER, PORT, 60)
    client.loop_start()
    print("✅ 成功连接到 EMQX！开始发送数据...")
    
    while True:
        payload = {
            "device_id": "device_001",
            "temperature": round(random.uniform(20.0, 30.0), 2),
            "humidity": round(random.uniform(40.0, 70.0), 2),
            "timestamp": time.time()
        }
        client.publish(TOPIC, json.dumps(payload))
        print(f"🚀 发布: {payload}")
        time.sleep(3)

except KeyboardInterrupt:
    print("\n🛑 模拟器已停止。")
    client.loop_stop()
    client.disconnect()
except Exception as e:
    print(f"❌ 发生错误: {e}")