"""Сервис модерации: муты, баны, предупреждения, иммунитет."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.moderation import Ban, Immunity, Mute, Warn

WARN_LIMIT = 3
AUTO_BAN_DURATION = timedelta(days=1)


async def get_active_mute(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> Mute | None:
    """Активный мут пользователя в чате."""
    now = datetime.now(timezone.utc)
    stmt = select(Mute).where(
        Mute.peer_id == peer_id,
        Mute.user_id == user_id,
        Mute.until > now,
    )
    result = await session.execute(stmt)
    return result.scalars().first()


async def mute_user(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
    duration: timedelta,
    reason: str | None = None,
) -> Mute:
    """Выдать мут."""
    await session.execute(
        delete(Mute).where(
            Mute.peer_id == peer_id,
            Mute.user_id == user_id,
        )
    )
    mute = Mute(
        peer_id=peer_id,
        user_id=user_id,
        until=datetime.now(timezone.utc) + duration,
        reason=reason,
    )
    session.add(mute)
    await session.flush()
    return mute


async def unmute_user(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> bool:
    """Снять мут."""
    stmt = delete(Mute).where(
        Mute.peer_id == peer_id,
        Mute.user_id == user_id,
    )
    result = await session.execute(stmt)
    await session.flush()
    return result.rowcount > 0


async def list_active_mutes(
    session: AsyncSession,
    peer_id: int,
) -> Sequence[Mute]:
    """Активные муты чата."""
    now = datetime.now(timezone.utc)
    stmt = (
        select(Mute)
        .where(Mute.peer_id == peer_id, Mute.until > now)
        .order_by(Mute.until)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_active_ban(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> Ban | None:
    """Активный бан пользователя."""
    now = datetime.now(timezone.utc)
    stmt = select(Ban).where(
        Ban.peer_id == peer_id,
        Ban.user_id == user_id,
    )
    result = await session.execute(stmt)
    ban = result.scalars().first()
    if ban is None:
        return None
    if ban.until is not None and ban.until <= now:
        await session.delete(ban)
        await session.flush()
        return None
    return ban


async def ban_user(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
    duration: timedelta | None = None,
    reason: str | None = None,
) -> Ban:
    """Забанить пользователя."""
    await session.execute(
        delete(Ban).where(
            Ban.peer_id == peer_id,
            Ban.user_id == user_id,
        )
    )
    until = datetime.now(timezone.utc) + duration if duration else None
    ban = Ban(peer_id=peer_id, user_id=user_id, until=until, reason=reason)
    session.add(ban)
    await session.flush()
    return ban


async def unban_user(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> bool:
    """Разбанить пользователя."""
    stmt = delete(Ban).where(
        Ban.peer_id == peer_id,
        Ban.user_id == user_id,
    )
    result = await session.execute(stmt)
    await session.flush()
    return result.rowcount > 0


async def list_active_bans(
    session: AsyncSession,
    peer_id: int,
) -> Sequence[Ban]:
    """Активные баны чата."""
    now = datetime.now(timezone.utc)
    stmt = select(Ban).where(Ban.peer_id == peer_id)
    result = await session.execute(stmt)
    bans = result.scalars().all()
    return [b for b in bans if b.until is None or b.until > now]


async def add_warn(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
    reason: str | None = None,
) -> Warn:
    """Выдать предупреждение."""
    warn = Warn(peer_id=peer_id, user_id=user_id, reason=reason)
    session.add(warn)
    await session.flush()
    return warn


async def count_active_warns(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> int:
    """Количество активных предупреждений."""
    stmt = select(func.count()).select_from(Warn).where(
        Warn.peer_id == peer_id,
        Warn.user_id == user_id,
        Warn.removed_at.is_(None),
    )
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def get_active_warns(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> Sequence[Warn]:
    """Активные преды пользователя."""
    stmt = (
        select(Warn)
        .where(
            Warn.peer_id == peer_id,
            Warn.user_id == user_id,
            Warn.removed_at.is_(None),
        )
        .order_by(Warn.created_at)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_warn_history(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> Sequence[Warn]:
    """Вся история предупреждений."""
    stmt = (
        select(Warn)
        .where(
            Warn.peer_id == peer_id,
            Warn.user_id == user_id,
        )
        .order_by(Warn.created_at.desc())
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def remove_last_warn(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
    removed_by: int,
) -> bool:
    """Снять последний активный пред."""
    warns = await get_active_warns(session, peer_id, user_id)
    if not warns:
        return False
    last = warns[-1]
    last.removed_at = datetime.now(timezone.utc)
    last.removed_by = removed_by
    await session.flush()
    return True


async def list_users_with_warns(
    session: AsyncSession,
    peer_id: int,
) -> Sequence[tuple[int, int]]:
    """Список (user_id, количество активных предов)."""
    stmt = (
        select(Warn.user_id, func.count().label("cnt"))
        .where(
            Warn.peer_id == peer_id,
            Warn.removed_at.is_(None),
        )
        .group_by(Warn.user_id)
        .order_by(func.count().desc())
    )
    result = await session.execute(stmt)
    return [(int(row[0]), int(row[1])) for row in result.all()]


async def warn_and_maybe_ban(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
    reason: str | None = None,
) -> tuple[Warn, bool]:
    """Выдать пред и авто-бан при достижении лимита."""
    warn = await add_warn(session, peer_id, user_id, reason)
    count = await count_active_warns(session, peer_id, user_id)
    banned = False
    if count >= WARN_LIMIT:
        await ban_user(
            session,
            peer_id,
            user_id,
            duration=AUTO_BAN_DURATION,
            reason=f"Авто-бан за {count} предупреждений",
        )
        banned = True
    return warn, banned


async def has_immunity(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> bool:
    """Активен ли иммунитет."""
    now = datetime.now(timezone.utc)
    stmt = select(Immunity).where(
        Immunity.peer_id == peer_id,
        Immunity.user_id == user_id,
    )
    result = await session.execute(stmt)
    imm = result.scalar_one_or_none()
    if imm is None:
        return False
    if imm.until <= now:
        await session.delete(imm)
        await session.flush()
        return False
    return True


async def grant_immunity(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
    duration: timedelta | None = None,
) -> Immunity:
    """Выдать иммунитет (по умолчанию на 30 дней)."""
    if duration is None:
        duration = timedelta(days=30)
    await session.execute(
        delete(Immunity).where(
            Immunity.peer_id == peer_id,
            Immunity.user_id == user_id,
        )
    )
    imm = Immunity(
        peer_id=peer_id,
        user_id=user_id,
        until=datetime.now(timezone.utc) + duration,
    )
    session.add(imm)
    await session.flush()
    return imm


async def revoke_immunity(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> bool:
    """Снять иммунитет."""
    stmt = delete(Immunity).where(
        Immunity.peer_id == peer_id,
        Immunity.user_id == user_id,
    )
    result = await session.execute(stmt)
    await session.flush()
    return result.rowcount > 0


async def list_immunities(
    session: AsyncSession,
    peer_id: int,
) -> Sequence[Immunity]:
    """Активные иммунитеты чата."""
    now = datetime.now(timezone.utc)
    stmt = select(Immunity).where(
        Immunity.peer_id == peer_id,
        Immunity.until > now,
    )
    result = await session.execute(stmt)
    return result.scalars().all()