import hashlib
import hmac
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import settings
from app.models.user import User
from app.models.checkout import (
    CustomerAddress,
    CheckoutSettings,
    Coupon,
    CheckoutQuote,
    Order,
    OrderItem,
    Payment,
)
from app.models.inventory import Inventory, InventoryMovement
from app.models.order_lifecycle import OrderStatusHistory
from app.models.product import Product, ProductVariant
from app.models.shopping import Cart, CartItem

CENT = Decimal("0.01")


def money(value) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def now_utc():
    return datetime.now(timezone.utc)


def get_settings(db: Session) -> CheckoutSettings:
    config = db.get(CheckoutSettings, 1)
    if not config:
        raise ValueError("Checkout settings have not been configured.")
    return config


def serialize_address(address: CustomerAddress) -> dict:
    return {
        "id": str(address.id),
        "full_name": address.full_name,
        "phone": address.phone,
        "address_line1": address.address_line1,
        "address_line2": address.address_line2,
        "landmark": address.landmark,
        "city": address.city,
        "state": address.state,
        "postal_code": address.postal_code,
        "pincode": address.postal_code,
        "country": address.country,
        "is_default": address.is_default,
    }


def list_addresses(db: Session, user_id: uuid.UUID) -> list[dict]:
    addresses = db.scalars(
        select(CustomerAddress)
        .where(CustomerAddress.user_id == user_id)
        .order_by(
            CustomerAddress.is_default.desc(),
            CustomerAddress.created_at.desc(),
        )
    ).all()
    return [serialize_address(address) for address in addresses]


def create_address(db: Session, user_id: uuid.UUID, payload: dict) -> dict:
    payload = dict(payload)

    if payload.get("is_default"):
        db.query(CustomerAddress).filter(CustomerAddress.user_id == user_id).update(
            {"is_default": False}
        )

    existing = db.scalar(
        select(CustomerAddress.id).where(CustomerAddress.user_id == user_id)
    )
    if not existing:
        payload["is_default"] = True

    address = CustomerAddress(user_id=user_id, **payload)
    db.add(address)
    db.commit()
    db.refresh(address)
    return serialize_address(address)


def update_address(
    db: Session,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
    payload: dict,
) -> dict:
    address = db.scalar(
        select(CustomerAddress).where(
            CustomerAddress.id == address_id,
            CustomerAddress.user_id == user_id,
        )
    )
    if not address:
        raise ValueError("Address not found.")

    if payload.get("is_default"):
        db.query(CustomerAddress).filter(
            CustomerAddress.user_id == user_id,
            CustomerAddress.id != address_id,
        ).update({"is_default": False})

    for key, value in payload.items():
        setattr(address, key, value)

    db.commit()
    db.refresh(address)
    return serialize_address(address)


def delete_address(
    db: Session,
    user_id: uuid.UUID,
    address_id: uuid.UUID,
):
    address = db.scalar(
        select(CustomerAddress).where(
            CustomerAddress.id == address_id,
            CustomerAddress.user_id == user_id,
        )
    )
    if not address:
        raise ValueError("Address not found.")

    was_default = address.is_default
    db.delete(address)
    db.flush()

    if was_default:
        replacement = db.scalar(
            select(CustomerAddress)
            .where(CustomerAddress.user_id == user_id)
            .order_by(CustomerAddress.created_at.desc())
            .limit(1)
        )
        if replacement:
            replacement.is_default = True

    db.commit()
    return {"success": True}


def get_checkout_config(db: Session) -> dict:
    config = get_settings(db)

    shipping_methods = [
        method for method in config.shipping_methods if method.get("is_active", True)
    ]

    payment_methods = []

    for method in config.payment_methods:
        if not method.get("is_active", True):
            continue

        method_id = str(method.get("id", method.get("code", ""))).lower()

        # Never advertise Razorpay when the backend gateway is disabled.
        if method_id == "razorpay" and not settings.RAZORPAY_ENABLED:
            continue

        payment_methods.append(method)

    return {
        "currency": config.currency,
        "minimum_order_amount": float(config.minimum_order_amount),
        "standard_shipping_fee": float(config.standard_shipping_fee),
        "free_shipping_threshold": float(config.free_shipping_threshold),
        "tax_rate_percent": float(config.tax_rate_percent),
        "quote_expiry_minutes": config.quote_expiry_minutes,
        "return_window_days": config.return_window_days,
        "shipping_methods": shipping_methods,
        "payment_methods": payment_methods,
    }


