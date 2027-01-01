
"""Add configurable return window and delivery timestamp."""

from alembic import op
import sqlalchemy as sa


revision = "e8f3a1c7b902"
down_revision = "d47a9c2e6f31"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "checkout_settings",
        sa.Column(
            "return_window_days",
            sa.Integer(),
            nullable=False,
            server_default="7",
        ),
    )

    op.add_column(
        "orders",
        sa.Column(
            "delivered_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("orders", "delivered_at")
    op.drop_column("checkout_settings", "return_window_days")
