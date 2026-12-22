import json
from datetime import UTC, datetime, time
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.core.database import session_factory
from app.core.security import decrypt, now
from app.entities import AIProviderConfig, Website
from app.exceptions.domain import AppError
from app.integrations.ai.provider import AIProvider
from app.integrations.arvancloud.client import ArvanCloudClient, normalize_base_url
from app.integrations.arvancloud.provider import ArvanCloudProvider
from app.repositories.ai_model_repository import AIModelRepository
from app.repositories.ai_usage_repository import AIUsageRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.ai_model_service import AIModelService, trusted_arvan_url


class AIUsageService:
    def __init__(
        self,
        sessions: async_sessionmaker[AsyncSession],
        workspace_id: UUID,
        task_id: UUID | None,
    ):
        self.sessions = sessions
        self.workspace_id = workspace_id
        self.task_id = task_id

    async def reserve(
        self, operation: str, model: str, data: dict, max_tokens: int
    ) -> UUID:
        config = settings()
        estimated = config.arvan_image_usd_per_image if operation == "image" else None
        input_price = config.arvan_input_usd_per_million
        output_price = config.arvan_output_usd_per_million
        if (
            operation != "image"
            and input_price is not None
            and output_price is not None
        ):
            # UTF-8 bytes and protocol overhead provide a conservative text reservation.
            input_bound = (
                len(json.dumps(data, ensure_ascii=False, default=str).encode()) + 2048
            )
            estimated = (
                input_bound * input_price + max_tokens * output_price
            ) / 1_000_000

        async with self.sessions() as db, db.begin():
            workspace = await WorkspaceRepository(db).lock_workspace(self.workspace_id)
            records = AIUsageRepository(db)
            budget = config.workspace_daily_ai_budget_usd
            local_budget = workspace.policy.get("daily_ai_budget_usd")
            if local_budget is not None:
                budget = local_budget if budget is None else min(budget, local_budget)
            if budget is not None:
                if estimated is None:
                    raise AppError(
                        409,
                        "missing_ai_pricing",
                        "Configure AI pricing to enforce the spending limit.",
                    )
                today = datetime.combine(now().date(), time.min, tzinfo=UTC)
                if (
                    await records.spent_since(self.workspace_id, today) + estimated
                    > budget
                ):
                    raise AppError(
                        409,
                        "ai_budget",
                        "The workspace's daily AI budget has been reached.",
                    )
            record = await records.create(
                workspace_id=self.workspace_id,
                task_id=self.task_id,
                model=model,
                operation=operation,
                duration_ms=0,
                estimated_cost=estimated,
            )
            return record.id

    async def finish(
        self, record_id: UUID, operation: str, duration: int, usage: object
    ) -> None:
        async with self.sessions() as db, db.begin():
            record = await AIUsageRepository(db).get_by_id(record_id)
            record.duration_ms = duration
            if usage:
                record.input_tokens = getattr(usage, "input_tokens", 0) or 0
                record.output_tokens = getattr(usage, "output_tokens", 0) or 0
                input_price = settings().arvan_input_usd_per_million
                output_price = settings().arvan_output_usd_per_million
                if (
                    operation != "image"
                    and input_price is not None
                    and output_price is not None
                ):
                    record.estimated_cost = (
                        record.input_tokens * input_price
                        + record.output_tokens * output_price
                    ) / 1_000_000


def build_provider(
    workspace_id: UUID,
    task_id: UUID | None,
    config: AIProviderConfig | None,
    *,
    max_tokens: int | None = None,
) -> ArvanCloudProvider:
    shared = settings()
    options = config.options if config else {}
    base_url = trusted_arvan_url(options.get("base_url"))
    model = config.model if config else shared.arvan_default_model
    if not model:
        raise AppError(
            409,
            "provider_not_configured",
            "Select an ArvanCloud model or set ARVAN_DEFAULT_MODEL.",
        )
    key = (
        decrypt(config.encrypted_api_key)
        if config and config.encrypted_api_key
        else None
    )
    if (
        not key
        and shared.arvan_api_key
        and shared.arvan_base_url
        and base_url == normalize_base_url(shared.arvan_base_url)
    ):
        key = shared.arvan_api_key.get_secret_value()
    if not key:
        raise AppError(
            409,
            "provider_not_configured",
            "Configure an ArvanCloud API key for this endpoint.",
        )
    return ArvanCloudProvider(
        ArvanCloudClient(base_url, key, shared.arvan_request_timeout),
        model=model,
        max_tokens=max_tokens or options.get("max_tokens") or shared.arvan_max_tokens,
        temperature=options.get("temperature", shared.arvan_temperature),
        supports_tool_calling=options.get(
            "supports_tool_calling", shared.arvan_default_tool_calling
        ),
        supports_structured_output=options.get(
            "supports_structured_output", shared.arvan_default_structured_output
        ),
        usage=AIUsageService(session_factory(), workspace_id, task_id),
        image_model=(config.image_model if config else None)
        or shared.arvan_image_model,
    )


async def provider_for(
    db: AsyncSession,
    website: Website,
    task_id: UUID,
    model_id: UUID | None = None,
) -> AIProvider:
    repository = AIModelRepository(db)
    if model_id:
        config = await AIModelService(repository).require_active(
            website.workspace_id, model_id
        )
    else:
        config = (
            await repository.get_scoped(website.workspace_id, website.provider_id)
            if website.provider_id
            else None
        )
        if (
            not config
            or config.kind != "arvancloud"
            or not config.options.get("active", True)
        ):
            config = next(
                (
                    row
                    for row in await repository.workspace_models(website.workspace_id)
                    if row.options.get("is_default") and row.options.get("active", True)
                ),
                None,
            )
    return build_provider(website.workspace_id, task_id, config)