def calculate_coupon(
    db: Session,
    coupon_code: str | None,
    subtotal: Decimal,
) -> tuple[Coupon | None, Decimal]:
    if not coupon_code:
        return None, Decimal("0.00")

    coupon = db.scalar(
        select(Coupon)
        .where(
            Coupon.code == coupon_code.strip().upper(),
            Coupon.is_active.is_(True),
        )
        .with_for_update()
    )

    if not coupon:
        raise ValueError("This coupon code is invalid or inactive.")

    now = now_utc()

    if coupon.starts_at and coupon.starts_at > now:
        raise ValueError("This coupon is not active yet.")

    if coupon.expires_at and coupon.expires_at <= now:
        raise ValueError("This coupon has expired.")

    if coupon.usage_limit and coupon.usage_count >= coupon.usage_limit:
        raise ValueError("This coupon has reached its usage limit.")

    if subtotal < coupon.minimum_order_amount:
        raise ValueError(
            f"Minimum order amount for this coupon is ₹{coupon.minimum_order_amount}."
        )

    if coupon.discount_type == "percentage":
        discount = subtotal * coupon.discount_value / Decimal("100")
        if coupon.maximum_discount is not None:
            discount = min(discount, coupon.maximum_discount)
    elif coupon.discount_type == "fixed":
        discount = coupon.discount_value
    else:
        raise ValueError("Coupon configuration is invalid.")

    return coupon, min(money(discount), subtotal)


def get_cart_for_checkout(db: Session, user_id: uuid.UUID):
    cart = db.scalar(select(Cart).where(Cart.user_id == user_id))

    if not cart:
        raise ValueError("Your cart is empty.")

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
            .with_for_update()
        )
        .unique()
        .all()
    )

    if not items:
        raise ValueError("Your cart is empty.")

    return items


def calculate_quote(
    db: Session,
    user_id: uuid.UUID,
    *,
    address_id: uuid.UUID,
    shipping_method_id: str,
    payment_method: str,
    coupon_code: str | None,
) -> dict:
    config = get_settings(db)

    address = db.scalar(
        select(CustomerAddress).where(
            CustomerAddress.id == address_id,
            CustomerAddress.user_id == user_id,
        )
    )
    if not address:
        raise ValueError("Select a valid delivery address.")

    shipping_method = next(
        (
            method
            for method in config.shipping_methods
            if str(method.get("id")) == str(shipping_method_id)
            and method.get("is_active", True)
        ),
        None,
    )
    if not shipping_method:
        raise ValueError("Selected shipping method is unavailable.")

    allowed_payments = {
        str(method.get("id"))
        for method in config.payment_methods
        if method.get("is_active", True)
    }
    if payment_method not in allowed_payments:
        raise ValueError("Selected payment method is unavailable.")

    if payment_method == "razorpay" and not settings.RAZORPAY_ENABLED:
        raise ValueError("Online payments are temporarily unavailable.")

    items = get_cart_for_checkout(db, user_id)
    subtotal = Decimal("0.00")
    snapshots = []

    for item in items:
        variant = item.variant
        product = variant.product
        inventory = variant.inventory

        if not product.is_active or not variant.is_active or not inventory:
            raise ValueError(f"{product.name} is currently unavailable.")

        available = inventory.quantity_on_hand - inventory.reserved_quantity
        if item.quantity > available:
            raise ValueError(f"Only {available} units of {product.name} are available.")

        price = money(variant.price)
        line_total = money(price * item.quantity)
        subtotal += line_total

        images = sorted(
            product.images,
            key=lambda image: (not image.is_primary, image.sort_order),
        )
        primary_image = next(
            (image for image in images if image.is_primary),
            None,
        )

        snapshots.append(
            {
                "product_id": str(product.id),
                "variant_id": str(variant.id),
                "product_name": product.name,
                "product_slug": product.slug,
                "variant_name": variant.name,
                "sku": variant.sku,
                "attributes": variant.attributes or {},
                "image_url": primary_image.image_url if primary_image else None,
                "unit_price": str(price),
                "quantity": item.quantity,
                "line_total": str(line_total),
            }
        )

    subtotal = money(subtotal)

    if subtotal < config.minimum_order_amount:
        raise ValueError(f"Minimum order amount is ₹{config.minimum_order_amount}.")

    coupon, discount = calculate_coupon(db, coupon_code, subtotal)

    shipping_amount = money(
        Decimal(
            str(
                shipping_method.get(
                    "price",
                    config.standard_shipping_fee,
                )
            )
        )
    )

    if subtotal >= config.free_shipping_threshold:
        shipping_amount = Decimal("0.00")

    shipping_amount = money(shipping_amount)

    taxable_amount = max(Decimal("0.00"), subtotal - discount)
    tax_amount = money(taxable_amount * config.tax_rate_percent / Decimal("100"))
    total = money(taxable_amount + shipping_amount + tax_amount)

    quote = CheckoutQuote(
        user_id=user_id,
        address_snapshot=serialize_address(address),
        items_snapshot=snapshots,
        shipping_method_id=str(shipping_method_id),
        payment_method=payment_method,
        coupon_id=coupon.id if coupon else None,
        subtotal=subtotal,
        shipping_amount=shipping_amount,
        discount_amount=discount,
        tax_amount=tax_amount,
        total_amount=total,
        expires_at=now_utc() + timedelta(minutes=config.quote_expiry_minutes),
    )

    db.add(quote)
    db.commit()
    db.refresh(quote)

    return {
        "id": str(quote.id),
        "quote_id": str(quote.id),
        "currency": config.currency,
        "subtotal": float(subtotal),
        "shipping_amount": float(shipping_amount),
        "discount_amount": float(discount),
        "tax_amount": float(tax_amount),
        "total_amount": float(total),
        "expires_at": quote.expires_at.isoformat(),
        "coupon_code": coupon.code if coupon else None,
    }


