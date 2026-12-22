from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.entities.base import Base, Record

if TYPE_CHECKING:
    from app.entities.conversation import Conversation


class Message(Record, Base):
    __tablename__ = "messages"

    conversation_id: Mapped[UUID] = mapped_column(
        ForeignKey("conversations.id"), index=True
    )
    role: Mapped[str]
    body: Mapped[str]

    conversation: Mapped["Conversation"] = relationship(
        "Conversation", foreign_keys=[conversation_id], lazy="raise"
    )
