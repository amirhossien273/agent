from app.schemas.growth_schema import GrowthInput
from app.services.growth_service import collect_growth
from app.tools.base import BaseTool

tool = BaseTool("collect_growth_report", "Read Google performance data and persist a comparison report.", GrowthInput, collect_growth, "local", "editor")
