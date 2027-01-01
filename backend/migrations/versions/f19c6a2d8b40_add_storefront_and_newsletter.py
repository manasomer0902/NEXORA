"""Add database-backed storefront configuration and newsletter subscribers."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f19c6a2d8b40"
down_revision = "e8f3a1c7b902"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "storefront_config",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("announcement", sa.JSON(), nullable=True),
        sa.Column(
            "hero_banners",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'::json"),
        ),
        sa.Column(
            "sections",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'::json"),
        ),
        sa.Column("promotion", sa.JSON(), nullable=True),
        sa.Column(
            "testimonials",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'::json"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_table(
        "newsletter_subscribers",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
        ),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column(
            "subscribed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "unsubscribed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "email",
            name="uq_newsletter_subscribers_email",
        ),
    )

    op.create_index(
        "ix_newsletter_subscribers_email",
        "newsletter_subscribers",
        ["email"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_newsletter_subscribers_email",
        table_name="newsletter_subscribers",
    )
    op.drop_table("newsletter_subscribers")
    op.drop_table("storefront_config")
