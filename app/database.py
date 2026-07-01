from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from pydantic_settings import BaseSettings

# 1. Load configuration from our .env file securely
class Settings(BaseSettings):
    DATABASE_URL: str
    REDIS_URL: str
    SECRET_KEY: str

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

# 2. Create the master Asynchronous Database Engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,          # This logs raw SQL to your terminal so you can trace bugs!
    pool_pre_ping=True  # Automatically tests connection health before sending queries
)

# 3. Create a Session Factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# 4. Create the Dependency Helper function
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
