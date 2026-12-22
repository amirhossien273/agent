from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, Record

if TYPE_CHECKING:
    from app.entities.task import Task


class TaskStep(Record, Base):
    __tablename__ = "task_steps"
    __table_args__ = (UniqueConstraint("task_id", "position"),)

    task_id: Mapped[UUID] = mapped_column(ForeignKey("tasks.id"), index=True)
    position: Mapped[int]
    tool: Mapped[str]
    state: Mapped[str]
    arguments: Mapped[dict] = mapped_column(JSON_DOCUMENT)
    result: Mapped[dict] = mapped_column(JSON_DOCUMENT, default=dict)

    task: Mapped["Task"] = relationship("Task", foreign_keys=[task_id], lazy="raise")
