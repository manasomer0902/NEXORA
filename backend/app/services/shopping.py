import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.inventory import Inventory
from app.models.product import Product, ProductVariant
from app.models.shopping import Cart, CartItem, Wishlist, WishlistItem

MAX_CART_QUANTITY = 99


def get_or_create_cart(db: Session, user_id: uuid.UUID) -> Cart:
    cart = db.scalar(
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(
            selectinload(Cart.items)
            .joinedload(CartItem.variant)
            .joinedload(ProductVariant.product)
        )
    )

    if cart:
        return cart

    cart = Cart(user_id=user_id)
    db.add(cart)
    db.flush()
    return cart


def get_or_create_wishlist(db: Session, user_id: uuid.UUID) -> Wishlist:
    wishlist = db.scalar(
        select(Wishlist)
        .where(Wishlist.user_id == user_id)
        .options(
            selectinload(Wishlist.items)
            .joinedload(WishlistItem.product)
            .selectinload(Product.variants),
            selectinload(Wishlist.items)
            .joinedload(WishlistItem.product)
            .selectinload(Product.images),
        )
    )

    if wishlist:
        return wishlist

    wishlist = Wishlist(user_id=user_id)
    db.add(wishlist)
    db.flush()
    return wishlist


def get_available_variant(
    db: Session,
    variant_id: uuid.UUID,
    lock: bool = False,
) -> tuple[ProductVariant, int]:
    query = (
        select(ProductVariant)
        .join(ProductVariant.product)
        .where(
            ProductVariant.id == variant_id,
            ProductVariant.is_active.is_(True),
            Product.is_active.is_(True),
        )
        .options(joinedload(ProductVariant.product).selectinload(Product.images))
    )

    if lock:
        query = query.with_for_update(of=ProductVariant)

    variant = db.scalar(query)

    if not variant:
        raise ValueError("This product option is unavailable.")

    inventory_query = select(Inventory).where(Inventory.variant_id == variant.id)

    if lock:
        inventory_query = inventory_query.with_for_update()

    inventory = db.scalar(inventory_query)

    if not inventory:
        raise ValueError("Inventory information is unavailable.")

    return variant, inventory.available_quantity


def serialize_cart_item(item: CartItem) -> dict:
    variant = item.variant
    product = variant.product

    images = sorted(
        product.images,
        key=lambda image: (not image.is_primary, image.sort_order),
    )

    primary_image = next(
        (image for image in images if image.is_primary),
        None,
    )

    price = Decimal(variant.price)

    compare_price = (
        Decimal(variant.compare_at_price)
        if variant.compare_at_price is not None
        else None
    )

    return {
        "id": item.id,
        "product_id": product.id,
        "product_name": product.name,
        "product_slug": product.slug,
        "variant_id": variant.id,
        "variant_name": variant.name,
        "sku": variant.sku,
        "attributes": variant.attributes or {},
        "image_url": primary_image.image_url if primary_image else None,
        "unit_price": float(price),
        "compare_at_price": (
            float(compare_price) if compare_price is not None else None
        ),
        "quantity": item.quantity,
        "available_quantity": (
            item.variant.inventory.available_quantity if item.variant.inventory else 0
        ),
        "line_total": float(price * item.quantity),
    }


def serialize_cart(db: Session, cart: Cart) -> dict:
    items = (
        db.scalars(
            select(CartItem)
            .where(CartItem.cart_id == cart.id)
            .options(
                joinedload(CartItem.variant)
                .joinedload(ProductVariant.product)
                .selectinload(Product.images),
                joinedload(CartItem.variant).joinedload(ProductVariant.inventory),
            )
            .order_by(CartItem.created_at)
        )
        .unique()
        .all()
    )

    serialized = [serialize_cart_item(item) for item in items]

    return {
        "id": cart.id,
        "items": serialized,
        "item_count": sum(item["quantity"] for item in serialized),
        "subtotal": round(
            sum(item["line_total"] for item in serialized),
            2,
        ),
    }


