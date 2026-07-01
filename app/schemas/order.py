from pydantic import BaseModel
from datetime import datetime

class OrderItemResponseSchema(BaseModel):
    id: int
    product_id: int | None
    quantity: int
    price_at_purchase: float

    class Config:
        from_attributes = True

class OrderResponseSchema(BaseModel):
    id: int
    user_id: str
    total_amount: float
    payment_status: str
    razorpay_order_id: str | None
    created_at: datetime
    items: list[OrderItemResponseSchema]

    class Config:
        from_attributes = True

class PaymentVerifySchema(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
