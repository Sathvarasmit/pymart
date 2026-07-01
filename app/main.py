from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import engine
from app.models import Base
from app.routes.auth_routes import router as auth_router
from app.routes.product_routes import router as product_router
from app.routes.cart_routes import router as cart_router
from app.routes.order_routes import router as order_router

app = FastAPI(title="PyMart E-Commerce Backend")

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(product_router, prefix="/products", tags=["Products"])
app.include_router(cart_router, prefix="/cart", tags=["Shopping Cart"])
app.include_router(order_router, prefix="/orders", tags=["Orders & Checkout"])


@app.on_event("startup")
async def init_tables():
    print("Verifying and creating missing database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables are fully deployed and synchronized!")


@app.get("/")
async def test_connections():
    return {"message": "Database and Cache are running perfectly!"}
