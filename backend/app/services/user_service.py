from app.core.security import read_token
from app.entities import User
from app.exceptions.domain import AppError
from app.repositories.user_repository import UserRepository


class UserService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    async def authenticate(self, token: str) -> User:
        user_id, version = read_token(token)
        user = await self.repository.get_by_id(user_id)
        if user is None or user.token_version != version:
            raise AppError(401, "invalid_token", "Sign in to continue.")
        return user

    async def me(self, user: User) -> dict:
        return {
            "id": user.id,
            "email": user.email,
            "name": user.name,
            "workspaces": await self.repository.workspaces(user.id),
        }
