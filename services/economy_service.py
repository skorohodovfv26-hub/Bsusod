"""Сервис экономики: балансы, бонус, переводы, обмен, топ."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.setting import Setting
from models.user import User

EXCHANGE_RATE_KEY = "exchange_rate"
DEFAULT_EXCHANGE_RATE = 1.1
BONUS_EUR = 500
BONUS_USD = 500
BONUS_COOLDOWN = timedelta(hours=24)
TOP_LIMIT = 15


async def get_exchange_rate(session: AsyncSession) -> float:
    """Вернуть курс 1 EUR -> USD из settings, либо дефолт."""
    stmt = select(Setting).where(Setting.key == EXCHANGE_RATE_KEY)
    result = await session.execute(stmt)
    setting = result.scalar_one_or_none()
    if setting is None:
        return DEFAULT_EXCHANGE_RATE
    try:
        return float(setting.value)
    except ValueError:
        return DEFAULT_EXCHANGE_RATE


async def set_exchange_rate(session: AsyncSession, rate: float) -> None:
    """Установить курс 1 EUR -> USD."""
    if rate <= 0:
        raise ValueError("Курс должен быть положительным")

    stmt = select(Setting).where(Setting.key == EXCHANGE_RATE_KEY)
    result = await session.execute(stmt)
    setting = result.scalar_one_or_none()

    if setting is None:
        setting = Setting(key=EXCHANGE_RATE_KEY, value=str(rate))
        session.add(setting)
    else:
        setting.value = str(rate)

    await session.flush()


async def get_user(session: AsyncSession, user_id: int) -> User | None:
    """Вернуть пользователя по ID."""
    stmt = select(User).where(User.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def claim_bonus(session: AsyncSession, user_id: int) -> bool:
    """Выдать ежедневный бонус.

    True - выдан, False - кулдаун или пользователя нет.
    """
    user = await get_user(session, user_id)
    if user is None:
        return False

    now = datetime.now(timezone.utc)
    if user.last_bonus_at is not None:
        if now - user.last_bonus_at < BONUS_COOLDOWN:
            return False

    user.balance_eur += BONUS_EUR
    user.balance_usd += BONUS_USD
    user.last_bonus_at = now
    await session.flush()
    return True


async def transfer(
    session: AsyncSession,
    from_id: int,
    to_id: int,
    amount: int,
    currency: str,
) -> bool:
    """Перевод средств. True при успехе."""
    if amount <= 0 or from_id == to_id:
        return False

    currency = currency.lower()
    if currency not in ("eur", "usd"):
        return False

    sender = await get_user(session, from_id)
    receiver = await get_user(session, to_id)
    if sender is None or receiver is None:
        return False

    attr = "balance_eur" if currency == "eur" else "balance_usd"
    if getattr(sender, attr) < amount:
        return False

    setattr(sender, attr, getattr(sender, attr) - amount)
    setattr(receiver, attr, getattr(receiver, attr) + amount)
    await session.flush()
    return True


async def exchange(
    session: AsyncSession,
    user_id: int,
    amount: int,
    from_currency: str,
    to_currency: str,
) -> float | None:
    """Обмен валюты. Возвращает полученную сумму или None."""
    if amount <= 0:
        return None

    from_currency = from_currency.lower()
    to_currency = to_currency.lower()
    if {from_currency, to_currency} != {"eur", "usd"}:
        return None

    user = await get_user(session, user_id)
    if user is None:
        return None

    rate = await get_exchange_rate(session)

    if from_currency == "eur":
        if user.balance_eur < amount:
            return None
        received = amount * rate
        user.balance_eur -= amount
        user.balance_usd += int(received)
    else:
        if user.balance_usd < amount:
            return None
        received = amount / rate
        user.balance_usd -= amount
        user.balance_eur += int(received)

    await session.flush()
    return received


async def get_top(
    session: AsyncSession,
    limit: int = TOP_LIMIT,
) -> Sequence[tuple[User, float]]:
    """Топ по суммарному балансу в EUR, по убыванию."""
    rate = await get_exchange_rate(session)

    stmt = select(User)
    result = await session.execute(stmt)
    users = result.scalars().all()

    scored = [(u, u.balance_eur + u.balance_usd / rate) for u in users]
    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:limit]