import json
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
import jwt

from app.database import get_db
from app.models import Product
from app.schemas.cart import CartItemSchema, DetailedCartResponseSchema
from app.security import JWT_SECRET_KEY, ALGORITHM
from app.cache import redis_client

router = APIRouter()


async def get_current_user_uuid(request: Request) -> str:
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not logged in. Please log in to manage your cart."
        )
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session token.")
        return user_id
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or invalid.")


@router.post("/add")
async def add_to_cart(item: CartItemSchema, user_id: str = Depends(get_current_user_uuid)):
    redis_key = f"cart:{user_id}"

    existing_cart_raw = await redis_client.get(redis_key)
    cart = json.loads(existing_cart_raw) if existing_cart_raw else {}

    cart[str(item.product_id)] = item.quantity

    await redis_client.set(redis_key, json.dumps(cart))
    return {"message": "Cart updated successfully", "current_cart": cart}


@router.get("/", response_model=DetailedCartResponseSchema)
async def get_cart(
    user_id: str = Depends(get_current_user_uuid),
    db: AsyncSession = Depends(get_db)
):
    redis_key = f"cart:{user_id}"
    cart_raw = await redis_client.get(redis_key)

    if not cart_raw:
        return {"total_cart_price": 0.0, "items": []}

    cart_data = json.loads(cart_raw)
    detailed_items = []
    total_cart_price = 0.0

    for prod_id_str, quantity in cart_data.items():
        result = await db.execute(select(Product).where(Product.id == int(prod_id_str)))
        product = result.scalars().first()

        if product:
            item_total = product.price * quantity
            total_cart_price += item_total
            detailed_items.append({
                "product_id": product.id,
                "title": product.title,
                "price": product.price,
                "image_url": product.image_url,
                "quantity": quantity,
                "item_total_price": item_total
            })

    return {"total_cart_price": total_cart_price, "items": detailed_items}
