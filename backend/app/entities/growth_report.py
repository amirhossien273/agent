from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord


class GrowthReport(WorkspaceRecord, Base):
    __tablename__ = "growth_reports"

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), index=True)
    import_id: Mapped[UUID | None] = mapped_column(ForeignKey("growth_imports.id"))
    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"), unique=True)
    period_start: Mapped[str]
    period_end: Mapped[str]
    previous_start: Mapped[str]
    previous_end: Mapped[str]
    metrics: Mapped[dict] = mapped_column(JSON_DOCUMENT)
    findings: Mapped[list] = mapped_column(JSON_DOCUMENT)
