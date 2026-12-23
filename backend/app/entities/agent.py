from typing import TYPE_CHECKING

from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.workspace import Workspace


class Agent(WorkspaceRecord, Base):
    __tablename__ = "agents"

    name: Mapped[str]
    kind: Mapped[str] = mapped_column(default="content", server_default="content")
    instructions: Mapped[str] = mapped_column(default="")
    enabled: Mapped[bool] = mapped_column(default=True)
    allowed_tools: Mapped[list] = mapped_column(JSON_DOCUMENT, default=list)

    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
