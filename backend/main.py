import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def health_check():
    return {"status": "ok"}


@app.get("/api/stat")
async def get_stat():
    online_device_ids = set()
    async for key in database.redis_client.scan_iter(match="device:*:online"):
        online_device_ids.add(key[len("device:"):-len(":online")])

    async with database.mysql_pool.acquire() as conn:
        async with conn.cursor() as cur:
            if online_device_ids:
                placeholders = ", ".join(["%s"] * len(online_device_ids))
                await cur.execute(
                    "UPDATE devices SET status = 'offline' "
                    f"WHERE (status <> 'offline' OR status IS NULL) "
                    f"AND id NOT IN ({placeholders})",
                    tuple(online_device_ids),
                )
            else:
                await cur.execute(
                    "UPDATE devices SET status = 'offline' "
                    "WHERE status <> 'offline' OR status IS NULL"
                )
            await cur.execute("SELECT COUNT(*) FROM devices")
            total_count = (await cur.fetchone())[0]

    return {
        "total_devices": total_count,
        "online_devices": len(online_device_ids),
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


@app.get("/api/alerts")
async def get_alerts():
    async with database.mysql_pool.acquire() as conn:
        async with conn.cursor() as cur:
            sql = (
                "SELECT device_id, alert_type, message, created_at FROM alerts "
                "ORDER BY created_at DESC LIMIT 20"
            )
            await cur.execute(sql)
            rows = await cur.fetchall()

    alerts = [
        {
            "device_id": row[0],
            "type": row[1],
            "message": row[2],
            "time": str(row[3]),
        }
        for row in rows
    ]
    return {"data": alerts}
