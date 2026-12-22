from app.schemas.workspace_schema import PolicyInput, PromptInput, ProviderInput
from app.services.access import Scope
from app.services.configuration_service import ConfigurationService


class ConfigurationController:
    def __init__(self, service: ConfigurationService):
        self.service = service

    async def templates(self, scope: Scope, page: int = 1) -> dict:
        return await self.service.templates(scope, page)

    async def create_template(self, body: PromptInput, scope: Scope) -> dict:
        return await self.service.create_template(body, scope)

    async def providers(self, scope: Scope) -> dict:
        return await self.service.providers(scope)

    async def create_provider(self, body: ProviderInput, scope: Scope) -> dict:
        return await self.service.create_provider(body, scope)

    async def policy(self, scope: Scope) -> dict:
        return await self.service.policy(scope)

    async def change_policy(self, body: PolicyInput, scope: Scope) -> dict:
        return await self.service.change_policy(body, scope)
