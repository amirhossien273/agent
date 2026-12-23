from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord


class SiteReadinessReport(WorkspaceRecord, Base):
    __tablename__ = "site_readiness_reports"

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), index=True)
    strategy_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("content_strategies.id"), unique=True
    )
    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"), unique=True)
    stage: Mapped[str]
    assessment: Mapped[dict] = mapped_column(JSON_DOCUMENT)
    inventory: Mapped[dict] = mapped_column(JSON_DOCUMENT)
