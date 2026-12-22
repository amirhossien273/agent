from uuid import UUID

from app.schemas.ai_model_schema import AIModelCreate, AIModelUpdate
from app.services.access import Scope
from app.services.ai_model_service import AIModelService


class AIModelController:
    def __init__(self, service: AIModelService):
        self.service = service

    async def list(self, scope: Scope) -> dict:
        return await self.service.list_models(scope)

    async def create(self, scope: Scope, body: AIModelCreate) -> dict:
        return await self.service.create_model(scope, body)

    async def update(self, scope: Scope, model_id: UUID, body: AIModelUpdate) -> dict:
        return await self.service.update_model(scope, model_id, body)

    async def test(self, scope: Scope, model_id: UUID) -> dict:
        return await self.service.test_model(scope, model_id)
