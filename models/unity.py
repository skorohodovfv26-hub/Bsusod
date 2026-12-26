# models/unity.py
"""Модели объединений чатов."""
from datetime import datetime
from sqlalchemy import BigInteger, Integer, String, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base


class Unity(Base):
    """Объединение чатов."""
    __tablename__ = "unities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True)
    owner_id: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class UnityChat(Base):
    """Связь объединения и чата."""
    __tablename__ = "unity_chats"

    unity_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unities.id"), primary_key=True
    )
    peer_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)


class UnityMember(Base):
    """Участник объединения с приоритетом."""
    __tablename__ = "unity_members"

    unity_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("unities.id"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)