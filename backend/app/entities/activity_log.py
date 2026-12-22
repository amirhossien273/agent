from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.user import User
    from app.entities.workspace import Workspace


class ActivityLog(WorkspaceRecord, Base):
    __tablename__ = "activity_logs"

    user_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    event: Mapped[str]
    detail: Mapped[dict] = mapped_column(JSON_DOCUMENT, default=dict)

    user: Mapped["User | None"] = relationship(
        "User", foreign_keys=[user_id], lazy="raise"
    )
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
