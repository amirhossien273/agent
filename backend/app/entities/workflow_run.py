from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord


class WorkflowRun(WorkspaceRecord, Base):
    __tablename__ = "workflow_runs"
    __table_args__ = (UniqueConstraint("workflow_id", "scheduled_for"),)

    workflow_id: Mapped[UUID] = mapped_column(ForeignKey("workflows.id"), index=True)
    scheduled_for: Mapped[datetime]
    state: Mapped[str] = mapped_column(index=True)
    next_check_at: Mapped[datetime] = mapped_column(index=True)
    readiness_task_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("tasks.id", name="fk_workflow_runs_readiness_task_id_tasks")
    )
    posts_audit_task_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("tasks.id", name="fk_workflow_runs_posts_audit_task_id_tasks")
    )
    audit_task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"))
    growth_task_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("tasks.id", name="fk_workflow_runs_growth_task_id_tasks")
    )
    strategy_task_id: Mapped[UUID | None] = mapped_column(ForeignKey("tasks.id"))
    strategy_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("content_strategies.id")
    )
    content_task_ids: Mapped[list] = mapped_column(JSON_DOCUMENT, default=list)
    error: Mapped[str | None]
