from uuid import UUID

from app.schemas.conversation_schema import (
    ConversationInput,
    ExecuteAgentInput,
    MessageInput,
)
from app.services.access import Scope
from app.services.conversation_service import ConversationService


class ConversationController:
    def __init__(self, service: ConversationService):
        self.service = service

    async def conversations(self, scope: Scope, page: int = 1) -> dict:
        return await self.service.conversations(scope, page)

    async def new_conversation(self, body: ConversationInput, scope: Scope) -> dict:
        return await self.service.new_conversation(body, scope)

    async def conversation(self, conversation_id: UUID, scope: Scope) -> dict:
        return await self.service.conversation(conversation_id, scope)

    async def execute(
        self, body: ExecuteAgentInput, scope: Scope, key: str | None
    ) -> dict:
        return await self.service.execute(body, scope, key)

    async def send_message(
        self,
        conversation_id: UUID,
        body: MessageInput,
        scope: Scope,
        idempotency_key: str | None = None,
    ) -> dict:
        return await self.service.send_message(
            conversation_id, body, scope, idempotency_key
        )
