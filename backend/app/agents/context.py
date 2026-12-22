from app.entities import Agent, Task, Website
from app.repositories.conversation_repository import ConversationRepository
from app.services.website_service import brand_for


class ContextBuilder:
    async def build(self, db, task: Task, site: Website, agent: Agent | None) -> dict:
        profile = await brand_for(db, site)
        history = []
        if task.conversation_id:
            rows = await ConversationRepository(db).messages(
                task.conversation_id, limit=12, before=task.created_at
            )
            history = [
                {"role": row.role, "text": row.body[:4000]}
                for row in reversed(list(rows))
            ]
        return {
            "site": {
                "name": site.name,
                "language": site.language,
                "type": site.website_type,
                "capabilities": site.capabilities,
            },
            "brand": profile.values if profile else {},
            "history": history,
            "agent_instructions": agent.instructions if agent else "",
            "instruction": task.payload["instruction"],
            "parameters": task.payload["parameters"],
        }
