from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import lock_sqlite_writes
from app.entities import Record


class BaseRepository[T: Record]:
    def __init__(self, session: AsyncSession, entity: type[T]):
        self.session = session
        self.entity = entity

    def query(self) -> Select[tuple[T]]:
        return select(self.entity)

    async def get_by_id(self, identifier: UUID) -> T | None:
        return await self.session.get(self.entity, identifier)

    async def get_scoped(
        self, workspace_id: UUID, identifier: UUID, *, lock: bool = False
    ) -> T | None:
        query = self.query().where(
            self.entity.workspace_id == workspace_id, self.entity.id == identifier
        )
        if hasattr(self.entity, "deleted_at"):
            query = query.where(self.entity.deleted_at.is_(None))
        if lock:
            await lock_sqlite_writes(self.session)
            query = query.with_for_update()
        return await self.session.scalar(query)

    async def get_all(self, query: Select[tuple[T]] | None = None) -> Sequence[T]:
        return (
            await self.session.scalars(self.query() if query is None else query)
        ).all()

    async def create(self, **values: Any) -> T:
        entity = self.entity(**values)
        self.session.add(entity)
        await self.session.flush()
        return entity

    async def update(self, entity: T, **values: Any) -> T:
        for name, value in values.items():
            setattr(entity, name, value)
        await self.session.flush()
        return entity

    async def delete(self, entity: T) -> None:
        await self.session.delete(entity)

    async def exists(self, identifier: UUID) -> bool:
        return bool(
            await self.session.scalar(
                select(self.query().where(self.entity.id == identifier).exists())
            )
        )

    async def paginate(
        self, query: Select[tuple[T]], page: int, limit: int
    ) -> tuple[Sequence[T], int]:
        total = await self.session.scalar(
            select(func.count()).select_from(query.order_by(None).subquery())
        )
        return await self.get_all(
            query.offset((page - 1) * limit).limit(limit)
        ), total or 0

    async def flush(self) -> None:
        await self.session.flush()
