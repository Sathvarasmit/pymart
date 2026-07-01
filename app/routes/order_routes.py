import json
import razorpay
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
import os
from dotenv import load_dotenv

from app.database import get_db
from app.models import Order, OrderItem, Product
from app.schemas.order import OrderResponseSchema, PaymentVerifySchema
from app.routes.cart_routes import get_current_user_uuid
from app.cache import redis_client

load_dotenv()

RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")

client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

router = APIRouter()


@router.post("/checkout", response_model=OrderResponseSchema, status_code=status.HTTP_201_CREATED)
async def process_checkout(
    user_id: str = Depends(get_current_user_uuid),
    db: AsyncSession = Depends(get_db)
):
    redis_key = f"cart:{user_id}"
    cart_raw = await redis_client.get(redis_key)
    if not cart_raw:
        raise HTTPException(status_code=400, detail="Cannot checkout. Your shopping cart is empty!")

    cart = json.loads(cart_raw)
    total_amount = 0.0
    order_items_to_create = []

    for prod_id_str, quantity in cart.items():
        product_result = await db.execute(select(Product).where(Product.id == int(prod_id_str)))
        product = product_result.scalars().first()

        if not product:
            raise HTTPException(status_code=404, detail=f"Product with ID {prod_id_str} no longer exists.")
        if product.stock < quantity:
            raise HTTPException(status_code=400, detail=f"Insufficient stock for '{product.title}'.")

        product.stock -= quantity
        total_amount += product.price * quantity

        order_items_to_create.append(OrderItem(
            product_id=product.id,
            quantity=quantity,
            price_at_purchase=product.price
        ))

    try:
        rzp_order = client.order.create(data={
            "amount": int(total_amount * 100),
            "currency": "INR",
            "payment_capture": 1
        })
        rzp_order_id = rzp_order["id"]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Razorpay Gateway Error: {str(e)}"
        )

    new_order = Order(
        user_id=user_id,
        total_amount=total_amount,
        payment_status="Pending",
        razorpay_order_id=rzp_order_id
    )
    db.add(new_order)
    await db.flush()

    for item in order_items_to_create:
        item.order_id = new_order.id
        db.add(item)

    await db.commit()

    result = await db.execute(
        select(Order).where(Order.id == new_order.id).options(selectinload(Order.items))
    )
    order_with_items = result.scalars().first()

    await redis_client.delete(redis_key)
    return order_with_items


@router.post("/verify-payment")
async def verify_payment(payment_details: PaymentVerifySchema, db: AsyncSession = Depends(get_db)):
    try:
        client.utility.verify_payment_signature({
            'razorpay_order_id': payment_details.razorpay_order_id,
            'razorpay_payment_id': payment_details.razorpay_payment_id,
            'razorpay_signature': payment_details.razorpay_signature
        })

        result = await db.execute(
            select(Order).where(Order.razorpay_order_id == payment_details.razorpay_order_id)
        )
        order = result.scalars().first()

        if not order:
            raise HTTPException(status_code=404, detail="Corresponding order not found.")

        order.payment_status = "Paid"
        await db.commit()

        return {"status": "Success", "message": "Payment verified and order finalized successfully!"}

    except razorpay.errors.SignatureVerificationError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Security Violation: Payment signature verification failed!"
        )