def create_razorpay_order(order: Order) -> dict:
    amount_paise = int(
        (money(order.total_amount) * Decimal("100")).quantize(Decimal("1"))
    )

    response = httpx.post(
        "https://api.razorpay.com/v1/orders",
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
        json={
            "amount": amount_paise,
            "currency": order.currency,
            "receipt": order.order_number,
            "notes": {
                "nexora_order_id": str(order.id),
                "order_number": order.order_number,
            },
        },
        timeout=20,
    )

    response.raise_for_status()
    return response.json()


def place_order(
    db: Session,
    user_id: uuid.UUID,
    quote_id: uuid.UUID,
) -> dict:
    quote = db.scalar(
        select(CheckoutQuote)
        .where(
            CheckoutQuote.id == quote_id,
            CheckoutQuote.user_id == user_id,
        )
        .with_for_update()
    )

    if not quote:
        raise ValueError("Checkout quote not found.")

    if quote.consumed_at:
        raise ValueError("This checkout quote has already been used.")

    if quote.expires_at <= now_utc():
        raise ValueError("Your checkout quote has expired. Please calculate again.")

    config = get_settings(db)

    cart = db.scalar(select(Cart).where(Cart.user_id == user_id))
    if not cart:
        raise ValueError("Your cart is empty.")

    cart_items = (
        db.scalars(
            select(CartItem)
            .where(CartItem.cart_id == cart.id)
            .options(
                joinedload(CartItem.variant)
                .joinedload(ProductVariant.product)
                .selectinload(Product.images),
            )
            .with_for_update()
        )
        .unique()
        .all()
    )

    if not cart_items:
        raise ValueError("Your cart is empty.")

    live_snapshots = []
    locked_inventory = []

    for item in cart_items:
        variant = db.scalar(
            select(ProductVariant)
            .where(ProductVariant.id == item.variant_id)
            .with_for_update()
        )
        if not variant or not variant.is_active:
            raise ValueError("A product in your cart is unavailable.")

        product = db.get(Product, variant.product_id)
        if not product or not product.is_active:
            raise ValueError("A product in your cart is unavailable.")

        inventory = db.scalar(
            select(Inventory)
            .where(Inventory.variant_id == variant.id)
            .with_for_update()
        )
        if not inventory:
            raise ValueError("Inventory information is unavailable.")

        available = inventory.quantity_on_hand - inventory.reserved_quantity
        if item.quantity > available:
            raise ValueError(f"Only {available} units of {product.name} are available.")

        price = money(variant.price)
        line_total = money(price * item.quantity)

        images = sorted(
            product.images,
            key=lambda image: (not image.is_primary, image.sort_order),
        )
        primary_image = next(
            (image for image in images if image.is_primary),
            None,
        )

        live_snapshots.append(
            {
                "product_id": str(product.id),
                "variant_id": str(variant.id),
                "product_name": product.name,
                "product_slug": product.slug,
                "variant_name": variant.name,
                "sku": variant.sku,
                "attributes": variant.attributes or {},
                "image_url": primary_image.image_url if primary_image else None,
                "unit_price": str(price),
                "quantity": item.quantity,
                "line_total": str(line_total),
            }
        )
        locked_inventory.append((inventory, item.quantity, variant))

    if live_snapshots != quote.items_snapshot:
        raise ValueError("Your cart or product prices changed. Please recalculate.")

    address_id = quote.address_snapshot.get("id")
    address = db.scalar(
        select(CustomerAddress).where(
            CustomerAddress.user_id == user_id,
            CustomerAddress.id == uuid.UUID(str(address_id)),
        )
    )
    if not address:
        raise ValueError("Your saved delivery address is no longer available.")

    customer = db.execute(
        select(User.full_name, User.email).where(User.id == user_id)
    ).one()

    coupon = None
    if quote.coupon_id:
        coupon = db.scalar(
            select(Coupon).where(Coupon.id == quote.coupon_id).with_for_update()
        )

        if not coupon or not coupon.is_active:
            raise ValueError("The coupon is no longer available.")

        current_time = now_utc()

        if coupon.starts_at and coupon.starts_at > current_time:
            raise ValueError("The coupon is not active yet.")

        if coupon.expires_at and coupon.expires_at <= current_time:
            raise ValueError("The coupon has expired.")

        if coupon.usage_limit and coupon.usage_count >= coupon.usage_limit:
            raise ValueError("The coupon has reached its usage limit.")

    order_number = f"NXR-{now_utc():%Y%m%d}-{uuid.uuid4().hex[:8].upper()}"
    is_cod = quote.payment_method == "cod"

    order = Order(
        user_id=user_id,
        quote_id=quote.id,
        order_number=order_number,
        status="confirmed" if is_cod else "pending_payment",
        payment_status="pending",
        payment_method=quote.payment_method,
        currency=config.currency,
        customer_snapshot={
            "full_name": customer.full_name,
            "email": customer.email,
        },
        shipping_address_snapshot=quote.address_snapshot,
        subtotal=quote.subtotal,
        shipping_amount=quote.shipping_amount,
        discount_amount=quote.discount_amount,
        tax_amount=quote.tax_amount,
        total_amount=quote.total_amount,
        coupon_code=coupon.code if coupon else None,
        confirmed_at=now_utc() if is_cod else None,
    )
    db.add(order)
    db.flush()

    db.add(
        OrderStatusHistory(
            order_id=order.id,
            old_status=None,
            new_status=order.status,
            changed_by=None,
            note="Order placed.",
        )
    )

    for snapshot in live_snapshots:
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=uuid.UUID(snapshot["product_id"]),
                variant_id=uuid.UUID(snapshot["variant_id"]),
                product_name=snapshot["product_name"],
                product_slug=snapshot["product_slug"],
                variant_name=snapshot["variant_name"],
                sku=snapshot["sku"],
                attributes_snapshot=snapshot["attributes"],
                image_url=snapshot["image_url"],
                unit_price=Decimal(snapshot["unit_price"]),
                quantity=snapshot["quantity"],
                line_total=Decimal(snapshot["line_total"]),
            )
        )

    for inventory, quantity, variant in locked_inventory:
        inventory.reserved_quantity += quantity

        db.add(
            InventoryMovement(
                variant_id=variant.id,
                movement_type="reservation",
                quantity=quantity,
                quantity_before=inventory.quantity_on_hand,
                quantity_after=inventory.quantity_on_hand,
                reason=f"Reserved for order {order_number}",
                reference=order_number,
                performed_by=None,
            )
        )

    payment = Payment(
        order_id=order.id,
        provider="cod" if is_cod else "razorpay",
        status="pending",
        amount=quote.total_amount,
        currency=config.currency,
    )
    db.add(payment)

    if coupon:
        coupon.usage_count += 1

    quote.consumed_at = now_utc()

    gateway_order = None
    if not is_cod:
        if not settings.RAZORPAY_ENABLED:
            raise ValueError("Online payments are not configured.")

        gateway_order = create_razorpay_order(order)
        payment.provider_order_id = gateway_order["id"]

    db.query(CartItem).filter(CartItem.cart_id == cart.id).delete(
        synchronize_session=False
    )

    db.commit()
    db.refresh(order)
    db.refresh(payment)

    result = {
        "id": str(order.id),
        "order_number": order.order_number,
        "status": order.status,
        "payment_status": order.payment_status,
        "payment_required": not is_cod,
        "total_amount": float(order.total_amount),
        "currency": order.currency,
    }

    if gateway_order:
        result["payment"] = {
            "provider": "razorpay",
            "key_id": settings.RAZORPAY_KEY_ID,
            "razorpay_order_id": gateway_order["id"],
            "amount": gateway_order["amount"],
            "currency": gateway_order["currency"],
        }

    return result


