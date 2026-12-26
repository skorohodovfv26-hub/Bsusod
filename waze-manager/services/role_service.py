"""Сервис управления ролями чата и справочником ролей."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.chat_member import ChatMember
from models.role import Role
from models.user import User

MAX_OWNERS_PER_CHAT = 10
OWNER_PRIORITY = 100


async def get_user_priority(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> int:
    """Итоговый приоритет пользователя в чате (chat_members -> users -> 0)."""
    stmt = select(ChatMember.priority).where(
        ChatMember.peer_id == peer_id,
        ChatMember.user_id == user_id,
    )
    result = await session.execute(stmt)
    member_priority = result.scalar_one_or_none()
    if member_priority is not None:
        return member_priority

    stmt = select(User.priority).where(User.user_id == user_id)
    result = await session.execute(stmt)
    user_priority = result.scalar_one_or_none()
    return user_priority if user_priority is not None else 0


async def set_user_priority(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
    priority: int,
) -> None:
    """Установить приоритет пользователя в чате."""
    stmt = select(ChatMember).where(
        ChatMember.peer_id == peer_id,
        ChatMember.user_id == user_id,
    )
    result = await session.execute(stmt)
    member = result.scalar_one_or_none()

    if member is None:
        member = ChatMember(peer_id=peer_id, user_id=user_id, priority=priority)
        session.add(member)
    else:
        member.priority = priority

    await session.flush()


async def reset_user_priority(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> None:
    """Сбросить приоритет в чате до users.priority."""
    stmt = delete(ChatMember).where(
        ChatMember.peer_id == peer_id,
        ChatMember.user_id == user_id,
    )
    await session.execute(stmt)
    await session.flush()


async def count_owners(session: AsyncSession, peer_id: int) -> int:
    """Количество владельцев (priority >= 100) в чате."""
    stmt = select(func.count()).select_from(ChatMember).where(
        ChatMember.peer_id == peer_id,
        ChatMember.priority >= OWNER_PRIORITY,
    )
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def is_last_owner(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
) -> bool:
    """Проверить, что пользователь - последний владелец чата."""
    priority = await get_user_priority(session, peer_id, user_id)
    if priority < OWNER_PRIORITY:
        return False
    owners = await count_owners(session, peer_id)
    return owners <= 1


async def list_members_by_min_priority(
    session: AsyncSession,
    peer_id: int,
    min_priority: int,
) -> Sequence[ChatMember]:
    """Участники чата с приоритетом >= min_priority."""
    stmt = (
        select(ChatMember)
        .where(
            ChatMember.peer_id == peer_id,
            ChatMember.priority >= min_priority,
        )
        .order_by(ChatMember.priority.desc())
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def get_role_by_priority(session: AsyncSession, priority: int) -> Role | None:
    """Роль из справочника по приоритету."""
    stmt = select(Role).where(Role.priority == priority)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_roles(session: AsyncSession) -> Sequence[Role]:
    """Все роли из справочника по убыванию приоритета."""
    stmt = select(Role).order_by(Role.priority.desc())
    result = await session.execute(stmt)
    return result.scalars().all()


async def create_role(
    session: AsyncSession,
    priority: int,
    name: str,
    prefix: str | None = None,
) -> Role:
    """Создать роль в справочнике."""
    if await get_role_by_priority(session, priority) is not None:
        raise ValueError(f"Роль с приоритетом {priority} уже существует")
    role = Role(priority=priority, name=name, prefix=prefix)
    session.add(role)
    await session.flush()
    return role


async def delete_role(session: AsyncSession, priority: int) -> bool:
    """Удалить роль из справочника по приоритету."""
    role = await get_role_by_priority(session, priority)
    if role is None:
        return False
    await session.delete(role)
    await session.flush()
    return True