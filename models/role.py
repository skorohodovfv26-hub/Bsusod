# models/role.py
"""Модель роли чата."""
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base


class Role(Base):
    """Роль в чате (приоритет + название)."""
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    priority: Mapped[int] = mapped_column(Integer, unique=True)
    name: Mapped[str] = mapped_column(String(64))
    prefix: Mapped[str | None] = mapped_column(String(32), nullable=True)