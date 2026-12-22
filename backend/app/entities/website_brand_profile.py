from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, Record

if TYPE_CHECKING:
    from app.entities.website import Website


class BrandProfile(Record, Base):
    __tablename__ = "website_brand_profiles"

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), unique=True)
    values: Mapped[dict] = mapped_column(JSON_DOCUMENT, default=dict)

    website: Mapped["Website"] = relationship(
        "Website", foreign_keys=[website_id], lazy="raise"
    )
