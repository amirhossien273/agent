from datetime import timedelta
from uuid import UUID, uuid4

from app.core.config import settings
from app.core.database import session_factory
from app.core.security import now
from app.entities import Task
from app.repositories.queue_repository import QueueRepository


def release(task: Task, state: str, error: str | None = None) -> None:
    task.state = state
    task.error = error
    task.lease_until = None
    task.lease_token = None
    task.worker_id = None


async def claim(worker_id: str) -> tuple[UUID, UUID] | None:
    async with session_factory()() as db, db.begin():
        repository = QueueRepository(db)
        await repository.lock_claims()
        current = now()
        for task in await repository.expired(current):
            step = await repository.first_step_in(task.id, ["calling"])
            if step:
                step.state = "manual_review"
                await repository.mark_running_executions(
                    [step.id],
                    "manual_review",
                    "Worker lease expired during the remote write.",
                )
                release(
                    task,
                    "failed",
                    "A WordPress write may have completed. Verify the remote state before resubmitting.",
                )
            else:
                await repository.expire_executions(task.id)
                if task.cancel_requested:
                    release(task, "cancelled")
                elif task.attempts >= task.max_attempts:
                    release(
                        task, "failed", "The task exceeded its worker attempt limit."
                    )
                else:
                    release(task, "retrying")
        task = await repository.next_available(current)
        if task is None:
            return None
        task.state = "running" if task.plan else "planning"
        task.attempts += 1
        task.lease_token = uuid4()
        task.lease_until = current + timedelta(seconds=settings().job_lease_seconds)
        task.worker_id = worker_id
        return task.id, task.lease_token


async def heartbeat(
    worker_id: str, task_id: UUID | None = None, lease: UUID | None = None
) -> None:
    async with session_factory()() as db, db.begin():
        repository = QueueRepository(db)
        current = now()
        await repository.pulse(worker_id, current)
        if task_id is not None:
            await repository.renew(
                task_id,
                lease,
                current + timedelta(seconds=settings().job_lease_seconds),
            )
