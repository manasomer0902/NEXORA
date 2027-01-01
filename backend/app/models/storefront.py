
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class StorefrontConfig(Base):
    __tablename__ = "storefront_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)

    announcement: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    hero_banners: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    sections: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    promotion: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    testimonials: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


class NewsletterSubscriber(Base):
    __tablename__ = "newsletter_subscribers"

    __table_args__ = (
        UniqueConstraint("email", name="uq_newsletter_subscribers_email"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    subscribed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    unsubscribed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )
