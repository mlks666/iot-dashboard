import argparse
import json
import random
import threading
import time

import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
PORT = 1883
DEVICE_COUNT = 50
PUBLISH_INTERVAL = 2

stop_event = threading.Event()


def simulate_device(device_number):
    device_id = f"device_{device_number}"
    client = mqtt.Client(client_id=device_id)

    try:
        client.connect(BROKER, PORT, 60)
        client.loop_start()
        while not stop_event.is_set():
            payload = {
                "device_id": device_id,
                "temperature": round(random.uniform(20.0, 35.0), 2),
                "humidity": round(random.uniform(40.0, 70.0), 2),
            }
            result = client.publish(
                f"iot/device/{device_id}/telemetry",
                json.dumps(payload),
            )
            if result.rc != mqtt.MQTT_ERR_SUCCESS:
                print(f"Publish failed: {device_id} (return code: {result.rc})")
            stop_event.wait(PUBLISH_INTERVAL)
    except Exception as exc:
        print(f"Device simulation failed for {device_id}: {exc}")
    finally:
        client.loop_stop()
        client.disconnect()


def main(duration_seconds=None):
    stop_event.clear()
    threads = [
        threading.Thread(
            target=simulate_device,
            args=(device_number,),
            name=f"device-{device_number}",
        )
        for device_number in range(1, DEVICE_COUNT + 1)
    ]

    print(f"Started {DEVICE_COUNT} concurrent devices. Press Ctrl+C to stop.")
    started_threads = []
    try:
        for thread in threads:
            thread.start()
            started_threads.append(thread)

        if duration_seconds is not None:
            stop_event.wait(duration_seconds)
            stop_event.set()
        for thread in started_threads:
            thread.join()
    except KeyboardInterrupt:
        print("\nStopping simulated devices...")
        stop_event.set()
        for thread in started_threads:
            thread.join()
    finally:
        stop_event.set()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="模拟 50 台 MQTT 设备并发上报")
    parser.add_argument(
        "--duration-seconds",
        type=float,
        help="运行指定秒数后自动停止；不指定则持续运行直到 Ctrl+C",
    )
    args = parser.parse_args()
    main(args.duration_seconds)
