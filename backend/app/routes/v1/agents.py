from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.dependencies.controllers import AgentControllerDep, ConversationControllerDep
from app.dependencies.request import (
    CurrentScope,
    IdempotencyKey,
)
from app.schemas.agent_schema import AgentInput, AgentPatch, AgentResponse, ToolResponse
from app.schemas.conversation_schema import ExecuteAgentInput
from app.schemas.responses import ItemsResponse
from app.schemas.task_schema import TaskResponse

router = APIRouter(tags=["workspace"])


@router.get("/tools", response_model=list[ToolResponse])
async def tools(controller: AgentControllerDep, scope: CurrentScope) -> list:
    return await controller.tools(scope)


@router.get("/agents", response_model=ItemsResponse[AgentResponse])
async def agents(
    controller: AgentControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
) -> dict:
    return await controller.agents(scope, page)


@router.post("/agents", status_code=201, response_model=AgentResponse)
async def create_agent(
    body: AgentInput, controller: AgentControllerDep, scope: CurrentScope
) -> dict:
    return await controller.create_agent(body, scope)


@router.post("/agents/execute", status_code=202, response_model=TaskResponse)
async def execute_agent(
    body: ExecuteAgentInput,
    controller: ConversationControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
) -> dict:
    return await controller.execute(body, scope, idempotency_key)


@router.get("/agents/{agent_id}", response_model=AgentResponse)
async def agent(
    agent_id: UUID, controller: AgentControllerDep, scope: CurrentScope
) -> dict:
    return await controller.agent(agent_id, scope)


@router.patch("/agents/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID,
    body: AgentPatch,
    controller: AgentControllerDep,
    scope: CurrentScope,
) -> dict:
    return await controller.update_agent(agent_id, body, scope)
