import asyncio
import logging
import signal
import socket
from uuid import uuid4

from app.agents.engine import AgentEngine, LeaseLost, finish_failure
from app.core.config import settings
from app.services.workflow_service import tick_workflows
from app.workers.queue import claim, heartbeat

logger = logging.getLogger("wordpress_agent.worker")


async def renew(name, task_id, lease) -> None:
    while True:
        await heartbeat(name, task_id, lease)
        await asyncio.sleep(settings().job_lease_seconds / 3)


async def consume(name: str, stop: asyncio.Event) -> None:
    engine = AgentEngine()
    while not stop.is_set():
        try:
            await heartbeat(name)
            try:
                await tick_workflows()
            except Exception as error:  # noqa: BLE001 - unrelated queued tasks must continue
                logger.error("workflow_tick_failed error_type=%s", type(error).__name__)
            item = await claim(name)
            if item is None:
                try:
                    await asyncio.wait_for(stop.wait(), 1)
                except TimeoutError:
                    continue
                continue
            task_id, lease = item
            renewal = asyncio.create_task(renew(name, task_id, lease))
            try:
                async with asyncio.timeout(settings().job_timeout_seconds):
                    await engine.run(task_id, lease)
            except LeaseLost:
                logger.warning("task_lease_lost task=%s", task_id)
            except Exception as error:  # noqa: BLE001 - preserve queue recovery after unexpected failures
                try:
                    await finish_failure(task_id, lease, error)
                except LeaseLost:
                    logger.warning("task_failure_lease_lost task=%s", task_id)
            finally:
                renewal.cancel()
                await asyncio.gather(renewal, return_exceptions=True)
        except Exception as error:  # noqa: BLE001 - preserve queue recovery after unexpected failures
            logger.error("worker_loop_failure error_type=%s", type(error).__name__)
            await asyncio.sleep(3)


async def main() -> None:
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, lambda *_: loop.call_soon_threadsafe(stop.set))
    name = f"{socket.gethostname()}-{uuid4().hex[:10]}"
    await asyncio.gather(
        *(consume(name, stop) for _ in range(settings().worker_concurrency))
    )


if __name__ == "__main__":
    logging.basicConfig(
        level=settings().log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    for library in ("httpx", "httpcore", "openai", "sqlalchemy.engine"):
        logging.getLogger(library).setLevel(logging.WARNING)
    asyncio.run(main())
