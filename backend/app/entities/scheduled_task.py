from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.task import Task
    from app.entities.workspace import Workspace


class ScheduledTask(WorkspaceRecord, Base):
    __tablename__ = "scheduled_tasks"

    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"), unique=True)
    execute_at: Mapped[datetime]

    task: Mapped["Task"] = relationship("Task", foreign_keys=[task_id], lazy="raise")
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
