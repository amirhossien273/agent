from sqlalchemy.orm import Mapped, mapped_column

from app.entities.base import Base, Record


class User(Record, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(unique=True)
    name: Mapped[str]
    password_hash: Mapped[str]
    token_version: Mapped[int] = mapped_column(default=0)
