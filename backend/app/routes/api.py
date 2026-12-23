from fastapi import APIRouter

from app.routes.v1 import (
    agents,
    ai_models,
    auth,
    configuration,
    contents,
    conversations,
    media,
    reports,
    strategies,
    tasks,
    users,
    websites,
    workspaces,
)

router = APIRouter(prefix="/api/v1")

for module in (
    auth,
    users,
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
    media,
):
    router.include_router(module.router)
