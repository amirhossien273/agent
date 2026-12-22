from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.entities.base import Base, Record

if TYPE_CHECKING:
    from app.entities.website import Website


class WebsiteCredential(Record, Base):
    __tablename__ = "website_credentials"

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), unique=True)
    encrypted_username: Mapped[str]
    encrypted_password: Mapped[str]

    website: Mapped["Website"] = relationship(
        "Website", foreign_keys=[website_id], lazy="raise"
    )
