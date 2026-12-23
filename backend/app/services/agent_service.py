from uuid import UUID

from app.entities import (
    Agent,
)
from app.exceptions.domain import AppError
from app.repositories.agent_repository import AgentRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.agent_schema import AgentInput, AgentPatch
from app.services.access import Scope, audit, require_scoped
from app.tools.registry import registry


class AgentService:
    def __init__(self, repository: AgentRepository):
        self.repository = repository

    async def tools(self, scope: Scope) -> list:
        return registry.catalog()

    async def agents(self, scope: Scope, page: int = 1) -> dict:
        rows = await self.repository.list_agents(scope.workspace_id, page)
        return {
            "items": [
                agent_view(
                    agent, "name", "kind", "instructions", "enabled", "allowed_tools"
                )
                for agent in rows
            ]
        }

    async def create_agent(self, body: AgentInput, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("manager")
        body.allowed_tools = validate_tools(body.kind, body.allowed_tools)
        row = await self.repository.create(
            workspace_id=scope.workspace_id, **body.model_dump()
        )
        audit(db, scope, "agent.created", agent_id=str(row.id))
        return agent_view(
            row, "name", "kind", "instructions", "enabled", "allowed_tools"
        )

    async def agent(self, agent_id: UUID, scope: Scope) -> dict:
        return agent_view(
            await require_scoped(self.repository, scope.workspace_id, agent_id),
            "name",
            "kind",
            "instructions",
            "enabled",
            "allowed_tools",
        )

    async def update_agent(
        self, agent_id: UUID, body: AgentPatch, scope: Scope
    ) -> dict:
        db = self.repository.session
        scope.require("manager")
        row = await require_scoped(
            self.repository, scope.workspace_id, agent_id, lock=True
        )
        if body.allowed_tools is not None:
            body.allowed_tools = validate_tools(row.kind, body.allowed_tools)
        for field, value in body.model_dump(exclude_none=True).items():
            setattr(row, field, value)
        audit(db, scope, "agent.updated", agent_id=str(row.id))
        return agent_view(
            row, "name", "kind", "instructions", "enabled", "allowed_tools"
        )


def agent_view(row: Agent, *fields: str) -> dict:
    return {"id": row.id, **{field: getattr(row, field) for field in fields}}


def validate_tools(kind: str, names: list[str]) -> list[str]:
    if kind == "growth":
        if names and names != ["collect_growth_report"]:
            raise AppError(
                422, "growth_tools", "Growth agents can only collect analytics."
            )
        return ["collect_growth_report"]
    if kind == "workflow":
        if names:
            raise AppError(
                422,
                "workflow_tools",
                "Workflow agents coordinate persisted tasks only.",
            )
        return []
    if kind == "strategy":
        if names and names != ["generate_content_strategy"]:
            raise AppError(
                422, "strategy_tools", "Strategy agents can only plan content."
            )
        return ["generate_content_strategy"]
    if kind == "seo":
        names = names or ["audit_website_seo"]
        if "audit_website_seo" not in names or any(
            registry.get(name).policy != "read" for name in names
        ):
            raise AppError(
                422,
                "seo_tools",
                "SEO agents must have the audit tool and only read tools.",
            )
    else:
        for name in names:
            registry.get(name)
    return names


async def default_seo_agent(db, scope: Scope) -> Agent:
    """Resolve the dedicated workspace agent without requiring a UI selection."""
    await WorkspaceRepository(db).lock_workspace(scope.workspace_id)
    repository = AgentRepository(db)
    agent = await repository.default_seo_agent(scope.workspace_id)
    if agent is None:
        agent = await repository.create(
            workspace_id=scope.workspace_id,
            name="SEO Agent",
            kind="seo",
            enabled=True,
            instructions="Analyze SEO only; report evidence and actionable suggestions. Never modify website content.",
            allowed_tools=["audit_website_seo"],
        )
        audit(db, scope, "agent.seo_provisioned", agent_id=str(agent.id))
    if not agent.enabled:
        raise AppError(
            409,
            "agent_disabled",
            "The SEO agent is disabled. A workspace manager must enable it.",
        )
    return agent


async def default_strategy_agent(db, scope: Scope) -> Agent:
    await WorkspaceRepository(db).lock_workspace(scope.workspace_id)
    repository = AgentRepository(db)
    agent = await repository.default_agent(scope.workspace_id, "strategy")
    if agent is None:
        agent = await repository.create(
            workspace_id=scope.workspace_id,
            name="Content Strategist",
            kind="strategy",
            enabled=True,
            instructions="Plan content, never publish or edit WordPress.",
            allowed_tools=["generate_content_strategy"],
        )
        audit(db, scope, "agent.strategy_provisioned", agent_id=str(agent.id))
    if not agent.enabled:
        raise AppError(409, "agent_disabled", "The content strategist is disabled.")
    return agent


async def default_growth_agent(db, scope: Scope) -> Agent:
    await WorkspaceRepository(db).lock_workspace(scope.workspace_id)
    repository = AgentRepository(db)
    agent = await repository.default_agent(scope.workspace_id, "growth")
    if agent is None:
        agent = await repository.create(
            workspace_id=scope.workspace_id,
            name="Growth Analyst",
            kind="growth",
            enabled=True,
            instructions="Measure actual performance without modifying the website.",
            allowed_tools=["collect_growth_report"],
        )
        audit(db, scope, "agent.growth_provisioned", agent_id=str(agent.id))
    if not agent.enabled:
        raise AppError(409, "agent_disabled", "The growth analyst is disabled.")
    return agent