def verify_razorpay_payment(
    db: Session,
    user_id: uuid.UUID,
    *,
    order_id: uuid.UUID,
    razorpay_payment_id: str,
    razorpay_order_id: str,
    razorpay_signature: str,
) -> dict:
    order = db.scalar(
        select(Order)
        .where(
            Order.id == order_id,
            Order.user_id == user_id,
        )
        .with_for_update()
    )
    if not order:
        raise ValueError("Order not found.")

    payment = db.scalar(
        select(Payment).where(Payment.order_id == order.id).with_for_update()
    )
    if not payment or payment.provider != "razorpay":
        raise ValueError("Razorpay payment record not found.")

    if payment.status == "paid":
        return {
            "success": True,
            "message": "Payment has already been verified.",
            "order_id": str(order.id),
            "status": order.status,
        }

    if payment.status != "pending":
        raise ValueError("This payment is no longer pending.")

    if payment.provider_order_id != razorpay_order_id:
        raise ValueError("Payment order reference does not match.")

    expected = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode(),
        f"{payment.provider_order_id}|{razorpay_payment_id}".encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected, razorpay_signature):
        raise ValueError("Payment signature verification failed.")

    order_items = db.scalars(
        select(OrderItem).where(OrderItem.order_id == order.id)
    ).all()

    for item in order_items:
        inventory = db.scalar(
            select(Inventory)
            .where(Inventory.variant_id == item.variant_id)
            .with_for_update()
        )

        if not inventory or inventory.reserved_quantity < item.quantity:
            raise ValueError("Reserved inventory could not be verified.")

        if inventory.quantity_on_hand < item.quantity:
            raise ValueError("Available inventory could not be verified.")

        before = inventory.quantity_on_hand
        inventory.reserved_quantity -= item.quantity
        inventory.quantity_on_hand -= item.quantity

        variant = db.get(ProductVariant, item.variant_id)
        if variant:
            variant.stock_quantity = inventory.quantity_on_hand

        db.add(
            InventoryMovement(
                variant_id=item.variant_id,
                movement_type="sale",
                quantity=item.quantity,
                quantity_before=before,
                quantity_after=inventory.quantity_on_hand,
                reason=f"Payment captured for order {order.order_number}",
                reference=order.order_number,
            )
        )

    payment.status = "paid"
    payment.provider_payment_id = razorpay_payment_id
    payment.paid_at = now_utc()

    order.payment_status = "paid"
    old_status = order.status
    order.status = "confirmed"
    order.confirmed_at = now_utc()

    db.add(
        OrderStatusHistory(
            order_id=order.id,
            old_status=old_status,
            new_status="confirmed",
            changed_by=None,
            note="Razorpay payment verified.",
        )
    )

    db.commit()

    return {
        "success": True,
        "message": "Payment verified and order confirmed.",
        "order_id": str(order.id),
        "status": order.status,
    }


def update_checkout_settings(
    db: Session,
    payload: dict,
) -> dict:
    config = get_settings(db)

    allowed_fields = {
        "minimum_order_amount",
        "standard_shipping_fee",
        "free_shipping_threshold",
        "tax_rate_percent",
        "quote_expiry_minutes",
        "shipping_methods",
        "payment_methods",
        "return_window_days",
    }

    for key, value in payload.items():
        if key not in allowed_fields:
            raise ValueError(f"Unsupported checkout setting: {key}")

        if value is not None:
            setattr(config, key, value)

    db.commit()
    db.refresh(config)
    return get_checkout_config(db)
