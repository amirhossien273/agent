from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.entities.base import Base, WorkspaceRecord


class GrowthConnection(WorkspaceRecord, Base):
    __tablename__ = "growth_connections"

    website_id: Mapped[UUID] = mapped_column(ForeignKey("websites.id"), unique=True)
    ga_property_id: Mapped[str | None]
    search_property: Mapped[str | None]
    encrypted_credentials: Mapped[str]
