# models/chat.py
"""Модель чата."""
from datetime import datetime
from sqlalchemy import BigInteger, Boolean, Integer, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base


class Chat(Base):
    """Беседа ВК."""
    __tablename__ = "chats"

    peer_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    group_id: Mapped[int] = mapped_column(BigInteger, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    bot_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    title: Mapped[str | None] = mapped_column(String(256), nullable=True)
    welcome_text: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    rules_text: Mapped[str | None] = mapped_column(String(4096), nullable=True)
    prefix: Mapped[str | None] = mapped_column(String(4), nullable=True)
    silence_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())