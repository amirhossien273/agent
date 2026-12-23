from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord


class ContentStrategy(WorkspaceRecord, Base):
    __tablename__ = "content_strategies"

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), index=True)
    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"), unique=True)
    audit_task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"))
    growth_report_id: Mapped[UUID | None] = mapped_column(ForeignKey("growth_reports.id"))
    goal: Mapped[str]
    audience: Mapped[str]
    timeframe_days: Mapped[int]
    summary: Mapped[str]
    source_report_ids: Mapped[list] = mapped_column(JSON_DOCUMENT)
