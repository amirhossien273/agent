from app.exceptions.domain import AppError
from app.services.access import membership
from app.tools.base import ToolRegistry
from app.tools.context import ToolContext


class ToolExecutor:
    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    async def execute(
        self, name: str, context: ToolContext, arguments: dict, policy
    ) -> dict:
        tool = self.registry.get(name)
        policy.authorize(tool)
        if policy.needs_approval(context.task, tool):
            if context.task.approved_by is None:
                raise AppError(
                    409,
                    "approval_required",
                    "Current workspace policy requires approval.",
                )
            approver = await membership(
                context.db, context.task.approved_by, context.task.workspace_id
            )
            approver.require("manager")
        return await tool.execute(context, arguments)
