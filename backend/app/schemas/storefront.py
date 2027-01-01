import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class AnnouncementContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=500)
    link_url: str | None = Field(default=None, max_length=2048)
    link_label: str | None = Field(default=None, max_length=80)
    is_active: bool = True


class HeroBannerContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    eyebrow: str | None = Field(default=None, max_length=120)
    title: str = Field(min_length=1, max_length=180)
    subtitle: str | None = Field(default=None, max_length=180)
    description: str | None = Field(default=None, max_length=1000)
    image_url: HttpUrl | None = None
    image_alt: str | None = Field(default=None, max_length=255)
    link_url: str | None = Field(default=None, max_length=2048)
    link_label: str | None = Field(default=None, max_length=80)
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True


class HomepageSectionContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    eyebrow: str | None = Field(default=None, max_length=120)
    title: str = Field(min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=1000)
    product_ids: list[uuid.UUID] = Field(default_factory=list, max_length=100)
    link_url: str | None = Field(default=None, max_length=2048)
    link_label: str | None = Field(default=None, max_length=80)
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True


class PromotionContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    eyebrow: str | None = Field(default=None, max_length=120)
    title: str = Field(min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=1000)
    image_url: HttpUrl | None = None
    image_alt: str | None = Field(default=None, max_length=255)
    link_url: str | None = Field(default=None, max_length=2048)
    link_label: str | None = Field(default=None, max_length=80)
    is_active: bool = True


class TestimonialContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=80)
    customer_name: str = Field(min_length=1, max_length=120)
    subtitle: str | None = Field(default=None, max_length=180)
    message: str = Field(min_length=1, max_length=1500)
    rating: int = Field(default=5, ge=1, le=5)
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True


class StorefrontConfigUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    announcement: AnnouncementContent | None = None
    hero_banners: list[HeroBannerContent] = Field(default_factory=list, max_length=20)
    sections: list[HomepageSectionContent] = Field(default_factory=list, max_length=30)
    promotion: PromotionContent | None = None
    testimonials: list[TestimonialContent] = Field(default_factory=list, max_length=50)


class NewsletterSubscribeRequest(BaseModel):
    email: EmailStr
