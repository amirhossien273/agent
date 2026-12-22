from uuid import UUID

from fastapi import APIRouter

from app.dependencies.controllers import AIModelControllerDep
from app.dependencies.request import CurrentScope
from app.schemas.ai_model_schema import (
    AIModelCreate,
    AIModelResponse,
    AIModelTestResponse,
    AIModelUpdate,
)
from app.schemas.responses import ItemsResponse

router = APIRouter(prefix="/ai-models", tags=["ai-models"])


@router.get("", response_model=ItemsResponse[AIModelResponse])
async def list_ai_models(controller: AIModelControllerDep, scope: CurrentScope) -> dict:
    return await controller.list(scope)


@router.post("", status_code=201, response_model=AIModelResponse)
async def create_ai_model(
    controller: AIModelControllerDep, scope: CurrentScope, body: AIModelCreate
) -> dict:
    return await controller.create(scope, body)


@router.patch("/{model_id}", response_model=AIModelResponse)
async def update_ai_model(
    controller: AIModelControllerDep,
    scope: CurrentScope,
    model_id: UUID,
    body: AIModelUpdate,
) -> dict:
    return await controller.update(scope, model_id, body)


@router.post("/{model_id}/test", response_model=AIModelTestResponse)
async def test_ai_model(
    controller: AIModelControllerDep, scope: CurrentScope, model_id: UUID
) -> dict:
    return await controller.test(scope, model_id)
