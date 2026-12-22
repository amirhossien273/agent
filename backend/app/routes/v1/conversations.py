from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.dependencies.controllers import ConversationControllerDep
from app.dependencies.request import (
    CurrentScope,
    IdempotencyKey,
)
from app.schemas.conversation_schema import (
    ConversationDetailResponse,
    ConversationInput,
    ConversationResponse,
    MessageInput,
)
from app.schemas.responses import ItemsResponse
from app.schemas.task_schema import TaskResponse

router = APIRouter(tags=["workspace"])


@router.get("/conversations", response_model=ItemsResponse[ConversationResponse])
async def conversations(
    controller: ConversationControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
) -> dict:
    return await controller.conversations(scope, page)


@router.post("/conversations", status_code=201, response_model=ConversationResponse)
async def new_conversation(
    body: ConversationInput, controller: ConversationControllerDep, scope: CurrentScope
) -> dict:
    return await controller.new_conversation(body, scope)


@router.get(
    "/conversations/{conversation_id}", response_model=ConversationDetailResponse
)
async def conversation(
    conversation_id: UUID, controller: ConversationControllerDep, scope: CurrentScope
) -> dict:
    return await controller.conversation(conversation_id, scope)


@router.post(
    "/conversations/{conversation_id}/messages",
    status_code=202,
    response_model=TaskResponse,
)
async def send_message(
    conversation_id: UUID,
    body: MessageInput,
    controller: ConversationControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
) -> dict:
    return await controller.send_message(conversation_id, body, scope, idempotency_key)
