from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.ai_provider import AIProviderConfig
    from app.entities.workspace import Workspace


class Website(WorkspaceRecord, Base):
    __tablename__ = "websites"
    __table_args__ = (
        Index(
            "uq_live_website_url",
            "workspace_id",
            "url",
            unique=True,
            postgresql_where=text("deleted_at IS NULL"),
            sqlite_where=text("deleted_at IS NULL"),
        ),
    )

    name: Mapped[str]
    url: Mapped[str]
    language: Mapped[str] = mapped_column(default="en")
    timezone: Mapped[str] = mapped_column(default="UTC")
    default_status: Mapped[str] = mapped_column(default="draft")
    website_type: Mapped[str] = mapped_column(default="blog")
    active: Mapped[bool] = mapped_column(default=True)
    connection_status: Mapped[str] = mapped_column(default="untested")
    last_connected_at: Mapped[datetime | None]
    deleted_at: Mapped[datetime | None]
    capabilities: Mapped[dict] = mapped_column(JSON_DOCUMENT, default=dict)
    seo_criteria: Mapped[list] = mapped_column(
        JSON_DOCUMENT, default=list, server_default="[]"
    )
    restrictions: Mapped[dict] = mapped_column(JSON_DOCUMENT, default=dict)
    provider_id: Mapped[UUID | None] = mapped_column(ForeignKey("ai_providers.id"))

    provider: Mapped["AIProviderConfig | None"] = relationship(
        "AIProviderConfig", foreign_keys=[provider_id], lazy="raise"
    )
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
