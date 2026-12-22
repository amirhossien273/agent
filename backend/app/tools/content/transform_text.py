from app.tools.context import ToolContext
from app.tools.prompts import CONTENT_RULES
from app.tools.schemas import (
    TextInput,
)


async def transform(ctx: ToolContext, args: TextInput, directive: str) -> dict:
    provider = await ctx.ai()
    return {
        "text": (
            await provider.generate_text(
                CONTENT_RULES + " " + directive,
                {**args.model_dump(), "brand": await ctx.brand()},
            )
        )[:30000]
    }
