from fastapi import Request, Response

from app.core.config import settings
from app.dependencies.request import REFRESH_COOKIE
from app.entities import User
from app.exceptions.domain import AppError
from app.schemas.auth_schema import ChangePassword, Login, Registration
from app.services.auth_service import AuthService

COOKIE_PATH = "/api/v1/auth"


def check_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and origin not in settings().cors_origins:
        raise AppError(403, "untrusted_origin", "Request origin is not allowed.")


def session_response(response: Response, tokens: tuple[str, str]) -> dict:
    access, refresh = tokens
    response.set_cookie(
        REFRESH_COOKIE,
        refresh,
        httponly=True,
        samesite="strict",
        path=COOKIE_PATH,
        secure=settings().app_env == "production",
        max_age=settings().refresh_token_expire_days * 86400,
    )
    response.headers["Cache-Control"] = "no-store"
    return {"access_token": access, "token_type": "bearer"}


def clear_session() -> Response:
    response = Response(status_code=204)
    response.delete_cookie(REFRESH_COOKIE, path=COOKIE_PATH)
    return response


class AuthController:
    def __init__(self, service: AuthService):
        self.service = service

    async def register(
        self, body: Registration, request: Request, response: Response
    ) -> dict:
        check_origin(request)
        return session_response(response, await self.service.register(body))

    async def login(self, body: Login, request: Request, response: Response) -> dict:
        check_origin(request)
        return session_response(response, await self.service.login(body))

    async def refresh(
        self, request: Request, response: Response, secret: str | None
    ) -> dict:
        check_origin(request)
        return session_response(response, await self.service.refresh(secret))

    async def logout(self, request: Request, secret: str | None) -> Response:
        check_origin(request)
        await self.service.logout(secret)
        return clear_session()

    async def password(self, body: ChangePassword, user: User) -> Response:
        await self.service.password(body, user)
        return clear_session()
