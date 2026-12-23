from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.task import Task
    from app.entities.website import Website


class SEOAuditReport(WorkspaceRecord, Base):
    __tablename__ = "seo_audit_reports"
    __table_args__ = (UniqueConstraint("task_id", "collection", "remote_id"),)

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), index=True)
    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"), index=True)
    collection: Mapped[str]
    remote_id: Mapped[int]
    title: Mapped[str]
    keyword: Mapped[str]
    modified_gmt: Mapped[str | None]
    findings: Mapped[list] = mapped_column(JSON_DOCUMENT)

    website: Mapped["Website"] = relationship("Website", lazy="raise")
    task: Mapped["Task"] = relationship("Task", lazy="raise")
