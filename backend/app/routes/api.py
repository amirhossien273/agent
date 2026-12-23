from fastapi import APIRouter

from app.routes.v1 import (
    agents,
    ai_models,
    auth,
    configuration,
    contents,
    conversations,
    growth,
    media,
    reports,
    strategies,
    tasks,
    users,
    websites,
    workflows,
    workspaces,
)

router = APIRouter(prefix="/api/v1")

for module in (
    auth,
    users,
    workflows,
    workspaces,
    websites,
    agents,
    ai_models,
    conversations,
    configuration,
    reports,
    strategies,
    tasks,
    contents,
    growth,
    media,
):
    router.include_router(module.router)
