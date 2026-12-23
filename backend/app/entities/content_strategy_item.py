from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord


class ContentStrategyItem(WorkspaceRecord, Base):
    __tablename__ = "content_strategy_items"
    __table_args__ = (UniqueConstraint("strategy_id", "position"),)

    strategy_id: Mapped[UUID] = mapped_column(
        ForeignKey("content_strategies.id"), index=True
    )
    position: Mapped[int]
    title: Mapped[str]
    keyword: Mapped[str]
    objective: Mapped[str]
    rationale: Mapped[str]
    brief: Mapped[str]
    priority: Mapped[str]
    source_report_ids: Mapped[list] = mapped_column(JSON_DOCUMENT)
    content_type: Mapped[str] = mapped_column(default="article", server_default="article")
    target_collection: Mapped[str | None]
    target_remote_id: Mapped[int | None]
    task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"), unique=True)
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
