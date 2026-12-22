from datetime import datetime

from sqlalchemy.orm import Mapped, mapped_column

from app.entities.base import Base, Record


class WorkerHeartbeat(Record, Base):
    __tablename__ = "worker_heartbeats"

    name: Mapped[str] = mapped_column(unique=True)
    seen_at: Mapped[datetime]
