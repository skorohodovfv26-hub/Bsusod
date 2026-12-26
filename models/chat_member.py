# models/chat_member.py
"""Модель участника чата."""
from datetime import datetime
from sqlalchemy import BigInteger, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base


class ChatMember(Base):
    """Связь пользователя и чата."""
    __tablename__ = "chat_members"

    peer_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("chats.peer_id"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.user_id"), primary_key=True
    )
    priority: Mapped[int] = mapped_column(Integer, default=0)
    joined_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    invited_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True)