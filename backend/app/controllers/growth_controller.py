class GrowthController:
    def __init__(self, service):
        self.service = service

    async def connection(self, scope, website_id):
        return await self.service.connection(scope, website_id)

    async def configure(self, scope, website_id, body):
        return await self.service.configure(scope, website_id, body)

    async def disconnect(self, scope, website_id):
        return await self.service.disconnect(scope, website_id)

    async def start(self, scope, website_id, body, key):
        return await self.service.start(scope, website_id, body, key)

    async def history(self, scope, website_id, page, limit):
        return await self.service.history(scope, website_id, page, limit)


    async def upload(self, scope, website_id, source, start, end, current, previous):
        return await self.service.upload(scope, website_id, source, start, end, current, previous)

    async def latest_import(self, scope, website_id):
        return await self.service.latest_import(scope, website_id)
