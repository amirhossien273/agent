from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.task import Task
    from app.entities.workspace import Workspace


class AIUsageLog(WorkspaceRecord, Base):
    __tablename__ = "ai_usage_logs"
    __table_args__ = (
        Index("ix_ai_usage_workspace_created", "workspace_id", "created_at"),
    )

    task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"))
    model: Mapped[str]
    operation: Mapped[str]
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
    duration_ms: Mapped[int]
    estimated_cost: Mapped[float | None]

    task: Mapped["Task | None"] = relationship(
        "Task", foreign_keys=[task_id], lazy="raise"
    )
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
