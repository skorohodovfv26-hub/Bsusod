# models/command.py
"""Модель команды."""
from sqlalchemy import Integer, String, Text, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base


class Command(Base):
    """Команда чата."""
    __tablename__ = "commands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    aliases: Mapped[list] = mapped_column(JSON, default=list)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    priority_required: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)