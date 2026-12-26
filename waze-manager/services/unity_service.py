"""Сервис объединений: CRUD, чаты, участники, лимиты по VIP."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.unity import Unity, UnityChat, UnityMember
from models.user import User

# Лимиты объединений по VIP-уровню владельца.
UNITY_LIMITS = {
    0: 3,
    1: 5,
    2: 7,
    3: 10,
    4: 15,
    5: 30,
    6: 50,
    7: 75,
    8: 90,
    9: 95,
    10: 100,
}


def get_unity_limit(vip_level: int) -> int:
    """Лимит объединений для VIP-уровня."""
    if vip_level in UNITY_LIMITS:
        return UNITY_LIMITS[vip_level]
    if vip_level > 10:
        return UNITY_LIMITS[10]
    return UNITY_LIMITS[0]


async def get_user_vip_level(session: AsyncSession, user_id: int) -> int:
    """VIP-уровень пользователя (0, если не найден)."""
    stmt = select(User.vip_level).where(User.user_id == user_id)
    result = await session.execute(stmt)
    level = result.scalar_one_or_none()
    return level if level is not None else 0


async def count_owned_unities(session: AsyncSession, owner_id: int) -> int:
    """Сколько объединений принадлежит пользователю."""
    stmt = select(func.count()).select_from(Unity).where(
        Unity.owner_id == owner_id
    )
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def get_unity_by_name(session: AsyncSession, name: str) -> Unity | None:
    """Найти объединение по названию (без учёта регистра)."""
    stmt = select(Unity).where(func.lower(Unity.name) == name.lower())
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_unity_by_id(session: AsyncSession, unity_id: int) -> Unity | None:
    """Найти объединение по ID."""
    stmt = select(Unity).where(Unity.id == unity_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_unities(session: AsyncSession) -> Sequence[Unity]:
    """Все объединения по названию."""
    stmt = select(Unity).order_by(Unity.name)
    result = await session.execute(stmt)
    return result.scalars().all()


async def list_owned_unities(
    session: AsyncSession,
    owner_id: int,
) -> Sequence[Unity]:
    """Объединения пользователя (владелец)."""
    stmt = select(Unity).where(Unity.owner_id == owner_id).order_by(Unity.name)
    result = await session.execute(stmt)
    return result.scalars().all()


async def create_unity(
    session: AsyncSession,
    name: str,
    owner_id: int,
) -> tuple[bool, str]:
    """Создать объединение с проверкой лимита по VIP."""
    if await get_unity_by_name(session, name) is not None:
        return False, "объединение с таким названием уже есть"

    vip = await get_user_vip_level(session, owner_id)
    limit = get_unity_limit(vip)
    owned = await count_owned_unities(session, owner_id)
    if owned >= limit:
        return False, f"достигнут лимит объединений ({limit}) для VIP {vip}"

    unity = Unity(
        name=name,
        owner_id=owner_id,
        created_at=datetime.now(timezone.utc),
    )
    session.add(unity)
    await session.flush()
    return True, "объединение создано"


async def delete_unity(
    session: AsyncSession,
    name: str,
    owner_id: int,
) -> tuple[bool, str]:
    """Удалить объединение (только владелец)."""
    unity = await get_unity_by_name(session, name)
    if unity is None:
        return False, "объединение не найдено"
    if unity.owner_id != owner_id:
        return False, "вы не владелец объединения"

    await session.delete(unity)
    await session.flush()
    return True, "объединение удалено"


async def add_chat(
    session: AsyncSession,
    unity_name: str,
    peer_id: int,
    owner_id: int,
) -> tuple[bool, str]:
    """Добавить чат в объединение (только владелец)."""
    unity = await get_unity_by_name(session, unity_name)
    if unity is None:
        return False, "объединение не найдено"
    if unity.owner_id != owner_id:
        return False, "вы не владелец объединения"

    existing = await session.execute(
        select(UnityChat).where(
            UnityChat.unity_id == unity.id,
            UnityChat.peer_id == peer_id,
        )
    )
    if existing.scalar_one_or_none() is not None:
        return False, "чат уже в объединении"

    session.add(UnityChat(unity_id=unity.id, peer_id=peer_id))
    await session.flush()
    return True, "чат добавлен в объединение"


async def remove_chat(
    session: AsyncSession,
    unity_name: str,
    peer_id: int,
    owner_id: int,
) -> tuple[bool, str]:
    """Убрать чат из объединения (только владелец)."""
    unity = await get_unity_by_name(session, unity_name)
    if unity is None:
        return False, "объединение не найдено"
    if unity.owner_id != owner_id:
        return False, "вы не владелец объединения"

    stmt = delete(UnityChat).where(
        UnityChat.unity_id == unity.id,
        UnityChat.peer_id == peer_id,
    )
    result = await session.execute(stmt)
    await session.flush()
    if result.rowcount == 0:
        return False, "чат не в объединении"
    return True, "чат убран из объединения"


async def list_unity_chats(
    session: AsyncSession,
    unity_id: int,
) -> Sequence[UnityChat]:
    """Чаты объединения."""
    stmt = select(UnityChat).where(UnityChat.unity_id == unity_id)
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_unity_for_chat(
    session: AsyncSession,
    peer_id: int,
) -> Unity | None:
    """Объединение, в которое входит чат (если есть)."""
    stmt = select(Unity).join(
        UnityChat, UnityChat.unity_id == Unity.id
    ).where(UnityChat.peer_id == peer_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def add_member(
    session: AsyncSession,
    unity_id: int,
    user_id: int,
    priority: int = 0,
) -> None:
    """Добавить участника в объединение (upsert по priority)."""
    existing = await session.execute(
        select(UnityMember).where(
            UnityMember.unity_id == unity_id,
            UnityMember.user_id == user_id,
        )
    )
    member = existing.scalar_one_or_none()
    if member is None:
        session.add(UnityMember(
            unity_id=unity_id,
            user_id=user_id,
            priority=priority,
        ))
    else:
        member.priority = priority
    await session.flush()


async def get_member_priority(
    session: AsyncSession,
    unity_id: int,
    user_id: int,
) -> int | None:
    """Приоритет участника в объединении (None, если не состоит)."""
    stmt = select(UnityMember.priority).where(
        UnityMember.unity_id == unity_id,
        UnityMember.user_id == user_id,
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_members(
    session: AsyncSession,
    unity_id: int,
    min_priority: int = 0,
) -> Sequence[UnityMember]:
    """Участники объединения с приоритетом >= min_priority."""
    stmt = (
        select(UnityMember)
        .where(
            UnityMember.unity_id == unity_id,
            UnityMember.priority >= min_priority,
        )
        .order_by(UnityMember.priority.desc())
    )
    result = await session.execute(stmt)
    return result.scalars().all()