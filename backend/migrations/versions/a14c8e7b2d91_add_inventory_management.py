"""add inventory management

Revision ID: a14c8e7b2d91
Revises: 75639b9a74ce
Create Date: 2026-12-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a14c8e7b2d91"
down_revision: Union[str, Sequence[str], None] = "75639b9a74ce"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "inventory",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("quantity_on_hand", sa.Integer(), nullable=False),
        sa.Column("reserved_quantity", sa.Integer(), nullable=False),
        sa.Column("low_stock_threshold", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "quantity_on_hand >= 0",
            name="ck_inventory_on_hand_nonnegative",
        ),
        sa.CheckConstraint(
            "reserved_quantity >= 0",
            name="ck_inventory_reserved_nonnegative",
        ),
        sa.CheckConstraint(
            "reserved_quantity <= quantity_on_hand",
            name="ck_inventory_reserved_lte_on_hand",
        ),
        sa.CheckConstraint(
            "low_stock_threshold >= 0",
            name="ck_inventory_threshold_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("variant_id"),
    )
    op.create_index(
        "ix_inventory_variant_id",
        "inventory",
        ["variant_id"],
        unique=True,
    )

    op.create_table(
        "inventory_movements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("variant_id", sa.Uuid(), nullable=False),
        sa.Column("movement_type", sa.String(length=40), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("quantity_before", sa.Integer(), nullable=False),
        sa.Column("quantity_after", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("reference", sa.String(length=120), nullable=True),
        sa.Column("performed_by", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "quantity >= 0",
            name="ck_inventory_movement_quantity_nonnegative",
        ),
        sa.CheckConstraint(
            "quantity_before >= 0",
            name="ck_inventory_movement_before_nonnegative",
        ),
        sa.CheckConstraint(
            "quantity_after >= 0",
            name="ck_inventory_movement_after_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["variant_id"],
            ["product_variants.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["performed_by"],
            ["users.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_inventory_movements_variant_id",
        "inventory_movements",
        ["variant_id"],
    )
    op.create_index(
        "ix_inventory_movements_performed_by",
        "inventory_movements",
        ["performed_by"],
    )
    op.create_index(
        "ix_inventory_movements_variant_created",
        "inventory_movements",
        ["variant_id", "created_at"],
    )

    # Backfill stock from the existing Phase 13 product variants.
    connection = op.get_bind()

    connection.execute(sa.text("""
            INSERT INTO inventory (
                id,
                variant_id,
                quantity_on_hand,
                reserved_quantity,
                low_stock_threshold,
                created_at,
                updated_at
            )
            SELECT
                gen_random_uuid(),
                id,
                stock_quantity,
                0,
                5,
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP
            FROM product_variants
            """))


def downgrade() -> None:
    op.drop_index(
        "ix_inventory_movements_variant_created",
        table_name="inventory_movements",
    )
    op.drop_index(
        "ix_inventory_movements_performed_by",
        table_name="inventory_movements",
    )
    op.drop_index(
        "ix_inventory_movements_variant_id",
        table_name="inventory_movements",
    )
    op.drop_table("inventory_movements")

    op.drop_index(
        "ix_inventory_variant_id",
        table_name="inventory",
    )
    op.drop_table("inventory")
