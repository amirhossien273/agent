from app.schemas.strategy_schema import StrategyInput
from app.services.content_strategy_service import generate_strategy
from app.tools.base import BaseTool

tool = BaseTool(
    "generate_content_strategy",
    "Plan new content from a completed SEO audit without modifying WordPress.",
    StrategyInput,
    generate_strategy,
    "local",
    "editor",
)
