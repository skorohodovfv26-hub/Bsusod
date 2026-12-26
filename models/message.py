# models/message.py
"""Модель сообщения."""
from datetime import datetime
from sqlalchemy import BigInteger, Integer, Text, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base


class Message(Base):
    """История сообщений."""
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    peer_id: Mapped[int] = mapped_column(BigInteger, index=True)
    from_id: Mapped[int] = mapped_column(BigInteger, index=True)
    text: Mapped[str | None] = mapped_column(Text, nullable=True)
    attachments: Mapped[list | None] = mapped_column(JSON, nullable=True)
    vk_message_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())