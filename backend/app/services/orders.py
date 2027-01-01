import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO

import httpx
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from app.core.config import settings
from app.models.checkout import (
    CheckoutSettings,
    Order,
    OrderItem,
    Payment,
)
from app.models.inventory import Inventory, InventoryMovement
from app.models.product import ProductVariant
from app.models.order_lifecycle import (
    OrderStatusHistory,
    ReturnRequest,
    ReturnItem,
    Refund,
    Invoice,
)


def utc_now():
    return datetime.now(timezone.utc)


def money(value):
    return Decimal(str(value)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def record_status(
    db: Session,
    order: Order,
    new_status: str,
    changed_by: uuid.UUID | None,
    note: str | None = None,
):
    old_status = order.status
    order.status = new_status
    order.updated_at = utc_now()

    db.add(
        OrderStatusHistory(
            order_id=order.id,
            old_status=old_status,
            new_status=new_status,
            changed_by=changed_by,
            note=note,
        )
    )


def serialize_order(order: Order) -> dict:
    return {
        "id": str(order.id),
        "order_number": order.order_number,
        "status": order.status,
        "payment_status": order.payment_status,
        "payment_method": order.payment_method,
        "currency": order.currency,
        "subtotal": float(order.subtotal),
        "shipping_amount": float(order.shipping_amount),
        "discount_amount": float(order.discount_amount),
        "tax_amount": float(order.tax_amount),
        "total_amount": float(order.total_amount),
        "coupon_code": order.coupon_code,
        "customer": order.customer_snapshot,
        "shipping_address": order.shipping_address_snapshot,
        "items": [
            {
                "id": str(item.id),
                "product_id": str(item.product_id),
                "variant_id": str(item.variant_id),
                "product_name": item.product_name,
                "product_slug": item.product_slug,
                "variant_name": item.variant_name,
                "sku": item.sku,
                "attributes": item.attributes_snapshot,
                "image_url": item.image_url,
                "unit_price": float(item.unit_price),
                "quantity": item.quantity,
                "line_total": float(item.line_total),
            }
            for item in order.items
        ],
        "confirmed_at": (
            order.confirmed_at.isoformat() if order.confirmed_at else None
        ),
        "delivered_at": (
            order.delivered_at.isoformat() if order.delivered_at else None
        ),
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
    }


def get_order(
    db: Session,
    order_id: uuid.UUID,
    user_id: uuid.UUID | None = None,
    lock: bool = False,
) -> Order:
    query = (
        select(Order)
        .where(Order.id == order_id)
        .options(
            selectinload(Order.items),
            selectinload(Order.payments),
        )
    )

    if user_id is not None:
        query = query.where(Order.user_id == user_id)

    if lock:
        query = query.with_for_update()

    order = db.scalar(query)

    if not order:
        raise ValueError("Order not found.")

    return order


def list_customer_orders(
    db: Session,
    user_id: uuid.UUID,
    page: int = 1,
    page_size: int = 10,
):
    total = db.scalar(select(func.count(Order.id)).where(Order.user_id == user_id)) or 0

    orders = db.scalars(
        select(Order)
        .where(Order.user_id == user_id)
        .options(selectinload(Order.items))
        .order_by(Order.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [serialize_order(order) for order in orders],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


def list_admin_orders(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    order_status: str | None = None,
):
    query = select(Order)
    count_query = select(func.count(Order.id))

    if order_status:
        query = query.where(Order.status == order_status)
        count_query = count_query.where(Order.status == order_status)

    total = db.scalar(count_query) or 0

    orders = db.scalars(
        query.options(selectinload(Order.items))
        .order_by(Order.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "items": [serialize_order(order) for order in orders],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


def order_history(db: Session, order_id: uuid.UUID, user_id=None):
    order = get_order(db, order_id, user_id=user_id)

    history = db.scalars(
        select(OrderStatusHistory)
        .where(OrderStatusHistory.order_id == order.id)
        .order_by(OrderStatusHistory.created_at.asc())
    ).all()

    return [
        {
            "id": str(item.id),
            "old_status": item.old_status,
            "new_status": item.new_status,
            "note": item.note,
            "created_at": item.created_at.isoformat(),
        }
        for item in history
    ]


def update_order_status(
    db: Session,
    order_id: uuid.UUID,
    admin_id: uuid.UUID,
    new_status: str,
    note: str | None = None,
):
    order = get_order(db, order_id, lock=True)

    allowed = {
        "confirmed": {"processing"},
        "processing": {"packed"},
        "packed": {"shipped"},
        "shipped": {"out_for_delivery"},
        "out_for_delivery": {"delivered"},
    }

    if new_status not in allowed.get(order.status, set()):
        raise ValueError(f"Order cannot move from {order.status} to {new_status}.")

    cod_payment = None

    if new_status == "delivered" and order.payment_method == "cod":
        cod_payment = db.scalar(
            select(Payment)
            .where(Payment.order_id == order.id)
            .order_by(Payment.created_at.desc())
            .with_for_update()
        )

        if not cod_payment or cod_payment.status != "pending":
            raise ValueError("Pending COD payment record was not found.")

        items = db.scalars(
            select(OrderItem).where(OrderItem.order_id == order.id)
        ).all()

        for item in items:
            inventory = db.scalar(
                select(Inventory)
                .where(Inventory.variant_id == item.variant_id)
                .with_for_update()
            )

            if not inventory:
                raise ValueError(f"Inventory record missing for SKU {item.sku}.")

            if (
                inventory.reserved_quantity < item.quantity
                or inventory.quantity_on_hand < item.quantity
            ):
                raise ValueError(
                    f"Inventory reservation is inconsistent for SKU {item.sku}."
                )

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
                    reason=f"COD delivered: {order.order_number}",
                    reference=order.order_number,
                    performed_by=admin_id,
                )
            )

        cod_payment.status = "paid"
        cod_payment.paid_at = utc_now()
        order.payment_status = "paid"

    if new_status == "delivered":
        order.delivered_at = utc_now()

    record_status(db, order, new_status, admin_id, note)
    db.commit()

    return serialize_order(get_order(db, order.id))


def release_order_reservations(
    db: Session,
    order: Order,
    actor_id: uuid.UUID | None,
    restock_paid_items: bool = False,
):
    items = db.scalars(select(OrderItem).where(OrderItem.order_id == order.id)).all()

    for item in items:
        inventory = db.scalar(
            select(Inventory)
            .where(Inventory.variant_id == item.variant_id)
            .with_for_update()
        )

        if not inventory:
            raise ValueError(f"Inventory record missing for SKU {item.sku}.")

        before = inventory.quantity_on_hand

        if restock_paid_items:
            # A successful prepaid order has already consumed its reservation.
            inventory.quantity_on_hand += item.quantity

            variant = db.get(ProductVariant, item.variant_id)
            if variant:
                variant.stock_quantity = inventory.quantity_on_hand

            movement_type = "return_restock"
            reason = f"Restocked after cancellation of {order.order_number}"

        else:
            if inventory.reserved_quantity < item.quantity:
                raise ValueError(f"Reservation inconsistency for SKU {item.sku}.")

            inventory.reserved_quantity -= item.quantity
            movement_type = "reservation_release"
            reason = f"Reservation released for {order.order_number}"

        db.add(
            InventoryMovement(
                variant_id=item.variant_id,
                movement_type=movement_type,
                quantity=item.quantity,
                quantity_before=before,
                quantity_after=inventory.quantity_on_hand,
                reason=reason,
                reference=order.order_number,
                performed_by=actor_id,
            )
        )


def create_refund_record(
    db: Session,
    order: Order,
    payment: Payment,
    amount: Decimal,
    reason: str,
    return_request_id: uuid.UUID | None = None,
):
    amount = money(amount)

    if amount <= 0:
        raise ValueError("Refund amount must be greater than zero.")

    if amount > money(payment.amount):
        raise ValueError("Refund amount cannot exceed the payment amount.")

    existing = db.scalar(
        select(Refund).where(
            Refund.order_id == order.id,
            Refund.status.in_(["pending", "processing"]),
        )
    )

    if existing:
        raise ValueError("An active refund already exists for this order.")

    completed_total = db.scalar(
        select(func.coalesce(func.sum(Refund.amount), 0)).where(
            Refund.order_id == order.id,
            Refund.status == "succeeded",
        )
    ) or Decimal("0.00")

    if money(completed_total) + amount > money(payment.amount):
        raise ValueError("Total refunds cannot exceed the captured payment amount.")

    refund = Refund(
        order_id=order.id,
        payment_id=payment.id,
        return_request_id=return_request_id,
        amount=amount,
        currency=payment.currency,
        status="pending",
        reason=reason,
    )
    db.add(refund)
    order.payment_status = "refund_pending"
    return refund


def cancel_customer_order(
    db: Session,
    order_id: uuid.UUID,
    user_id: uuid.UUID,
    reason: str | None = None,
):
    order = get_order(db, order_id, user_id=user_id, lock=True)

    if order.status not in {
        "pending_payment",
        "confirmed",
        "processing",
        "packed",
    }:
        raise ValueError("This order can no longer be cancelled.")

    payment = db.scalar(
        select(Payment)
        .where(Payment.order_id == order.id)
        .order_by(Payment.created_at.desc())
        .with_for_update()
    )

    refund_created = False

    if order.payment_method == "razorpay" and payment and payment.status == "paid":
        release_order_reservations(
            db,
            order,
            user_id,
            restock_paid_items=True,
        )
        create_refund_record(
            db,
            order,
            payment,
            money(payment.amount),
            reason or "Customer cancellation",
        )
        refund_created = True

    else:
        release_order_reservations(db, order, user_id)

        if payment and payment.status == "pending":
            payment.status = "cancelled"
            payment.failure_reason = "Order cancelled before payment completion."

    record_status(
        db,
        order,
        "cancelled",
        user_id,
        reason or "Cancelled by customer.",
    )
    db.commit()

    return {
        "success": True,
        "order": serialize_order(get_order(db, order.id)),
        "refund_created": refund_created,
    }


def create_return_request(
    db: Session,
    order_id: uuid.UUID,
    user_id: uuid.UUID,
    reason: str,
    customer_note: str | None,
    requested_items: list[dict],
):
    order = get_order(db, order_id, user_id=user_id, lock=True)

    if order.status != "delivered":
        raise ValueError("Only delivered orders can be returned.")

    if order.payment_method == "razorpay" and order.payment_status != "paid":
        raise ValueError("Payment must be confirmed before requesting a return.")

    config = db.get(CheckoutSettings, 1)
    if not config:
        raise ValueError("Checkout settings have not been configured.")

    if config.return_window_days <= 0:
        raise ValueError("Returns are currently disabled.")

    if not order.delivered_at:
        raise ValueError(
            "Delivery date is unavailable for this order. " "Please contact support."
        )

    deadline = order.delivered_at + timedelta(days=config.return_window_days)
    if utc_now() > deadline:
        raise ValueError("The return window for this order has expired.")

    existing = db.scalar(
        select(ReturnRequest).where(
            ReturnRequest.order_id == order.id,
            ReturnRequest.status.in_(
                ["requested", "approved", "received", "refund_pending"]
            ),
        )
    )
    if existing:
        raise ValueError("An active return request already exists for this order.")

    order_items = {
        item.id: item
        for item in db.scalars(
            select(OrderItem).where(OrderItem.order_id == order.id)
        ).all()
    }

    seen = set()
    return_request = ReturnRequest(
        order_id=order.id,
        user_id=user_id,
        reason=reason,
        customer_note=customer_note,
        status="requested",
    )
    db.add(return_request)
    db.flush()

    for requested in requested_items:
        item_id = requested["order_item_id"]
        quantity = requested["quantity"]

        if item_id in seen:
            raise ValueError("Duplicate order item in return request.")
        seen.add(item_id)

        item = order_items.get(item_id)
        if not item:
            raise ValueError("A return item does not belong to this order.")

        already_requested = (
            db.scalar(
                select(func.coalesce(func.sum(ReturnItem.quantity), 0))
                .join(
                    ReturnRequest,
                    ReturnRequest.id == ReturnItem.return_request_id,
                )
                .where(
                    ReturnItem.order_item_id == item.id,
                    ReturnRequest.status != "rejected",
                )
            )
            or 0
        )

        if quantity + already_requested > item.quantity:
            raise ValueError(
                f"Return quantity exceeds purchased quantity for {item.product_name}."
            )

        db.add(
            ReturnItem(
                return_request_id=return_request.id,
                order_item_id=item.id,
                quantity=quantity,
            )
        )

    record_status(
        db,
        order,
        "return_requested",
        user_id,
        "Customer submitted a return request.",
    )
    db.commit()

    return serialize_return(
        db,
        db.get(ReturnRequest, return_request.id),
    )


def serialize_return(db: Session, request: ReturnRequest):
    rows = db.execute(
        select(ReturnItem, OrderItem)
        .join(OrderItem, OrderItem.id == ReturnItem.order_item_id)
        .where(ReturnItem.return_request_id == request.id)
    ).all()

    return {
        "id": str(request.id),
        "order_id": str(request.order_id),
        "reason": request.reason,
        "customer_note": request.customer_note,
        "status": request.status,
        "admin_note": request.admin_note,
        "created_at": request.created_at.isoformat(),
        "items": [
            {
                "order_item_id": str(return_item.order_item_id),
                "product_name": order_item.product_name,
                "quantity": return_item.quantity,
                "unit_price": float(order_item.unit_price),
                "line_total": float(
                    money(order_item.unit_price * return_item.quantity)
                ),
            }
            for return_item, order_item in rows
        ],
    }


def list_customer_returns(db: Session, user_id: uuid.UUID):
    requests = db.scalars(
        select(ReturnRequest)
        .where(ReturnRequest.user_id == user_id)
        .order_by(ReturnRequest.created_at.desc())
    ).all()

    return [serialize_return(db, request) for request in requests]


def list_admin_returns(db: Session, status_filter: str | None = None):
    query = select(ReturnRequest).order_by(ReturnRequest.created_at.desc())

    if status_filter:
        query = query.where(ReturnRequest.status == status_filter)

    requests = db.scalars(query).all()
    return [serialize_return(db, request) for request in requests]


def decide_return(
    db: Session,
    return_id: uuid.UUID,
    admin_id: uuid.UUID,
    decision: str,
    admin_note: str | None,
):
    request = db.scalar(
        select(ReturnRequest).where(ReturnRequest.id == return_id).with_for_update()
    )

    if not request or request.status != "requested":
        raise ValueError("Return request not found or already processed.")

    order = get_order(db, request.order_id, lock=True)

    if decision == "approved":
        request.status = "approved"
        record_status(
            db,
            order,
            "return_approved",
            admin_id,
            admin_note or "Return request approved.",
        )
    elif decision == "rejected":
        request.status = "rejected"
        record_status(
            db,
            order,
            "delivered",
            admin_id,
            admin_note or "Return request rejected.",
        )
    else:
        raise ValueError("Unsupported return decision.")

    request.admin_note = admin_note
    request.updated_at = utc_now()
    db.commit()

    return serialize_return(
        db,
        db.get(ReturnRequest, return_id),
    )


def receive_return(
    db: Session,
    return_id: uuid.UUID,
    admin_id: uuid.UUID,
    restock_items: bool,
    admin_note: str | None,
):
    request = db.scalar(
        select(ReturnRequest).where(ReturnRequest.id == return_id).with_for_update()
    )

    if not request or request.status != "approved":
        raise ValueError("Only approved returns can be marked received.")

    order = get_order(db, request.order_id, lock=True)

    payment = db.scalar(
        select(Payment)
        .where(
            Payment.order_id == order.id,
            Payment.status == "paid",
        )
        .order_by(Payment.created_at.desc())
        .with_for_update()
    )

    if not payment:
        raise ValueError("No captured payment was found for this order.")

    rows = db.execute(
        select(ReturnItem, OrderItem)
        .join(OrderItem, OrderItem.id == ReturnItem.order_item_id)
        .where(ReturnItem.return_request_id == request.id)
    ).all()

    refund_amount = Decimal("0.00")

    for return_item, order_item in rows:
        line_amount = money(order_item.unit_price * return_item.quantity)
        refund_amount += line_amount

        if restock_items:
            inventory = db.scalar(
                select(Inventory)
                .where(Inventory.variant_id == order_item.variant_id)
                .with_for_update()
            )

            if not inventory:
                raise ValueError(f"Inventory record missing for SKU {order_item.sku}.")

            before = inventory.quantity_on_hand
            inventory.quantity_on_hand += return_item.quantity

            variant = db.get(ProductVariant, order_item.variant_id)
            if variant:
                variant.stock_quantity = inventory.quantity_on_hand

            db.add(
                InventoryMovement(
                    variant_id=order_item.variant_id,
                    movement_type="return_restock",
                    quantity=return_item.quantity,
                    quantity_before=before,
                    quantity_after=inventory.quantity_on_hand,
                    reason=(f"Customer return received: {order.order_number}"),
                    reference=order.order_number,
                    performed_by=admin_id,
                )
            )

    completed_refunds = db.scalar(
        select(func.coalesce(func.sum(Refund.amount), 0)).where(
            Refund.order_id == order.id,
            Refund.status == "succeeded",
        )
    ) or Decimal("0.00")

    pending_refunds = db.scalar(
        select(func.coalesce(func.sum(Refund.amount), 0)).where(
            Refund.order_id == order.id,
            Refund.status.in_(["pending", "processing"]),
        )
    ) or Decimal("0.00")

    refund_amount = money(refund_amount)

    if money(completed_refunds) + money(pending_refunds) + refund_amount > money(
        payment.amount
    ):
        raise ValueError(
            "This return would exceed the remaining refundable payment amount."
        )

    request.status = "refund_pending"
    request.admin_note = admin_note
    request.received_at = utc_now()
    request.updated_at = utc_now()

    refund = create_refund_record(
        db,
        order,
        payment,
        refund_amount,
        "Approved customer return",
        return_request_id=request.id,
    )

    record_status(
        db,
        order,
        "refund_processing",
        admin_id,
        "Returned items received; refund record created.",
    )

    db.commit()

    return {
        "return": serialize_return(
            db,
            db.get(ReturnRequest, request.id),
        ),
        "refund": {
            "id": str(refund.id),
            "amount": float(refund.amount),
            "currency": refund.currency,
            "status": refund.status,
        },
    }


def list_refunds(db: Session):
    refunds = db.scalars(select(Refund).order_by(Refund.created_at.desc())).all()

    return [
        {
            "id": str(refund.id),
            "order_id": str(refund.order_id),
            "amount": float(refund.amount),
            "currency": refund.currency,
            "status": refund.status,
            "reason": refund.reason,
            "provider_refund_id": refund.provider_refund_id,
            "failure_reason": refund.failure_reason,
            "created_at": refund.created_at.isoformat(),
        }
        for refund in refunds
    ]


def submit_refund_to_razorpay(
    db: Session,
    refund_id: uuid.UUID,
):
    refund = db.scalar(select(Refund).where(Refund.id == refund_id).with_for_update())

    if not refund:
        raise ValueError("Refund not found.")

    if refund.status != "pending":
        raise ValueError("Only pending refunds can be submitted.")

    payment = db.get(Payment, refund.payment_id)

    if not payment or not payment.provider_payment_id:
        raise ValueError("Captured Razorpay payment reference is missing.")

    if not settings.RAZORPAY_ENABLED:
        raise ValueError("Razorpay is not enabled.")

    amount_paise = int(money(refund.amount) * 100)

    try:
        response = httpx.post(
            (
                "https://api.razorpay.com/v1/payments/"
                f"{payment.provider_payment_id}/refund"
            ),
            auth=(
                settings.RAZORPAY_KEY_ID,
                settings.RAZORPAY_KEY_SECRET,
            ),
            json={
                "amount": amount_paise,
                "notes": {
                    "nexora_refund_id": str(refund.id),
                    "nexora_order_id": str(refund.order_id),
                },
            },
            timeout=20,
        )
        response.raise_for_status()
        result = response.json()

    except httpx.HTTPError as exc:
        refund.status = "failed"
        refund.failure_reason = str(exc)[:1000]
        db.commit()
        raise ValueError(
            "Refund provider request failed. Check refund status."
        ) from exc

    refund.provider_refund_id = result.get("id")
    refund.status = "processing"
    refund.initiated_at = utc_now()
    db.commit()

    return {
        "id": str(refund.id),
        "status": refund.status,
        "provider_refund_id": refund.provider_refund_id,
    }


def update_refund_status(
    db: Session,
    refund_id: uuid.UUID,
    new_status: str,
    admin_id: uuid.UUID,
    note: str | None = None,
):
    refund = db.scalar(select(Refund).where(Refund.id == refund_id).with_for_update())

    if not refund:
        raise ValueError("Refund not found.")

    # Admins cannot manually declare a refund successful.
    # Success must be confirmed by a verified payment-provider event.
    if new_status == "succeeded":
        raise ValueError("Refund success must be confirmed by the payment provider.")

    if new_status not in {"processing", "failed"}:
        raise ValueError("Unsupported refund status.")

    if refund.status not in {"pending", "processing"}:
        raise ValueError("Refund is already in a final state.")

    if new_status == "processing" and refund.status != "pending":
        raise ValueError("Only pending refunds can be moved to processing.")

    refund.status = new_status

    if new_status == "failed":
        refund.failure_reason = note or "Refund failed."

    db.commit()

    return {
        "id": str(refund.id),
        "status": refund.status,
        "amount": float(refund.amount),
        "provider_refund_id": refund.provider_refund_id,
    }


def get_or_create_invoice(
    db: Session,
    order: Order,
) -> Invoice:
    invoice = db.scalar(select(Invoice).where(Invoice.order_id == order.id))

    if invoice:
        return invoice

    if order.status == "pending_payment":
        raise ValueError("Invoice is available after order confirmation.")

    invoice = Invoice(
        order_id=order.id,
        invoice_number=f"INV-{order.order_number}",
    )
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    return invoice


def generate_invoice_pdf(
    order: Order,
    invoice: Invoice,
) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    _, height = A4

    y = height - 22 * mm

    pdf.setTitle(invoice.invoice_number)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(20 * mm, y, "NEXORA")
    y -= 12 * mm

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(20 * mm, y, "TAX INVOICE / ORDER INVOICE")
    y -= 10 * mm

    pdf.setFont("Helvetica", 9)
    pdf.drawString(
        20 * mm,
        y,
        f"Invoice: {invoice.invoice_number}",
    )
    y -= 5 * mm
    pdf.drawString(
        20 * mm,
        y,
        f"Order: {order.order_number}",
    )
    y -= 5 * mm
    pdf.drawString(
        20 * mm,
        y,
        f"Issued: {invoice.issued_at:%d %b %Y}",
    )
    y -= 10 * mm

    customer = order.customer_snapshot or {}
    address = order.shipping_address_snapshot or {}

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(20 * mm, y, "Bill to / Ship to")
    y -= 6 * mm

    pdf.setFont("Helvetica", 9)
    for line in [
        customer.get("full_name", ""),
        customer.get("email", ""),
        address.get("address_line1", ""),
        address.get("address_line2", ""),
        address.get("city", ""),
        address.get("state", ""),
        address.get("postal_code", ""),
        address.get("country", ""),
    ]:
        if line:
            pdf.drawString(20 * mm, y, str(line)[:100])
            y -= 5 * mm

    y -= 5 * mm
    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(20 * mm, y, "Item")
    pdf.drawString(105 * mm, y, "Qty")
    pdf.drawString(125 * mm, y, "Unit price")
    pdf.drawString(165 * mm, y, "Total")
    y -= 5 * mm
    pdf.line(20 * mm, y, 190 * mm, y)
    y -= 7 * mm

    pdf.setFont("Helvetica", 8)

    for item in order.items:
        if y < 35 * mm:
            pdf.showPage()
            y = height - 22 * mm
            pdf.setFont("Helvetica", 8)

        name = item.product_name[:45]
        if item.variant_name:
            name += f" - {item.variant_name[:20]}"

        pdf.drawString(20 * mm, y, name)
        pdf.drawRightString(118 * mm, y, str(item.quantity))
        pdf.drawRightString(153 * mm, y, f"{item.unit_price:.2f}")
        pdf.drawRightString(190 * mm, y, f"{item.line_total:.2f}")
        y -= 7 * mm

    y -= 5 * mm
    pdf.line(115 * mm, y, 190 * mm, y)
    y -= 8 * mm

    totals = [
        ("Subtotal", order.subtotal),
        ("Shipping", order.shipping_amount),
        ("Discount", -order.discount_amount),
        ("Tax", order.tax_amount),
        ("Grand total", order.total_amount),
    ]

    for label, amount in totals:
        pdf.setFont(
            "Helvetica-Bold" if label == "Grand total" else "Helvetica",
            10 if label == "Grand total" else 9,
        )
        pdf.drawRightString(155 * mm, y, label)
        pdf.drawRightString(
            190 * mm,
            y,
            f"{amount:.2f} {order.currency}",
        )
        y -= 7 * mm

    pdf.setFont("Helvetica", 8)
    pdf.drawString(
        20 * mm,
        18 * mm,
        "Thank you for shopping with NEXORA.",
    )

    pdf.save()
    return buffer.getvalue()


def build_invoice(
    db: Session,
    order_id: uuid.UUID,
    user_id=None,
):
    order = get_order(db, order_id, user_id=user_id)
    invoice = get_or_create_invoice(db, order)
    return invoice, generate_invoice_pdf(order, invoice)
