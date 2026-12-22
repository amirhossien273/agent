from fastapi import APIRouter, Request, Response

from app.dependencies.controllers import AuthControllerDep
from app.dependencies.request import CurrentUser, RefreshCookie
from app.schemas.auth_schema import ChangePassword, Login, Registration, SessionResponse

router = APIRouter()


@router.post("/auth/register", status_code=201, response_model=SessionResponse)
async def register(
    body: Registration,
    controller: AuthControllerDep,
    request: Request,
    response: Response,
) -> dict:
    return await controller.register(body, request, response)


@router.post("/auth/login", response_model=SessionResponse)
async def login(
    body: Login, controller: AuthControllerDep, request: Request, response: Response
) -> dict:
    return await controller.login(body, request, response)


@router.post("/auth/refresh", response_model=SessionResponse)
async def refresh(
    controller: AuthControllerDep,
    request: Request,
    response: Response,
    secret: RefreshCookie = None,
) -> dict:
    return await controller.refresh(request, response, secret)


@router.post("/auth/logout", status_code=204)
async def logout(
    controller: AuthControllerDep, request: Request, secret: RefreshCookie = None
) -> Response:
    return await controller.logout(request, secret)


@router.post("/auth/change-password", status_code=204)
async def password(
    body: ChangePassword, controller: AuthControllerDep, user: CurrentUser
) -> Response:
    return await controller.password(body, user)
