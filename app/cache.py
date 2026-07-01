import redis.asyncio as aioredis
from app.database import settings

# Initialize the Asynchronous Redis Client Pool
redis_client = aioredis.from_url(
    settings.REDIS_URL, 
    encoding="utf-8", 
    decode_responses=True
)

async def check_cache_connection():
    try:
        await redis_client.ping()
        print("Redis/Memurai Cache Pool connected flawlessly!")
        return True
    except Exception as e:
        print(f"Redis Connection Failure: {e}")
        return False
