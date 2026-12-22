from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.agent import Agent
    from app.entities.conversation import Conversation
    from app.entities.user import User
    from app.entities.website import Website
    from app.entities.workspace import Workspace


class Task(WorkspaceRecord, Base):
    __tablename__ = "tasks"
    __table_args__ = (
        UniqueConstraint("workspace_id", "requester_id", "idempotency_key"),
        Index("ix_tasks_queue", "state", "available_at"),
    )

    requester_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"))
    conversation_id: Mapped[UUID | None] = mapped_column(ForeignKey("conversations.id"))
    agent_id: Mapped[UUID | None] = mapped_column(ForeignKey("agents.id"))
    state: Mapped[str] = mapped_column(default="pending")
    mode: Mapped[str] = mapped_column(default="review")
    payload: Mapped[dict] = mapped_column(JSON_DOCUMENT)
    plan: Mapped[list] = mapped_column(JSON_DOCUMENT, default=list)
    result: Mapped[dict] = mapped_column(JSON_DOCUMENT, default=dict)
    idempotency_key: Mapped[str | None]
    available_at: Mapped[datetime] = mapped_column(server_default=func.now())
    lease_until: Mapped[datetime | None]
    lease_token: Mapped[UUID | None]
    worker_id: Mapped[str | None]
    attempts: Mapped[int] = mapped_column(default=0)
    max_attempts: Mapped[int] = mapped_column(default=3)
    cancel_requested: Mapped[bool] = mapped_column(default=False)
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    error: Mapped[str | None]

    requester: Mapped["User"] = relationship(
        "User", foreign_keys=[requester_id], lazy="raise"
    )
    website: Mapped["Website"] = relationship(
        "Website", foreign_keys=[website_id], lazy="raise"
    )
    conversation: Mapped["Conversation | None"] = relationship(
        "Conversation", foreign_keys=[conversation_id], lazy="raise"
    )
    agent: Mapped["Agent | None"] = relationship(
        "Agent", foreign_keys=[agent_id], lazy="raise"
    )
    approver: Mapped["User | None"] = relationship(
        "User", foreign_keys=[approved_by], lazy="raise"
    )
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
