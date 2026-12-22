from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.user import User
    from app.entities.workspace import Workspace


class WorkspaceMember(WorkspaceRecord, Base):
    __tablename__ = "workspace_members"
    __table_args__ = (UniqueConstraint("workspace_id", "user_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    role: Mapped[str]

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id], lazy="raise")
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
