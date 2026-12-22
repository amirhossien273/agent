from fastapi import APIRouter

from app.dependencies.controllers import UserControllerDep
from app.dependencies.request import CurrentUser
from app.schemas.user_schema import ProfileResponse

router = APIRouter()


@router.get("/auth/me", response_model=ProfileResponse)
async def me(controller: UserControllerDep, user: CurrentUser) -> dict:
    return await controller.me(user)
