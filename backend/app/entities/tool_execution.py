from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.entities.base import Base, Record

if TYPE_CHECKING:
    from app.entities.task_step import TaskStep


class ToolExecution(Record, Base):
    __tablename__ = "tool_executions"

    step_id: Mapped[UUID] = mapped_column(ForeignKey("task_steps.id"), index=True)
    state: Mapped[str]
    duration_ms: Mapped[int | None]
    detail: Mapped[str | None]

    step: Mapped["TaskStep"] = relationship(
        "TaskStep", foreign_keys=[step_id], lazy="raise"
    )
