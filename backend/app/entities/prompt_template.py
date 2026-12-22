from typing import TYPE_CHECKING

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, relationship

from app.entities.base import Base, WorkspaceRecord

if TYPE_CHECKING:
    from app.entities.workspace import Workspace


class PromptTemplate(WorkspaceRecord, Base):
    __tablename__ = "prompt_templates"
    __table_args__ = (UniqueConstraint("workspace_id", "name"),)

    name: Mapped[str]
    body: Mapped[str]

    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="raise")
