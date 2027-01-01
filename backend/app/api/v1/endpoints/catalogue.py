import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import HttpUrl
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import require_admin
from app.core.database import get_db
from app.models.category import Category
from app.models.product import Product, ProductVariant, ProductImage
from app.models.user import User
from app.schemas.catalogue import (
    CategoryCreate,
    CategoryUpdate,
    ProductCreate,
    ProductUpdate,
    VariantCreate,
    VariantUpdate,
    ProductImageCreate,
)
from app.services.catalogue import (
    create_category,
    create_product,
    get_product_query,
    get_public_product,
    list_public_categories,
    list_public_products,
    serialize_category,
    serialize_product,
)

router = APIRouter()


# ---------------- PAYLOAD HELPERS ----------------


def convert_urls(value):
    if isinstance(value, HttpUrl):
        return str(value)

    if isinstance(value, dict):
        return {key: convert_urls(item) for key, item in value.items()}

    if isinstance(value, list):
        return [convert_urls(item) for item in value]

    return value


def payload_dict(model, **kwargs):
    return convert_urls(model.model_dump(**kwargs))


# ---------------- PUBLIC CATEGORY APIs ----------------


@router.get("/categories", tags=["Categories"])
def get_categories(db: Session = Depends(get_db)):
    return {"categories": list_public_categories(db)}


@router.get("/categories/{slug}", tags=["Categories"])
def get_category(
    slug: str,
    db: Session = Depends(get_db),
):
    category = db.scalar(
        select(Category).where(
            Category.slug == slug,
            Category.is_active.is_(True),
        )
    )

    if not category:
        raise HTTPException(404, "Category not found.")

    return {"category": serialize_category(category)}


# ---------------- ADMIN CATEGORY APIs ----------------


@router.post(
    "/admin/categories",
    status_code=status.HTTP_201_CREATED,
    tags=["Admin Categories"],
)
def admin_create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        category = create_category(
            db,
            payload_dict(payload),
        )

        return {"category": serialize_category(category)}

    except ValueError as exc:
        db.rollback()
        raise HTTPException(409, str(exc))

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "Category conflicts with existing data.",
        )


@router.patch(
    "/admin/categories/{category_id}",
    tags=["Admin Categories"],
)
def admin_update_category(
    category_id: uuid.UUID,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = db.get(Category, category_id)

    if not category:
        raise HTTPException(404, "Category not found.")

    changes = payload_dict(
        payload,
        exclude_unset=True,
    )

    if "parent_id" in changes and changes["parent_id"]:
        if changes["parent_id"] == category.id:
            raise HTTPException(
                400,
                "A category cannot be its own parent.",
            )

        parent = db.get(Category, changes["parent_id"])

        if not parent:
            raise HTTPException(
                404,
                "Parent category not found.",
            )

    for key, value in changes.items():
        setattr(category, key, value)

    try:
        db.commit()
        db.refresh(category)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "Category slug or parent relationship conflicts.",
        )

    return {"category": serialize_category(category)}


@router.delete(
    "/admin/categories/{category_id}",
    tags=["Admin Categories"],
)
def admin_archive_category(
    category_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    category = db.get(Category, category_id)

    if not category:
        raise HTTPException(404, "Category not found.")

    category.is_active = False
    db.commit()

    return {
        "success": True,
        "message": "Category deactivated.",
    }


# ---------------- PUBLIC PRODUCT APIs ----------------


@router.get("/products", tags=["Products"])
def get_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=100),
    q: str | None = Query(None, max_length=160),
    category_slug: str | None = Query(None, max_length=140),
    brand: str | None = Query(None, max_length=120),
    min_price: float | None = Query(None, ge=0),
    max_price: float | None = Query(None, ge=0),
    in_stock: bool = False,
    sort: str = Query(
        "newest",
        pattern="^(newest|price_asc|price_desc|popular)$",
    ),
    db: Session = Depends(get_db),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            422,
            "Minimum price cannot exceed maximum price.",
        )

    return list_public_products(
        db=db,
        page=page,
        page_size=page_size,
        q=q,
        category_slug=category_slug,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        sort=sort,
    )


@router.get("/products/{slug}", tags=["Products"])
def get_product(
    slug: str,
    db: Session = Depends(get_db),
):
    product = get_public_product(db, slug)

    if not product:
        raise HTTPException(404, "Product not found.")

    return {"product": serialize_product(product)}


# ---------------- ADMIN PRODUCT APIs ----------------


@router.post(
    "/admin/products",
    status_code=status.HTTP_201_CREATED,
    tags=["Admin Products"],
)
def admin_create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        product = create_product(
            db,
            payload_dict(payload),
        )

        return {"product": serialize_product(product)}

    except ValueError as exc:
        db.rollback()
        raise HTTPException(400, str(exc))

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "Product slug or SKU already exists.",
        )


