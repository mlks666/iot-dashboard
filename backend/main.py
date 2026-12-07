import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

import database
from mqtt_client import start_mqtt


@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.init_db()
    mqtt_client = None
    try:
        mqtt_client = start_mqtt(asyncio.get_running_loop())
        yield
    finally:
        if mqtt_client is not None:
            mqtt_client.disconnect()
            mqtt_client.loop_stop()
        await database.close_db()


app = FastAPI(title="IoT Dashboard API", lifespan=lifespan)


@app.get("/")
async def health_check():
    return {"status": "ok"}


@app.get("/api/stat")
async def get_stat():
    online_count = 0
    async for _ in database.redis_client.scan_iter(match="device:*:online"):
        online_count += 1

    async with database.mysql_pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT COUNT(*) FROM devices")
            total_count = (await cur.fetchone())[0]

    return {
        "total_devices": total_count,
        "online_devices": online_count,
    }


@app.get("/api/history/{device_id}")
async def get_history(device_id: str):
    async with database.mysql_pool.acquire() as conn:
        async with conn.cursor() as cur:
            sql = (
                "SELECT temperature, humidity, recorded_at FROM telemetry "
                "WHERE device_id = %s ORDER BY recorded_at DESC LIMIT 50"
            )
            await cur.execute(sql, (device_id,))
            rows = await cur.fetchall()

    history = [
        {"temperature": row[0], "humidity": row[1], "time": str(row[2])}
        for row in rows
    ]
    return {"device_id": device_id, "data": history}
