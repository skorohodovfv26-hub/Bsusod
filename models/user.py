# models/user.py
"""Модель пользователя."""
from datetime import datetime
from sqlalchemy import BigInteger, Integer, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from db.base import Base


class User(Base):
    """Пользователь ВК."""
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    nickname: Mapped[str | None] = mapped_column(String(64), nullable=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    bot_role: Mapped[int | None] = mapped_column(Integer, nullable=True)
    balance_eur: Mapped[int] = mapped_column(BigInteger, default=1000)
    balance_usd: Mapped[int] = mapped_column(BigInteger, default=1000)
    last_bonus_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    last_active_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    vip_level: Mapped[int] = mapped_column(Integer, default=0)