import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.category import Category
from app.models.product import Product, ProductVariant, ProductImage


def get_category_by_slug(db: Session, slug: str):
    return db.scalar(
        select(Category).where(
            Category.slug == slug,
            Category.is_active.is_(True),
        )
    )


def get_product_query():
    return select(Product).options(
        selectinload(Product.category),
        selectinload(Product.variants),
        selectinload(Product.images),
    )


def get_public_product(db: Session, slug: str):
    return db.scalar(
        get_product_query().where(
            Product.slug == slug,
            Product.is_active.is_(True),
        )
    )


def serialize_category(category: Category):
    return {
        "id": str(category.id),
        "parent_id": str(category.parent_id) if category.parent_id else None,
        "name": category.name,
        "slug": category.slug,
        "description": category.description,
        "image_url": category.image_url,
        "sort_order": category.sort_order,
        "is_active": category.is_active,
    }


def serialize_product(product: Product):
    active_variants = [v for v in product.variants if v.is_active]
    prices = [v.price for v in active_variants]
    compare_prices = [
        v.compare_at_price for v in active_variants if v.compare_at_price is not None
    ]
    stock = sum(v.stock_quantity for v in active_variants)

    images = sorted(
        product.images,
        key=lambda image: (not image.is_primary, image.sort_order),
    )
    primary_image = next(
        (image for image in images if image.is_primary),
        None,
    )

    return {
        "id": str(product.id),
        "category_id": str(product.category_id),
        "category_name": product.category.name if product.category else None,
        "name": product.name,
        "slug": product.slug,
        "description": product.description,
        "brand": product.brand,
        "badge": product.badge,
        "is_featured": product.is_featured,
        "is_active": product.is_active,
        "price": min(prices) if prices else None,
        "compare_at_price": min(compare_prices) if compare_prices else None,
        "stock_quantity": stock,
        "is_available": stock > 0 and bool(active_variants),
        "primary_image_url": primary_image.image_url if primary_image else None,
        "images": [
            {
                "id": str(image.id),
                "image_url": image.image_url,
                "alt_text": image.alt_text,
                "sort_order": image.sort_order,
                "is_primary": image.is_primary,
            }
            for image in images
        ],
        "variants": [
            {
                "id": str(variant.id),
                "sku": variant.sku,
                "name": variant.name,
                "attributes": variant.attributes or {},
                "price": variant.price,
                "compare_at_price": variant.compare_at_price,
                "stock_quantity": variant.stock_quantity,
                "is_active": variant.is_active,
            }
            for variant in active_variants
        ],
        "created_at": product.created_at,
        "updated_at": product.updated_at,
    }


def list_public_categories(db: Session):
    categories = db.scalars(
        select(Category)
        .where(Category.is_active.is_(True))
        .order_by(Category.sort_order, Category.name)
    ).all()
    return [serialize_category(category) for category in categories]


def list_public_products(
    db: Session,
    page: int = 1,
    page_size: int = 12,
    q: str | None = None,
    category_slug: str | None = None,
    brand: str | None = None,
    min_price: float | None = None,
    max_price: float | None = None,
    in_stock: bool = False,
    sort: str = "newest",
):
    price_query = (
        select(func.min(ProductVariant.price))
        .where(
            ProductVariant.product_id == Product.id,
            ProductVariant.is_active.is_(True),
        )
        .correlate(Product)
        .scalar_subquery()
    )

    stock_query = (
        select(func.coalesce(func.sum(ProductVariant.stock_quantity), 0))
        .where(
            ProductVariant.product_id == Product.id,
            ProductVariant.is_active.is_(True),
        )
        .correlate(Product)
        .scalar_subquery()
    )

    query = (
        get_product_query()
        .join(Product.category)
        .where(
            Product.is_active.is_(True),
            Category.is_active.is_(True),
        )
    )

    if q:
        pattern = f"%{q.strip()}%"
        query = query.where(
            Product.name.ilike(pattern)
            | Product.description.ilike(pattern)
            | Product.brand.ilike(pattern)
        )

    if category_slug:
        query = query.where(Category.slug == category_slug)

    if brand:
        query = query.where(Product.brand.ilike(brand.strip()))

    if min_price is not None:
        query = query.where(price_query >= min_price)

    if max_price is not None:
        query = query.where(price_query <= max_price)

    if in_stock:
        query = query.where(stock_query > 0)

    total = (
        db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
        or 0
    )

    if sort == "price_asc":
        query = query.order_by(price_query.asc().nulls_last())
    elif sort == "price_desc":
        query = query.order_by(price_query.desc().nulls_last())
    elif sort == "popular":
        query = query.order_by(
            Product.is_featured.desc(),
            Product.created_at.desc(),
        )
    else:
        query = query.order_by(Product.created_at.desc())

    products = (
        db.scalars(query.offset((page - 1) * page_size).limit(page_size)).unique().all()
    )

    return {
        "items": [serialize_product(product) for product in products],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
    }


def create_category(db: Session, payload: dict):
    if db.scalar(select(Category.id).where(Category.slug == payload["slug"])):
        raise ValueError("A category with this slug already exists.")

    parent_id = payload.get("parent_id")
    if parent_id:
        parent = db.get(Category, parent_id)
        if not parent or not parent.is_active:
            raise ValueError("An active parent category is required.")

    category = Category(**payload)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def create_product(db: Session, payload: dict):
    category = db.get(Category, payload["category_id"])
    if not category or not category.is_active:
        raise ValueError("An active category is required.")

    if db.scalar(select(Product.id).where(Product.slug == payload["slug"])):
        raise ValueError("A product with this slug already exists.")

    variant_data = payload.pop("variants")
    if not variant_data:
        raise ValueError("A product must have at least one variant.")

    if payload.get("is_active") and not any(
        variant.get("is_active", True) for variant in variant_data
    ):
        raise ValueError("An active product must have at least one active variant.")

    image_data = payload.pop("images", [])

    skus = [variant["sku"] for variant in variant_data]
    if len(skus) != len(set(skus)):
        raise ValueError("Variant SKUs must be unique.")

    existing_skus = db.scalars(
        select(ProductVariant.sku).where(ProductVariant.sku.in_(skus))
    ).all()

    if existing_skus:
        raise ValueError(f"SKU already exists: {existing_skus[0]}")

    if sum(1 for image in image_data if image.get("is_primary")) > 1:
        raise ValueError("Only one product image can be primary.")

    product = Product(**payload)
    product.variants = [ProductVariant(**variant) for variant in variant_data]
    product.images = [ProductImage(**image) for image in image_data]

    db.add(product)
    db.commit()
    db.refresh(product)
    return product
