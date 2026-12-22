from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies.controllers import ConfigurationControllerDep
from app.dependencies.request import (
    CurrentScope,
)
from app.schemas.responses import ItemsResponse
from app.schemas.workspace_schema import (
    PolicyInput,
    PromptInput,
    PromptResponse,
    ProviderInput,
    ProviderResponse,
)

router = APIRouter(tags=["workspace"])


@router.get("/prompt-templates", response_model=ItemsResponse[PromptResponse])
async def templates(
    controller: ConfigurationControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
) -> dict:
    return await controller.templates(scope, page)


@router.post("/prompt-templates", status_code=201, response_model=PromptResponse)
async def create_template(
    body: PromptInput, controller: ConfigurationControllerDep, scope: CurrentScope
) -> dict:
    return await controller.create_template(body, scope)


@router.get("/providers", response_model=ItemsResponse[ProviderResponse])
async def providers(
    controller: ConfigurationControllerDep, scope: CurrentScope
) -> dict:
    return await controller.providers(scope)


@router.post("/providers", status_code=201, response_model=ProviderResponse)
async def create_provider(
    body: ProviderInput, controller: ConfigurationControllerDep, scope: CurrentScope
) -> dict:
    return await controller.create_provider(body, scope)


@router.get("/workspaces/policy", response_model=PolicyInput)
async def policy(controller: ConfigurationControllerDep, scope: CurrentScope) -> dict:
    return await controller.policy(scope)


@router.put("/workspaces/policy", response_model=PolicyInput)
async def change_policy(
    body: PolicyInput, controller: ConfigurationControllerDep, scope: CurrentScope
) -> dict:
    return await controller.change_policy(body, scope)
