from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import Conversation, Message, Task
from app.repositories.base_repository import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Conversation)

    async def list_conversations(self, workspace_id: UUID, page: int):
        query = (
            self.query()
            .where(Conversation.workspace_id == workspace_id)
            .order_by(Conversation.created_at.desc(), Conversation.id)
        )
        return await self.get_all(query.offset((page - 1) * 30).limit(30))

    async def messages(
        self, conversation_id: UUID, limit: int = 100, before: datetime | None = None
    ):
        query = select(Message).where(Message.conversation_id == conversation_id)
        if before is not None:
            query = query.where(Message.created_at <= before)
        return (
            await self.session.scalars(
                query.order_by(Message.created_at.desc(), Message.id.desc()).limit(
                    limit
                )
            )
        ).all()

    async def tasks(self, workspace_id: UUID, conversation_id: UUID):
        return (
            await self.session.scalars(
                select(Task)
                .where(
                    Task.conversation_id == conversation_id,
                    Task.workspace_id == workspace_id,
                )
                .order_by(Task.created_at.desc())
                .limit(30)
            )
        ).all()

    def add_message(self, conversation_id: UUID, role: str, body: str) -> None:
        self.session.add(Message(conversation_id=conversation_id, role=role, body=body))
