"""Add checkout, addresses, orders and payments.

Revision ID: c36e8f2a9b41
Revises: b25d9e4a7c31
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "c36e8f2a9b41"
down_revision = "b25d9e4a7c31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "customer_addresses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("phone", sa.String(20), nullable=False),
        sa.Column("address_line1", sa.String(255), nullable=False),
        sa.Column("address_line2", sa.String(255)),
        sa.Column("landmark", sa.String(180)),
        sa.Column("city", sa.String(100), nullable=False),
        sa.Column("state", sa.String(100), nullable=False),
        sa.Column("postal_code", sa.String(12), nullable=False),
        sa.Column("country", sa.String(80), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_index(
        "ix_customer_addresses_user_id",
        "customer_addresses",
        ["user_id"],
    )

    op.create_table(
        "checkout_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("minimum_order_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("standard_shipping_fee", sa.Numeric(12, 2), nullable=False),
        sa.Column("free_shipping_threshold", sa.Numeric(12, 2), nullable=False),
        sa.Column("tax_rate_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("quote_expiry_minutes", sa.Integer(), nullable=False),
        sa.Column("shipping_methods", sa.JSON(), nullable=False),
        sa.Column("payment_methods", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "coupons",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("discount_type", sa.String(20), nullable=False),
        sa.Column("discount_value", sa.Numeric(12, 2), nullable=False),
        sa.Column(
            "minimum_order_amount",
            sa.Numeric(12, 2),
            nullable=False,
        ),
        sa.Column("maximum_discount", sa.Numeric(12, 2)),
        sa.Column("usage_limit", sa.Integer()),
        sa.Column("usage_count", sa.Integer(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "discount_value > 0",
            name="ck_coupons_discount_positive",
        ),
        sa.CheckConstraint(
            "minimum_order_amount >= 0",
            name="ck_coupons_minimum_nonnegative",
        ),
        sa.CheckConstraint(
            "usage_limit IS NULL OR usage_limit >= 1",
            name="ck_coupons_usage_limit",
        ),
        sa.UniqueConstraint("code", name="uq_coupons_code"),
    )

    op.create_index(
        "ix_coupons_code",
        "coupons",
        ["code"],
    )

    op.create_table(
        "checkout_quotes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("address_snapshot", sa.JSON(), nullable=False),
        sa.Column("items_snapshot", sa.JSON(), nullable=False),
        sa.Column("shipping_method_id", sa.String(80), nullable=False),
        sa.Column("payment_method", sa.String(30), nullable=False),
        sa.Column(
            "coupon_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("coupons.id", ondelete="SET NULL"),
        ),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
        sa.Column("shipping_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("discount_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("tax_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_index(
        "ix_checkout_quotes_user_id",
        "checkout_quotes",
        ["user_id"],
    )

    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "quote_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("checkout_quotes.id", ondelete="RESTRICT"),
            nullable=False,
            unique=True,
        ),
        sa.Column("order_number", sa.String(40), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("payment_status", sa.String(30), nullable=False),
        sa.Column("payment_method", sa.String(30), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("customer_snapshot", sa.JSON(), nullable=False),
        sa.Column("shipping_address_snapshot", sa.JSON(), nullable=False),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
        sa.Column("shipping_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("discount_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("tax_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("coupon_code", sa.String(50)),
        sa.Column("confirmed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "total_amount >= 0",
            name="ck_orders_total_nonnegative",
        ),
        sa.UniqueConstraint(
            "order_number",
            name="uq_orders_order_number",
        ),
    )

    op.create_index(
        "ix_orders_user_id",
        "orders",
        ["user_id"],
    )
    op.create_index(
        "ix_orders_user_created",
        "orders",
        ["user_id", "created_at"],
    )

    op.create_table(
        "order_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "variant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("product_variants.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("product_name", sa.String(180), nullable=False),
        sa.Column("product_slug", sa.String(200), nullable=False),
        sa.Column("variant_name", sa.String(120)),
        sa.Column("sku", sa.String(100), nullable=False),
        sa.Column("attributes_snapshot", sa.JSON(), nullable=False),
        sa.Column("image_url", sa.String(2048)),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("line_total", sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint(
            "quantity >= 1",
            name="ck_order_items_quantity",
        ),
        sa.CheckConstraint(
            "unit_price >= 0",
            name="ck_order_items_price",
        ),
    )

    op.create_index(
        "ix_order_items_order_id",
        "order_items",
        ["order_id"],
    )

    op.create_table(
        "payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "order_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("provider", sa.String(30), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("provider_order_id", sa.String(120)),
        sa.Column("provider_payment_id", sa.String(120)),
        sa.Column("failure_reason", sa.Text()),
        sa.Column("paid_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_index(
        "ix_payments_order_id",
        "payments",
        ["order_id"],
    )
    op.create_index(
        "ix_payments_provider_order_id",
        "payments",
        ["provider_order_id"],
    )
    op.create_index(
        "ix_payments_provider_payment_id",
        "payments",
        ["provider_payment_id"],
    )

    # Initial checkout defaults are database records, not frontend constants.
    checkout_settings_table = sa.table(
        "checkout_settings",
        sa.column("id", sa.Integer),
        sa.column("currency", sa.String),
        sa.column("minimum_order_amount", sa.Numeric(12, 2)),
        sa.column("standard_shipping_fee", sa.Numeric(12, 2)),
        sa.column("free_shipping_threshold", sa.Numeric(12, 2)),
        sa.column("tax_rate_percent", sa.Numeric(5, 2)),
        sa.column("quote_expiry_minutes", sa.Integer),
        sa.column("shipping_methods", sa.JSON),
        sa.column("payment_methods", sa.JSON),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )

    op.bulk_insert(
        checkout_settings_table,
        [
            {
                "id": 1,
                "currency": "INR",
                "minimum_order_amount": 199.00,
                "standard_shipping_fee": 49.00,
                "free_shipping_threshold": 999.00,
                "tax_rate_percent": 0.00,
                "quote_expiry_minutes": 10,
                "shipping_methods": [
                    {
                        "id": "standard",
                        "label": "Standard Delivery",
                        "description": "Standard delivery",
                        "price": 49,
                        "is_default": True,
                        "is_active": True,
                    }
                ],
                "payment_methods": [
                    {
                        "id": "razorpay",
                        "label": "Pay Online",
                        "description": "UPI, cards and online banking",
                        "is_default": True,
                        "is_active": True,
                    },
                    {
                        "id": "cod",
                        "label": "Cash on Delivery",
                        "description": "Pay when your order arrives",
                        "is_default": False,
                        "is_active": True,
                    },
                ],
                "updated_at": sa.func.now(),
            }
        ],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_payments_provider_payment_id",
        table_name="payments",
    )
    op.drop_index(
        "ix_payments_provider_order_id",
        table_name="payments",
    )
    op.drop_index(
        "ix_payments_order_id",
        table_name="payments",
    )
    op.drop_table("payments")

    op.drop_index(
        "ix_order_items_order_id",
        table_name="order_items",
    )
    op.drop_table("order_items")

    op.drop_index(
        "ix_orders_user_created",
        table_name="orders",
    )
    op.drop_index(
        "ix_orders_user_id",
        table_name="orders",
    )
    op.drop_table("orders")

    op.drop_index(
        "ix_checkout_quotes_user_id",
        table_name="checkout_quotes",
    )
    op.drop_table("checkout_quotes")

    op.drop_index(
        "ix_coupons_code",
        table_name="coupons",
    )
    op.drop_table("coupons")

    op.drop_table("checkout_settings")

    op.drop_index(
        "ix_customer_addresses_user_id",
        table_name="customer_addresses",
    )
    op.drop_table("customer_addresses")
