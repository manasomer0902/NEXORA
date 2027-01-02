"""Add optional phone number to customer profiles."""

from alembic import op
import sqlalchemy as sa


revision = "a91d6c4e2f70"
down_revision = "f19c6a2d8b40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "phone",
            sa.String(length=20),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "phone")
