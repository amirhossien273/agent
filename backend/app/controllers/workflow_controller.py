class WorkflowController:
    def __init__(self, service):
        self.service = service

    async def create(self, scope, website_id, body, key):
        return await self.service.create(scope, website_id, body, key)

    async def list(self, scope, website_id, page, limit):
        return await self.service.list(scope, website_id, page, limit)

    async def patch(self, scope, workflow_id, body):
        return await self.service.set_active(
            scope, workflow_id, body.active, body.approval_policy
        )

    async def history(self, scope, workflow_id, page, limit):
        return await self.service.history(scope, workflow_id, page, limit)

    async def approve(self, scope, workflow_id, run_id, body):
        return await self.service.approve(scope, workflow_id, run_id, body.item_ids)