@router.patch(
    "/admin/products/{product_id}",
    tags=["Admin Products"],
)
def admin_update_product(
    product_id: uuid.UUID,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    product = db.scalar(get_product_query().where(Product.id == product_id))

    if not product:
        raise HTTPException(404, "Product not found.")

    changes = payload_dict(
        payload,
        exclude_unset=True,
    )


    if "category_id" in changes:
        category = db.get(Category, changes["category_id"])
        if not category:
            raise HTTPException(404, "Category not found.")

    if changes.get("is_active") is True:
        active_variant_exists = db.scalar(
            select(ProductVariant.id)
            .where(
                ProductVariant.product_id == product.id,
                ProductVariant.is_active.is_(True),
            )
            .limit(1)
        )

        if not active_variant_exists:
            raise HTTPException(
                409,
                "A product needs at least one active variant before activation.",
            )

    for key, value in changes.items():
        setattr(product, key, value)

    try:
        db.commit()
        db.refresh(product)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "Product slug conflicts with existing data.",
        )

    return {"product": serialize_product(product)}


@router.delete(
    "/admin/products/{product_id}",
    tags=["Admin Products"],
)
def admin_archive_product(
    product_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(404, "Product not found.")

    product.is_active = False
    db.commit()

    return {
        "success": True,
        "message": "Product deactivated.",
    }


# ---------------- ADMIN VARIANT APIs ----------------


@router.post(
    "/admin/products/{product_id}/variants",
    status_code=status.HTTP_201_CREATED,
    tags=["Admin Product Variants"],
)
def admin_add_variant(
    product_id: uuid.UUID,
    payload: VariantCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(404, "Product not found.")

    variant = ProductVariant(
        product_id=product_id,
        **payload_dict(payload),
    )

    db.add(variant)

    try:
        db.commit()
        db.refresh(variant)

    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This SKU already exists.")

    return {
        "variant": {
            "id": str(variant.id),
            "sku": variant.sku,
            "name": variant.name,
            "attributes": variant.attributes,
            "price": variant.price,
            "compare_at_price": variant.compare_at_price,
            "stock_quantity": variant.stock_quantity,
            "is_active": variant.is_active,
        }
    }


@router.patch(
    "/admin/products/{product_id}/variants/{variant_id}",
    tags=["Admin Product Variants"],
)
def admin_update_variant(
    product_id: uuid.UUID,
    variant_id: uuid.UUID,
    payload: VariantUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    variant = db.scalar(
        select(ProductVariant).where(
            ProductVariant.id == variant_id,
            ProductVariant.product_id == product_id,
        )
    )

    if not variant:
        raise HTTPException(404, "Variant not found.")

    changes = payload_dict(
        payload,
        exclude_unset=True,
    )

    for key, value in changes.items():
        setattr(variant, key, value)

    if (
        variant.compare_at_price is not None
        and variant.compare_at_price < variant.price
    ):
        db.rollback()
        raise HTTPException(
            422,
            "Compare-at price cannot be lower than price.",
        )

    try:
        db.commit()
        db.refresh(variant)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "SKU conflicts with existing data.",
        )

    return {
        "variant": {
            "id": str(variant.id),
            "sku": variant.sku,
            "name": variant.name,
            "attributes": variant.attributes,
            "price": variant.price,
            "compare_at_price": variant.compare_at_price,
            "stock_quantity": variant.stock_quantity,
            "is_active": variant.is_active,
        }
    }


# ---------------- ADMIN PRODUCT IMAGE APIs ----------------


@router.post(
    "/admin/products/{product_id}/images",
    status_code=status.HTTP_201_CREATED,
    tags=["Admin Product Images"],
)
def admin_add_product_image(
    product_id: uuid.UUID,
    payload: ProductImageCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    product = db.get(Product, product_id)

    if not product:
        raise HTTPException(404, "Product not found.")

    if payload.is_primary:
        for image in product.images:
            image.is_primary = False

    image = ProductImage(
        product_id=product_id,
        **payload_dict(payload),
    )

    db.add(image)

    try:
        db.commit()
        db.refresh(image)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "Product image conflicts with existing data.",
        )

    return {
        "image": {
            "id": str(image.id),
            "image_url": image.image_url,
            "alt_text": image.alt_text,
            "sort_order": image.sort_order,
            "is_primary": image.is_primary,
        }
    }


@router.delete(
    "/admin/products/{product_id}/images/{image_id}",
    tags=["Admin Product Images"],
)
def admin_delete_product_image(
    product_id: uuid.UUID,
    image_id: uuid.UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    image = db.scalar(
        select(ProductImage).where(
            ProductImage.id == image_id,
            ProductImage.product_id == product_id,
        )
    )

    if not image:
        raise HTTPException(
            404,
            "Product image not found.",
        )

    db.delete(image)
    db.commit()

    return {
        "success": True,
        "message": "Product image removed.",
    }
