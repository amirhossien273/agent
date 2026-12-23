from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord


class GrowthImport(WorkspaceRecord, Base):
    __tablename__ = "growth_imports"
    __table_args__ = (UniqueConstraint("website_id", "digest"),)

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), index=True)
    requester_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    digest: Mapped[str]
    source: Mapped[str]
    period_start: Mapped[str]
    period_end: Mapped[str]
    previous_start: Mapped[str]
    previous_end: Mapped[str]
    metrics: Mapped[dict] = mapped_column(JSON_DOCUMENT)
