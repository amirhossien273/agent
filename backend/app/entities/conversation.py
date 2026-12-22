from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.agent import Agent
    from app.entities.user import User
    from app.entities.website import Website
    from app.entities.workspace import Workspace


class Conversation(WorkspaceRecord, Base):
    __tablename__ = "conversations"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"))
    agent_id: Mapped[UUID | None] = mapped_column(ForeignKey("agents.id"))
    title: Mapped[str]

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id], lazy="raise")
    website: Mapped["Website"] = relationship(
        "Website", foreign_keys=[website_id], lazy="raise"
    )
    agent: Mapped["Agent | None"] = relationship(
        "Agent", foreign_keys=[agent_id], lazy="raise"
    )
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
