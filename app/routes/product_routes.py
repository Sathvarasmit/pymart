from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database import get_db
from app.models import Product
from app.schemas.product import ProductCreateSchema, ProductResponseSchema

router = APIRouter()

@router.post("/", response_model=ProductResponseSchema, status_code=status.HTTP_201_CREATED)
async def create_product(product_data: ProductCreateSchema, db: AsyncSession = Depends(get_db)):
    new_product = Product(
        title=product_data.title,
        description=product_data.description,
        price=product_data.price,
        stock=product_data.stock,
        image_url=product_data.image_url
    )
    db.add(new_product)
    await db.commit()
    await db.refresh(new_product)
    return new_product


@router.get("/", response_model=list[ProductResponseSchema])
async def get_all_products(
    db: AsyncSession = Depends(get_db),
    search: str | None = Query(None, description="Search products by title"),
    min_price: float | None = Query(None, description="Filter by minimum price"),
    max_price: float | None = Query(None, description="Filter by maximum price")
):
    query = select(Product)

    if search:
        query = query.where(Product.title.ilike(f"%{search}%"))
    if min_price is not None:
        query = query.where(Product.price >= min_price)
    if max_price is not None:
        query = query.where(Product.price <= max_price)

    result = await db.execute(query)
    return result.scalars().all()
