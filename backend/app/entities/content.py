from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.task import Task
    from app.entities.website import Website
    from app.entities.workspace import Workspace


class Content(WorkspaceRecord, Base):
    __tablename__ = "contents"
    __table_args__ = (UniqueConstraint("website_id", "remote_kind", "remote_id"),)

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), index=True)
    task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"), index=True)
    kind: Mapped[str]
    title: Mapped[str]
    slug: Mapped[str]
    language: Mapped[str]
    status: Mapped[str] = mapped_column(default="draft")
    document: Mapped[dict] = mapped_column(JSON_DOCUMENT)
    remote_kind: Mapped[str | None]
    remote_id: Mapped[int | None]
    remote_url: Mapped[str | None]
    remote_version: Mapped[int | None]
    remote_modified_gmt: Mapped[str | None]
    seo_sync: Mapped[str] = mapped_column(default="local_only")

    website: Mapped["Website"] = relationship(
        "Website", foreign_keys=[website_id], lazy="raise"
    )
    task: Mapped["Task | None"] = relationship(
        "Task", foreign_keys=[task_id], lazy="raise"
    )
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
