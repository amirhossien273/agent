from fastapi import APIRouter

from app.dependencies.controllers import WorkspaceControllerDep
from app.dependencies.request import CurrentScope, CurrentUser
from app.schemas.user_schema import (
    MemberInput,
    MemberResponse,
    MemberUpdateResponse,
    WorkspaceInput,
    WorkspaceResponse,
)

router = APIRouter()


@router.post("/workspaces", status_code=201, response_model=WorkspaceResponse)
async def create_workspace(
    body: WorkspaceInput, controller: WorkspaceControllerDep, user: CurrentUser
) -> dict:
    return await controller.create_workspace(body, user)


@router.get("/workspaces/members", response_model=list[MemberResponse])
async def members(controller: WorkspaceControllerDep, scope: CurrentScope) -> list:
    return await controller.members(scope)


@router.put("/workspaces/members", response_model=MemberUpdateResponse)
async def set_member(
    body: MemberInput, controller: WorkspaceControllerDep, scope: CurrentScope
) -> dict:
    return await controller.set_member(body, scope)
