from uuid import UUID

from app.core.config import settings
from app.core.security import encrypt
from app.entities import AIProviderConfig
from app.exceptions.domain import AppError
from app.integrations.arvancloud.client import normalize_base_url
from app.repositories.ai_model_repository import AIModelRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.ai_model_schema import AIModelCreate, AIModelUpdate
from app.services.access import Scope, audit, require_scoped

OPTION_FIELDS = {
    "base_url",
    "max_tokens",
    "temperature",
    "supports_tool_calling",
    "supports_structured_output",
    "active",
    "is_default",
}


def trusted_arvan_url(value: str | None = None) -> str:
    config = settings()
    candidate = value or config.arvan_base_url
    if not candidate:
        raise AppError(
            409,
            "arvan_url_not_configured",
            "Set ARVAN_BASE_URL to the ArvanCloud endpoint base URL.",
        )
    allowed = {normalize_base_url(url) for url in config.arvan_allowed_base_urls}
    if config.arvan_base_url:
        allowed.add(normalize_base_url(config.arvan_base_url))
    selected = normalize_base_url(candidate)
    if selected not in allowed:
        raise AppError(
            422,
            "untrusted_arvan_url",
            "Use an ArvanCloud base URL configured by the server operator.",
        )
    return selected


def model_view(row: AIProviderConfig) -> dict:
    options = row.options
    config = settings()
    endpoint = options.get("base_url") or config.arvan_base_url
    env_key = (
        config.arvan_api_key
        and config.arvan_base_url
        and endpoint == normalize_base_url(config.arvan_base_url)
    )
    return {
        "id": row.id,
        "name": row.name,
        "provider": "arvancloud",
        "model": row.model,
        "base_url": endpoint,
        "max_tokens": options.get("max_tokens") or settings().arvan_max_tokens,
        "temperature": options.get("temperature"),
        "supports_tool_calling": options.get("supports_tool_calling", False),
        "supports_structured_output": options.get("supports_structured_output", False),
        "active": options.get("active", True),
        "is_default": options.get("is_default", False),
        "has_credentials": bool(row.encrypted_api_key or env_key),
    }


class AIModelService:
    def __init__(self, repository: AIModelRepository):
        self.repository = repository

    async def list_models(self, scope: Scope) -> dict:
        models = await self.repository.workspace_models(scope.workspace_id)
        visible = [
            row
            for row in models
            if scope.role == "admin" or row.options.get("active", True)
        ]
        return {"items": [model_view(row) for row in visible]}

    async def get_model(self, workspace_id: UUID, identifier: UUID) -> AIProviderConfig:
        model = await require_scoped(self.repository, workspace_id, identifier)
        if model.kind != "arvancloud":
            raise AppError(
                404, "ai_model_not_found", "The ArvanCloud model was not found."
            )
        return model

    async def require_active(
        self, workspace_id: UUID, identifier: UUID
    ) -> AIProviderConfig:
        model = await self.get_model(workspace_id, identifier)
        if not model.options.get("active", True):
            raise AppError(
                409, "ai_model_disabled", "Select an enabled ArvanCloud model."
            )
        return model

    async def set_default(self, workspace_id: UUID, model: AIProviderConfig) -> None:
        for other in await self.repository.workspace_models(workspace_id):
            if other.id != model.id and other.options.get("is_default"):
                other.options = {**other.options, "is_default": False}

    async def create_model(self, scope: Scope, body: AIModelCreate) -> dict:
        scope.require("admin")
        options = body.model_dump(include=OPTION_FIELDS)
        options["base_url"] = trusted_arvan_url(body.base_url)
        if body.is_default and not body.active:
            raise AppError(
                422, "invalid_default_model", "The default model must be enabled."
            )
        await WorkspaceRepository(self.repository.session).lock_workspace(
            scope.workspace_id
        )
        model = await self.repository.create(
            workspace_id=scope.workspace_id,
            kind="arvancloud",
            name=body.name,
            model=body.model,
            encrypted_api_key=encrypt(body.api_key.get_secret_value())
            if body.api_key
            else None,
            options=options,
        )
        if body.is_default:
            await self.set_default(scope.workspace_id, model)
        audit(
            self.repository.session, scope, "ai_model.created", model_id=str(model.id)
        )
        return model_view(model)

    async def update_model(
        self, scope: Scope, identifier: UUID, body: AIModelUpdate
    ) -> dict:
        scope.require("admin")
        await WorkspaceRepository(self.repository.session).lock_workspace(
            scope.workspace_id
        )
        model = await self.get_model(scope.workspace_id, identifier)
        changes = body.model_dump(include=OPTION_FIELDS, exclude_unset=True)
        for key in (
            "max_tokens",
            "supports_tool_calling",
            "supports_structured_output",
            "active",
            "is_default",
        ):
            if changes.get(key) is None:
                changes.pop(key, None)
        options = {**model.options, **changes}
        options["base_url"] = trusted_arvan_url(options.get("base_url"))
        if options.get("is_default") and not options.get("active", True):
            if body.is_default:
                raise AppError(
                    422, "invalid_default_model", "The default model must be enabled."
                )
            options["is_default"] = False
        for key in ("name", "model"):
            if getattr(body, key) is not None:
                setattr(model, key, getattr(body, key))
        if "api_key" in body.model_fields_set:
            model.encrypted_api_key = (
                encrypt(body.api_key.get_secret_value()) if body.api_key else None
            )
        model.options = options
        if options.get("is_default"):
            await self.set_default(scope.workspace_id, model)
        audit(
            self.repository.session, scope, "ai_model.updated", model_id=str(model.id)
        )
        return model_view(model)

    async def test_model(self, scope: Scope, identifier: UUID) -> dict:
        scope.require("admin")
        from app.services.ai_service import build_provider

        model = await self.require_active(scope.workspace_id, identifier)
        provider = build_provider(scope.workspace_id, None, model, max_tokens=256)
        await provider.generate_text("Reply with the single word OK.", {})
        audit(self.repository.session, scope, "ai_model.tested", model_id=str(model.id))
        return {"id": model.id, "status": "connected", "model": model.model}
