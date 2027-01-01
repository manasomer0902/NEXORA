import uuid

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.category import Category
from app.models.product import Product
from app.models.storefront import NewsletterSubscriber, StorefrontConfig
from app.services.catalogue import serialize_product


def get_storefront_config(db: Session):
    return db.get(StorefrontConfig, 1)


def save_storefront_config(db: Session, payload: dict):
    config = db.get(StorefrontConfig, 1)

    if config is None:
        config = StorefrontConfig(id=1)
        db.add(config)

    for field, value in payload.items():
        if value is not None or field in {"announcement", "promotion"}:
            setattr(config, field, value)

    db.commit()
    db.refresh(config)
    return config


def serialize_storefront(db: Session):
    config = get_storefront_config(db)

    categories = db.scalars(
        select(Category)
        .where(
            Category.is_active.is_(True),
            Category.parent_id.is_(None),
        )
        .order_by(Category.sort_order, Category.name)
    ).all()

    category_data = [
        {
            "id": str(category.id),
            "parent_id": None,
            "name": category.name,
            "slug": category.slug,
            "description": category.description,
            "image_url": category.image_url,
            "sort_order": category.sort_order,
            "is_active": category.is_active,
        }
        for category in categories
    ]

    if config is None:
        return {
            "announcement": None,
            "hero_banners": [],
            "categories": category_data,
            "sections": [],
            "promotion": None,
            "testimonials": [],
        }

    sections = []

    for section in sorted(
        config.sections or [],
        key=lambda item: item.get("sort_order", 0),
    ):
        if not section.get("is_active", True):
            continue

        raw_ids = section.get("product_ids", [])
        product_ids = []

        for value in raw_ids:
            try:
                product_ids.append(uuid.UUID(str(value)))
            except (TypeError, ValueError, AttributeError):
                continue

        products = []

        if product_ids:
            product_rows = (
                db.scalars(
                    select(Product)
                    .options(
                        selectinload(Product.category),
                        selectinload(Product.variants),
                        selectinload(Product.images),
                    )
                    .where(
                        Product.id.in_(product_ids),
                        Product.is_active.is_(True),
                    )
                )
                .unique()
                .all()
            )

            by_id = {str(product.id): product for product in product_rows}

            for product_id in product_ids:
                product = by_id.get(str(product_id))
                if product:
                    products.append(serialize_product(product))

        sections.append({**section, "products": products})

    return {
        "announcement": (
            config.announcement
            if config.announcement and config.announcement.get("is_active", True)
            else None
        ),
        "hero_banners": sorted(
            [
                banner
                for banner in (config.hero_banners or [])
                if banner.get("is_active", True)
            ],
            key=lambda item: item.get("sort_order", 0),
        ),
        "categories": category_data,
        "sections": sections,
        "promotion": (
            config.promotion
            if config.promotion and config.promotion.get("is_active", True)
            else None
        ),
        "testimonials": sorted(
            [
                item
                for item in (config.testimonials or [])
                if item.get("is_active", True)
            ],
            key=lambda item: item.get("sort_order", 0),
        ),
    }


def subscribe_newsletter(db: Session, email: str):
    normalized_email = email.strip().lower()
    subscriber = db.scalar(
        select(NewsletterSubscriber).where(
            NewsletterSubscriber.email == normalized_email
        )
    )

    if subscriber:
        if not subscriber.is_active:
            subscriber.is_active = True
            subscriber.subscribed_at = datetime.now(timezone.utc)
            subscriber.unsubscribed_at = None
    else:
        subscriber = NewsletterSubscriber(email=normalized_email)
        db.add(subscriber)

    db.commit()

    return {
        "success": True,
        "message": "Subscription request received.",
    }
