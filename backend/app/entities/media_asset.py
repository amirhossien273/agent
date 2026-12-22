from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.task import Task
    from app.entities.website import Website
    from app.entities.workspace import Workspace


class MediaAsset(WorkspaceRecord, Base):
    __tablename__ = "media_assets"

    website_id: Mapped[UUID | None] = mapped_column(ForeignKey("websites.id"))
    task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"), index=True)
    storage_key: Mapped[str] = mapped_column(unique=True)
    filename: Mapped[str]
    mime_type: Mapped[str]
    size: Mapped[int]
    width: Mapped[int]
    height: Mapped[int]
    title: Mapped[str] = mapped_column(default="")
    alt_text: Mapped[str] = mapped_column(default="")
    caption: Mapped[str] = mapped_column(default="")
    description: Mapped[str] = mapped_column(default="")
    remote_id: Mapped[int | None]
    remote_url: Mapped[str | None]

    website: Mapped["Website | None"] = relationship(
        "Website", foreign_keys=[website_id], lazy="raise"
    )
    task: Mapped["Task | None"] = relationship(
        "Task", foreign_keys=[task_id], lazy="raise"
    )
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
