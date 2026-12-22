from app.entities import User
from app.services.user_service import UserService


class UserController:
    def __init__(self, service: UserService):
        self.service = service

    async def me(self, user: User) -> dict:
        return await self.service.me(user)
