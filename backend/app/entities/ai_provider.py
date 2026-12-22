from typing import TYPE_CHECKING

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.workspace import Workspace


class AIProviderConfig(WorkspaceRecord, Base):
    __tablename__ = "ai_providers"

    name: Mapped[str]
    kind: Mapped[str] = mapped_column(default="arvancloud")
    model: Mapped[str]
    image_model: Mapped[str | None]
    encrypted_api_key: Mapped[str | None]
    options: Mapped[dict] = mapped_column(JSON_DOCUMENT, default=dict)

    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
