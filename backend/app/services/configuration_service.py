from sqlalchemy.exc import IntegrityError

from app.core.security import encrypt
from app.entities import (
    AIProviderConfig,
    PromptTemplate,
)
from app.exceptions.domain import AppError
from app.repositories.base_repository import BaseRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.workspace_schema import (
    PolicyInput,
    PromptInput,
    PromptResponse,
    ProviderInput,
    ProviderResponse,
)
from app.services.access import Scope, audit
from app.tools.registry import registry


class ConfigurationService:
    def __init__(self, repository: WorkspaceRepository):
        self.repository = repository

    async def templates(self, scope: Scope, page: int = 1) -> dict:
        rows = await self.repository.recent(
            PromptTemplate, scope.workspace_id, page, 30
        )
        return {
            "items": [PromptResponse.model_validate(row).model_dump() for row in rows]
        }

    async def create_template(self, body: PromptInput, scope: Scope) -> dict:
        scope.require("editor")
        try:
            row = await BaseRepository(self.repository.session, PromptTemplate).create(
                workspace_id=scope.workspace_id, **body.model_dump()
            )
        except IntegrityError as error:
            raise AppError(
                409, "duplicate_template", "A template already uses this name."
            ) from error
        return PromptResponse.model_validate(row).model_dump()

    async def providers(self, scope: Scope) -> dict:
        rows = await self.repository.recent(
            AIProviderConfig, scope.workspace_id, 1, 100
        )
        return {
            "items": [ProviderResponse.model_validate(row).model_dump() for row in rows]
        }

    async def create_provider(self, body: ProviderInput, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("admin")
        row = await BaseRepository(db, AIProviderConfig).create(
            workspace_id=scope.workspace_id,
            name=body.name,
            kind="arvancloud",
            model=body.model,
            image_model=body.image_model,
            encrypted_api_key=encrypt(body.api_key.get_secret_value())
            if body.api_key
            else None,
            options=body.model_dump(
                include={"max_tokens", "temperature"}, exclude_none=True
            ),
        )
        audit(db, scope, "provider.created", provider_id=str(row.id))
        return ProviderResponse.model_validate(row).model_dump()

    async def policy(self, scope: Scope) -> dict:
        row = await self.repository.get_by_id(scope.workspace_id)
        return PolicyInput.model_validate(row.policy).model_dump()

    async def change_policy(self, body: PolicyInput, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("admin")
        for name in body.automatic_tools:
            if registry.get(name).policy != "remote":
                raise AppError(
                    422,
                    "invalid_automatic_tool",
                    "Select a draft or media tool for automatic execution.",
                )
        for name in body.blocked_tools:
            registry.get(name)
        row = await self.repository.lock_workspace(scope.workspace_id)
        row.policy = body.model_dump()
        audit(db, scope, "workspace.policy_updated")
        return row.policy
