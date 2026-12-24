"""One live query for all active products, without the previous 500-product cap."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Category, Product, Variant

def active_catalog(db: Session) -> list[dict]:
    query = (
        select(Product, Category.name, Variant)
        .join(Category, Category.id == Product.category_id)
        .outerjoin(Variant, Variant.product_id == Product.id)
        .where(Product.active.is_(True))
        .order_by(Product.id.desc(), Variant.id.asc())
    )
    result: dict[int, dict] = {}
    for product, category, variant in db.execute(query):
        if product.id not in result:
            result[product.id] = dict(
                id=product.id, name=product.name, category_id=product.category_id,
                category=category, description=product.description, price=product.price,
                image=product.image, active=product.active, variants=[],
            )
        if variant is not None:
            result[product.id]["variants"].append(dict(
                id=variant.id, size=variant.size, color=variant.color, stock=variant.stock,
            ))
    return list(result.values())
