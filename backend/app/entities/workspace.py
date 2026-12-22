from sqlalchemy.orm import Mapped, mapped_column

from app.core.db_types import JSON_DOCUMENT
from app.entities.base import Base, Record


class Workspace(Record, Base):
    __tablename__ = "workspaces"

    name: Mapped[str]
    policy: Mapped[dict] = mapped_column(JSON_DOCUMENT, default=dict)