def get_cart(db: Session, user_id: uuid.UUID) -> dict:
    cart = get_or_create_cart(db, user_id)
    db.commit()
    return serialize_cart(db, cart)


def add_cart_item(
    db: Session,
    user_id: uuid.UUID,
    variant_id: uuid.UUID,
    quantity: int,
) -> dict:
    cart = get_or_create_cart(db, user_id)

    variant, available = get_available_variant(
        db,
        variant_id,
        lock=True,
    )

    existing = db.scalar(
        select(CartItem)
        .where(
            CartItem.cart_id == cart.id,
            CartItem.variant_id == variant.id,
        )
        .with_for_update()
    )

    new_quantity = quantity + (existing.quantity if existing else 0)

    if new_quantity > MAX_CART_QUANTITY:
        raise ValueError("A cart item cannot exceed 99 units.")

    if new_quantity > available:
        raise ValueError(f"Only {available} units are currently available.")

    if existing:
        existing.quantity = new_quantity
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                variant_id=variant.id,
                quantity=quantity,
            )
        )

    db.commit()
    db.refresh(cart)
    return serialize_cart(db, cart)


def update_cart_item(
    db: Session,
    user_id: uuid.UUID,
    item_id: uuid.UUID,
    quantity: int,
) -> dict:
    cart = get_or_create_cart(db, user_id)

    item = db.scalar(
        select(CartItem)
        .where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
        .with_for_update()
    )

    if not item:
        raise ValueError("Cart item not found.")

    _, available = get_available_variant(
        db,
        item.variant_id,
        lock=True,
    )

    if quantity > available:
        raise ValueError(f"Only {available} units are currently available.")

    item.quantity = quantity
    db.commit()
    return serialize_cart(db, cart)


def remove_cart_item(
    db: Session,
    user_id: uuid.UUID,
    item_id: uuid.UUID,
) -> dict:
    cart = get_or_create_cart(db, user_id)

    item = db.scalar(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
    )

    if not item:
        raise ValueError("Cart item not found.")

    db.delete(item)
    db.commit()
    return serialize_cart(db, cart)


def clear_cart(db: Session, user_id: uuid.UUID) -> dict:
    cart = get_or_create_cart(db, user_id)

    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete(
        synchronize_session=False
    )

    db.commit()
    return serialize_cart(db, cart)


def merge_guest_cart(
    db: Session,
    user_id: uuid.UUID,
    guest_items: list,
) -> dict:
    cart = get_or_create_cart(db, user_id)

    combined: dict[uuid.UUID, int] = {}

    for item in guest_items:
        combined[item.variant_id] = combined.get(item.variant_id, 0) + item.quantity

    for variant_id, guest_quantity in combined.items():
        variant, available = get_available_variant(
            db,
            variant_id,
            lock=True,
        )

        existing = db.scalar(
            select(CartItem)
            .where(
                CartItem.cart_id == cart.id,
                CartItem.variant_id == variant.id,
            )
            .with_for_update()
        )

        current_quantity = existing.quantity if existing else 0
        merged_quantity = current_quantity + guest_quantity

        if merged_quantity > MAX_CART_QUANTITY:
            raise ValueError(f"Combined quantity for {variant.sku} exceeds 99.")

        if merged_quantity > available:
            raise ValueError(f"Only {available} units of {variant.sku} are available.")

        if existing:
            existing.quantity = merged_quantity
        else:
            db.add(
                CartItem(
                    cart_id=cart.id,
                    variant_id=variant.id,
                    quantity=guest_quantity,
                )
            )

    db.commit()
    return serialize_cart(db, cart)


