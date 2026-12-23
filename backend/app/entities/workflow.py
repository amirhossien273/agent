from datetime import datetime
from uuid import UUID

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord


class Workflow(WorkspaceRecord, Base):
    __tablename__ = "workflows"
    __table_args__ = (
        UniqueConstraint("workspace_id", "requester_id", "idempotency_key"),
    )

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), index=True)
    agent_id: Mapped[UUID] = mapped_column(ForeignKey("agents.id"))
    requester_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    idempotency_key: Mapped[str | None]
    name: Mapped[str]
    configuration: Mapped[dict] = mapped_column(JSON_DOCUMENT)
    interval_days: Mapped[int]
    active: Mapped[bool]
    next_run_at: Mapped[datetime | None] = mapped_column(index=True)
