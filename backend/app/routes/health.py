from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.dependencies.controllers import ReportControllerDep

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@router.get("/ready")
async def ready(controller: ReportControllerDep) -> JSONResponse:
    return await controller.readiness()
