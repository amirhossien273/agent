from app.services.content_strategy_service import ContentStrategyService


class StrategyController:
    def __init__(self, service: ContentStrategyService):
        self.service = service

    async def create(self, scope, website_id, body, key):
        return await self.service.start(scope, website_id, body, key)

    async def list(self, scope, website_id, page, limit):
        return await self.service.list(scope, website_id, page, limit)

    async def detail(self, scope, strategy_id):
        return await self.service.detail(scope, strategy_id)

    async def approve(self, scope, strategy_id, body):
        return await self.service.approve(scope, strategy_id, body.item_ids)
