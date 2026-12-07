import os
from pathlib import Path

import aiomysql
import redis.asyncio as aioredis
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))

mysql_pool = None
redis_client = None


async def init_db():
    global mysql_pool, redis_client

    mysql_pool = await aiomysql.create_pool(
        host=os.getenv("MYSQL_HOST"),
        port=int(os.getenv("MYSQL_PORT")),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        db=os.getenv("MYSQL_DB"),
        autocommit=True,
    )
    redis_client = aioredis.Redis(
        host=os.getenv("REDIS_HOST"),
        port=int(os.getenv("REDIS_PORT")),
        decode_responses=True,
    )
    try:
        await redis_client.ping()
    except Exception:
        mysql_pool.close()
        await mysql_pool.wait_closed()
        mysql_pool = None
        await redis_client.aclose()
        redis_client = None
        raise

    print("✅ 成功连接 MySQL 和 Redis")


async def close_db():
    global mysql_pool, redis_client

    if redis_client is not None:
        await redis_client.aclose()
        redis_client = None
    if mysql_pool is not None:
        mysql_pool.close()
        await mysql_pool.wait_closed()
        mysql_pool = None
