from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, Record

if TYPE_CHECKING:
    from app.entities.content import Content


class ContentVersion(Record, Base):
    __tablename__ = "content_versions"
    __table_args__ = (UniqueConstraint("content_id", "version"),)

    content_id: Mapped[UUID] = mapped_column(ForeignKey("contents.id"), index=True)
    version: Mapped[int]
    document: Mapped[dict] = mapped_column(JSON_DOCUMENT)

    content: Mapped["Content"] = relationship(
        "Content", foreign_keys=[content_id], lazy="raise"
    )