def get_wishlist(db: Session, user_id: uuid.UUID) -> dict:
    wishlist = get_or_create_wishlist(db, user_id)

    items = (
        db.scalars(
            select(WishlistItem)
            .where(WishlistItem.wishlist_id == wishlist.id)
            .options(
                joinedload(WishlistItem.product).selectinload(Product.variants),
                joinedload(WishlistItem.product).selectinload(Product.images),
            )
            .order_by(WishlistItem.created_at.desc())
        )
        .unique()
        .all()
    )

    serialized = []

    for item in items:
        product = item.product

        active_variants = [variant for variant in product.variants if variant.is_active]

        prices = [variant.price for variant in active_variants]

        images = sorted(
            product.images,
            key=lambda image: (not image.is_primary, image.sort_order),
        )

        primary_image = next(
            (image for image in images if image.is_primary),
            None,
        )

        serialized.append(
            {
                "id": item.id,
                "product_id": product.id,
                "product_name": product.name,
                "product_slug": product.slug,
                "price": float(min(prices)) if prices else None,
                "image_url": (primary_image.image_url if primary_image else None),
                "is_available": (product.is_active and bool(active_variants)),
            }
        )

    db.commit()

    return {
        "id": wishlist.id,
        "items": serialized,
        "item_count": len(serialized),
    }


def add_wishlist_item(
    db: Session,
    user_id: uuid.UUID,
    product_id: uuid.UUID,
) -> dict:
    wishlist = get_or_create_wishlist(db, user_id)

    product = db.scalar(
        select(Product).where(
            Product.id == product_id,
            Product.is_active.is_(True),
        )
    )

    if not product:
        raise ValueError("Product is unavailable.")

    existing = db.scalar(
        select(WishlistItem).where(
            WishlistItem.wishlist_id == wishlist.id,
            WishlistItem.product_id == product_id,
        )
    )

    if not existing:
        db.add(
            WishlistItem(
                wishlist_id=wishlist.id,
                product_id=product_id,
            )
        )

    db.commit()
    return get_wishlist(db, user_id)


def merge_guest_wishlist(
    db: Session,
    user_id: uuid.UUID,
    product_ids: list[uuid.UUID],
) -> dict:
    wishlist = get_or_create_wishlist(db, user_id)

    unique_product_ids = list(dict.fromkeys(product_ids))

    if not unique_product_ids:
        db.commit()
        return get_wishlist(db, user_id)

    existing_ids = set(
        db.scalars(
            select(WishlistItem.product_id).where(
                WishlistItem.wishlist_id == wishlist.id,
                WishlistItem.product_id.in_(unique_product_ids),
            )
        ).all()
    )

    products = db.scalars(
        select(Product).where(
            Product.id.in_(unique_product_ids),
            Product.is_active.is_(True),
        )
    ).all()

    active_ids = {product.id for product in products}

    unavailable_ids = set(unique_product_ids) - active_ids

    if unavailable_ids:
        raise ValueError("One or more guest wishlist products are unavailable.")

    for product_id in unique_product_ids:
        if product_id not in existing_ids:
            db.add(
                WishlistItem(
                    wishlist_id=wishlist.id,
                    product_id=product_id,
                )
            )

    db.commit()
    return get_wishlist(db, user_id)


def remove_wishlist_item(
    db: Session,
    user_id: uuid.UUID,
    product_id: uuid.UUID,
) -> dict:
    wishlist = get_or_create_wishlist(db, user_id)

    item = db.scalar(
        select(WishlistItem).where(
            WishlistItem.wishlist_id == wishlist.id,
            WishlistItem.product_id == product_id,
        )
    )

    if not item:
        raise ValueError("Wishlist item not found.")

    db.delete(item)
    db.commit()
    return get_wishlist(db, user_id)


def clear_wishlist(db: Session, user_id: uuid.UUID) -> dict:
    wishlist = get_or_create_wishlist(db, user_id)

    db.query(WishlistItem).filter(WishlistItem.wishlist_id == wishlist.id).delete(
        synchronize_session=False
    )

    db.commit()
    return get_wishlist(db, user_id)
