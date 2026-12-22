from uuid import UUID

from app.schemas.responses import ResponseSchema, ResponseTimestamp
from app.schemas.task_schema import TaskSummaryResponse


class OverviewResponse(ResponseSchema):
    counts: dict[str, int]
    task_states: dict[str, int]
    recent_tasks: list[TaskSummaryResponse]


class UsageResponse(ResponseSchema):
    model: str
    requests: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float | None
    priced_requests: int
    average_duration_ms: float


class ActivityResponse(ResponseSchema):
    id: UUID
    event: str
    detail: dict
    user_id: UUID | None
    created_at: ResponseTimestamp
