"""Сервис администрирования бота: должности, баны, системные данные."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.chat import Chat
from models.message import Message
from models.moderation import Ban, Warn
from models.user import User

# Должности бота (10 уровней). 100 - владелец (OWNER_ID), в БД не хранится.
BOT_ROLE_LEVELS = {
    90: "Генеральный директор",
    80: "Заместитель директора",
    70: "Управляющий",
    60: "Системный администратор",
    50: "Старший модератор",
    40: "Модератор",
    30: "Младший модератор",
    20: "Помощник",
    10: "Стажёр",
}

# Минимальный уровень для доступа к системным командам.
MIN_STAFF_ROLE = 10


def get_bot_role_name(bot_role: int | None) -> str:
    """Название должности бота по уровню."""
    if bot_role is None:
        return "-"
    if bot_role >= 100:
        return "Владелец бота"
    return BOT_ROLE_LEVELS.get(bot_role, "-")


async def get_user(session: AsyncSession, user_id: int) -> User | None:
    """Пользователь по ID."""
    stmt = select(User).where(User.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_or_create_user(session: AsyncSession, user_id: int) -> User:
    """Вернуть пользователя, создав при отсутствии."""
    user = await get_user(session, user_id)
    if user is None:
        user = User(user_id=user_id)
        session.add(user)
        await session.flush()
    return user


async def get_bot_role(session: AsyncSession, user_id: int) -> int | None:
    """Должность бота (bot_role) пользователя."""
    stmt = select(User.bot_role).where(User.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def set_bot_role(
    session: AsyncSession,
    user_id: int,
    bot_role: int | None,
) -> None:
    """Установить должность бота. ValueError при неверном уровне."""
    if bot_role is not None and bot_role not in BOT_ROLE_LEVELS:
        if bot_role < 100:
            raise ValueError(f"Неизвестный уровень должности: {bot_role}")

    user = await get_or_create_user(session, user_id)
    user.bot_role = bot_role
    await session.flush()


async def list_staff(
    session: AsyncSession,
    min_level: int = MIN_STAFF_ROLE,
) -> Sequence[User]:
    """Список пользователей с должностью >= min_level."""
    stmt = (
        select(User)
        .where(User.bot_role.is_not(None), User.bot_role >= min_level)
        .order_by(User.bot_role.desc())
    )
    result = await session.execute(stmt)
    return result.scalars().all()


# ---------- Бан бота (игнорирование) ----------


async def bot_ban_user(
    session: AsyncSession,
    user_id: int,
) -> None:
    """Игнорировать пользователя ботом (bot_role = -1)."""
    user = await get_or_create_user(session, user_id)
    user.bot_role = -1
    await session.flush()


async def bot_ban_chat(
    session: AsyncSession,
    peer_id: int,
) -> None:
    """Игнорировать чат ботом (bot_banned = True)."""
    stmt = select(Chat).where(Chat.peer_id == peer_id)
    result = await session.execute(stmt)
    chat = result.scalar_one_or_none()
    if chat is None:
        chat = Chat(peer_id=peer_id, group_id=0, is_active=True, bot_banned=True)
        session.add(chat)
    else:
        chat.bot_banned = True
    await session.flush()


async def is_user_bot_banned(
    session: AsyncSession,
    user_id: int,
) -> bool:
    """Пользователь забанен ботом (bot_role == -1)."""
    role = await get_bot_role(session, user_id)
    return role == -1


async def is_chat_bot_banned(
    session: AsyncSession,
    peer_id: int,
) -> bool:
    """Чат забанен ботом."""
    stmt = select(Chat.bot_banned).where(Chat.peer_id == peer_id)
    result = await session.execute(stmt)
    return bool(result.scalar_one_or_none())


async def list_bot_bans(
    session: AsyncSession,
) -> tuple[Sequence[User], Sequence[Chat]]:
    """Списки: забаненные пользователи и забаненные чаты."""
    users_stmt = select(User).where(User.bot_role == -1)
    users_res = await session.execute(users_stmt)

    chats_stmt = select(Chat).where(Chat.bot_banned.is_(True))
    chats_res = await session.execute(chats_stmt)

    return users_res.scalars().all(), chats_res.scalars().all()


# ---------- Системная статистика ----------


async def count_chats(session: AsyncSession, only_active: bool = True) -> int:
    """Количество чатов (активных или всех)."""
    stmt = select(func.count()).select_from(Chat)
    if only_active:
        stmt = stmt.where(Chat.is_active.is_(True))
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def count_users(session: AsyncSession) -> int:
    """Количество пользователей в БД."""
    stmt = select(func.count()).select_from(User)
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def count_messages(session: AsyncSession) -> int:
    """Количество сохранённых сообщений."""
    stmt = select(func.count()).select_from(Message)
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def count_warns(session: AsyncSession) -> int:
    """Количество активных предупреждений."""
    stmt = select(func.count()).select_from(Warn).where(Warn.removed_at.is_(None))
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def count_bans(session: AsyncSession) -> int:
    """Количество активных банов."""
    stmt = select(func.count()).select_from(Ban)
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def list_recent_users(
    session: AsyncSession,
    limit: int = 20,
) -> Sequence[User]:
    """Последние активные пользователи."""
    stmt = (
        select(User)
        .order_by(User.last_active_at.desc().nullslast())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return result.scalars().all()