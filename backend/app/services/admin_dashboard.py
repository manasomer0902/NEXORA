
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.checkout import Order
from app.models.inventory import Inventory
from app.models.product import Product, ProductVariant
from app.models.user import User


def get_dashboard_overview(db: Session) -> dict:
    total_orders = db.scalar(
        select(func.count(Order.id))
    ) or 0

    total_customers = db.scalar(
        select(func.count(User.id)).where(User.role == "customer")
    ) or 0

    active_products = db.scalar(
        select(func.count(Product.id)).where(Product.is_active.is_(True))
    ) or 0

    active_categories = db.scalar(
        select(func.count(Category.id)).where(Category.is_active.is_(True))
    ) or 0

    paid_revenue = db.scalar(
        select(func.coalesce(func.sum(Order.total_amount), 0)).where(
            Order.payment_status == "paid"
        )
    ) or 0

    pending_orders = db.scalar(
        select(func.count(Order.id)).where(
            Order.status.in_(["pending_payment", "confirmed", "processing"])
        )
    ) or 0

    low_stock_count = db.scalar(
        select(func.count(Inventory.id))
        .join(ProductVariant, ProductVariant.id == Inventory.variant_id)
        .join(Product, Product.id == ProductVariant.product_id)
        .where(
            Product.is_active.is_(True),
            ProductVariant.is_active.is_(True),
            (Inventory.quantity_on_hand - Inventory.reserved_quantity)
            <= Inventory.low_stock_threshold,
        )
    ) or 0

    status_rows = db.execute(
        select(Order.status, func.count(Order.id))
        .group_by(Order.status)
    ).all()

    order_statuses = {
        status: count for status, count in status_rows
    }

    recent_orders = db.scalars(
        select(Order)
        .order_by(Order.created_at.desc())
        .limit(8)
    ).all()

    recent_order_data = [
        {
            "id": str(order.id),
            "order_number": order.order_number,
            "customer_name": (
                order.customer_snapshot or {}
            ).get("full_name", "Customer"),
            "total_amount": float(order.total_amount),
            "payment_status": order.payment_status,
            "status": order.status,
            "created_at": order.created_at.isoformat(),
        }
        for order in recent_orders
    ]

    return {
        "metrics": {
            "total_orders": total_orders,
            "total_customers": total_customers,
            "active_products": active_products,
            "active_categories": active_categories,
            "paid_revenue": float(paid_revenue),
            "pending_orders": pending_orders,
            "low_stock_count": low_stock_count,
        },
        "order_statuses": order_statuses,
        "recent_orders": recent_order_data,
    }
