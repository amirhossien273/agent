from uuid import UUID

from app.entities import (
    Agent,
    Website,
)
from app.exceptions.domain import AppError
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.conversation_schema import (
    ConversationInput,
    ConversationResponse,
    ExecuteAgentInput,
    MessageInput,
    MessageResponse,
)
from app.schemas.task_schema import TaskInput
from app.services.access import Scope, require_scoped, scoped
from app.services.task_service import create_task, task_view


class ConversationService:
    def __init__(self, repository: ConversationRepository):
        self.repository = repository

    async def conversations(self, scope: Scope, page: int = 1) -> dict:
        rows = await self.repository.list_conversations(scope.workspace_id, page)
        return {
            "items": [
                ConversationResponse.model_validate(row).model_dump() for row in rows
            ]
        }

    async def new_conversation(self, body: ConversationInput, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("editor")
        await scoped(db, Website, scope.workspace_id, body.website_id)
        if body.agent_id:
            agent = await scoped(db, Agent, scope.workspace_id, body.agent_id)
            if agent.kind != "content":
                raise AppError(
                    422,
                    "content_agent_required",
                    "Use the dedicated feature for this agent.",
                )
            if not agent.enabled:
                raise AppError(409, "agent_disabled", "Select an enabled agent.")
        row = await self.repository.create(
            workspace_id=scope.workspace_id, user_id=scope.user_id, **body.model_dump()
        )
        return ConversationResponse.model_validate(row).model_dump()

    async def conversation(self, conversation_id: UUID, scope: Scope) -> dict:
        row = await require_scoped(self.repository, scope.workspace_id, conversation_id)
        messages = await self.repository.messages(row.id)
        tasks = await self.repository.tasks(scope.workspace_id, row.id)
        return {
            **ConversationResponse.model_validate(row).model_dump(),
            "messages": [
                MessageResponse.model_validate(item).model_dump()
                for item in reversed(list(messages))
            ],
            "tasks": [task_view(item, full=False) for item in tasks],
        }

    async def execute(
        self, body: ExecuteAgentInput, scope: Scope, key: str | None
    ) -> dict:
        scope.require("editor")
        db = self.repository.session
        conversation_id = body.conversation_id
        if key and not conversation_id:
            # Serialize conversation creation for retried requests in PostgreSQL.
            await WorkspaceRepository(db).lock_workspace(scope.workspace_id)
            existing = await TaskRepository(db).by_idempotency_key(
                scope.workspace_id, scope.user_id, key
            )
            if existing:
                if existing.agent_id != body.agent_id or not existing.conversation_id:
                    raise AppError(
                        409,
                        "idempotency_conflict",
                        "This idempotency key already refers to a different request.",
                    )
                conversation_id = existing.conversation_id
        if conversation_id:
            row = await require_scoped(
                self.repository, scope.workspace_id, conversation_id
            )
            if row.website_id != body.website_id or (
                body.agent_id and row.agent_id != body.agent_id
            ):
                raise AppError(
                    409,
                    "conversation_scope",
                    "Use the website and agent selected for the conversation.",
                )
        else:
            result = await self.new_conversation(
                ConversationInput(
                    website_id=body.website_id,
                    agent_id=body.agent_id,
                    title=body.prompt.strip()[:100] or "WordPress",
                ),
                scope,
            )
            conversation_id = result["id"]
        return await self.send_message(
            conversation_id,
            MessageInput(
                instruction=body.prompt,
                model_id=body.model_id,
                mode=body.execution_mode,
                parameters=body.parameters,
            ),
            scope,
            key,
        )

    async def send_message(
        self,
        conversation_id: UUID,
        body: MessageInput,
        scope: Scope,
        idempotency_key: str | None = None,
    ) -> dict:
        db = self.repository.session
        scope.require("editor")
        row = await require_scoped(
            self.repository, scope.workspace_id, conversation_id, lock=True
        )
        existed = idempotency_key and await TaskRepository(db).by_idempotency_key(
            scope.workspace_id, scope.user_id, idempotency_key
        )
        task = await create_task(
            db,
            scope,
            TaskInput(
                website_id=row.website_id,
                agent_id=row.agent_id,
                model_id=body.model_id,
                conversation_id=row.id,
                instruction=body.instruction,
                mode=body.mode,
                parameters=body.parameters,
            ),
            idempotency_key,
        )
        if not existed:
            self.repository.add_message(row.id, "user", body.instruction)
        return task_view(task)
