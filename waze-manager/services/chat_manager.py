"""Сервис управления чатами: регистрация, настройки, участники."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.chat import Chat
from models.chat_member import ChatMember
from models.message import Message


async def get_chat(session: AsyncSession, peer_id: int) -> Chat | None:
    """Чат по peer_id."""
    stmt = select(Chat).where(Chat.peer_id == peer_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_or_create_chat(
    session: AsyncSession,
    peer_id: int,
    group_id: int,
    title: str | None = None,
) -> Chat:
    """Вернуть чат, создав при отсутствии."""
    chat = await get_chat(session, peer_id)
    if chat is None:
        chat = Chat(
            peer_id=peer_id,
            group_id=group_id,
            is_active=True,
            title=title,
        )
        session.add(chat)
        await session.flush()
    elif title is not None and chat.title != title:
        chat.title = title
        await session.flush()
    return chat


async def activate_chat(session: AsyncSession, peer_id: int) -> None:
    """Активировать бота в чате (команда start)."""
    chat = await get_chat(session, peer_id)
    if chat is None:
        chat = Chat(peer_id=peer_id, group_id=0, is_active=True)
        session.add(chat)
    else:
        chat.is_active = True
    await session.flush()


async def deactivate_chat(session: AsyncSession, peer_id: int) -> None:
    """Деактивировать чат."""
    chat = await get_chat(session, peer_id)
    if chat is not None:
        chat.is_active = False
        await session.flush()


async def list_active_chats(session: AsyncSession) -> Sequence[Chat]:
    """Все активные чаты."""
    stmt = select(Chat).where(Chat.is_active.is_(True))
    result = await session.execute(stmt)
    return result.scalars().all()


async def set_welcome(
    session: AsyncSession,
    peer_id: int,
    text: str | None,
) -> None:
    """Установить/сбросить приветствие чата."""
    chat = await get_chat(session, peer_id)
    if chat is None:
        chat = Chat(peer_id=peer_id, group_id=0, is_active=True)
        session.add(chat)
    chat.welcome_text = text
    await session.flush()


async def set_rules(
    session: AsyncSession,
    peer_id: int,
    text: str | None,
) -> None:
    """Установить/сбросить правила чата."""
    chat = await get_chat(session, peer_id)
    if chat is None:
        chat = Chat(peer_id=peer_id, group_id=0, is_active=True)
        session.add(chat)
    chat.rules_text = text
    await session.flush()


async def set_prefix(
    session: AsyncSession,
    peer_id: int,
    prefix: str | None,
) -> None:
    """Установить/сбросить префикс команд в чате."""
    if prefix is not None and len(prefix) > 4:
        raise ValueError("Префикс не длиннее 4 символов")
    chat = await get_chat(session, peer_id)
    if chat is None:
        chat = Chat(peer_id=peer_id, group_id=0, is_active=True)
        session.add(chat)
    chat.prefix = prefix
    await session.flush()


async def toggle_silence(session: AsyncSession, peer_id: int) -> bool:
    """Переключить режим тишины. Возвращает новое состояние."""
    chat = await get_chat(session, peer_id)
    if chat is None:
        chat = Chat(peer_id=peer_id, group_id=0, is_active=True,
                    silence_mode=True)
        session.add(chat)
        await session.flush()
        return True
    chat.silence_mode = not chat.silence_mode
    await session.flush()
    return chat.silence_mode


async def set_title(
    session: AsyncSession,
    peer_id: int,
    title: str | None,
) -> None:
    """Сохранить название чата."""
    chat = await get_chat(session, peer_id)
    if chat is None:
        chat = Chat(peer_id=peer_id, group_id=0, is_active=True)
        session.add(chat)
    chat.title = title
    await session.flush()


# ---------- Участники ----------


async def upsert_member(
    session: AsyncSession,
    peer_id: int,
    user_id: int,
    priority: int = 0,
    invited_by: int | None = None,
) -> None:
    """Добавить/обновить участника чата."""
    stmt = select(ChatMember).where(
        ChatMember.peer_id == peer_id,
        ChatMember.user_id == user_id,
    )
    result = await session.execute(stmt)
    member = result.scalar_one_or_none()
    if member is None:
        session.add(ChatMember(
            peer_id=peer_id,
            user_id=user_id,
            priority=priority,
            joined_at=datetime.now(timezone.utc),
            invited_by=invited_by,
        ))
    await session.flush()


async def count_members(session: AsyncSession, peer_id: int) -> int:
    """Количество участников чата в БД."""
    stmt = select(func.count()).select_from(ChatMember).where(
        ChatMember.peer_id == peer_id
    )
    result = await session.execute(stmt)
    return int(result.scalar_one())


async def list_members(
    session: AsyncSession,
    peer_id: int,
) -> Sequence[ChatMember]:
    """Все участники чата."""
    stmt = select(ChatMember).where(ChatMember.peer_id == peer_id)
    result = await session.execute(stmt)
    return result.scalars().all()


# ---------- Сообщения ----------


async def save_message(
    session: AsyncSession,
    peer_id: int,
    from_id: int,
    text: str,
    attachments: dict | None,
    vk_message_id: int | None,
) -> Message:
    """Сохранить сообщение в историю."""
    message = Message(
        peer_id=peer_id,
        from_id=from_id,
        text=text,
        attachments=attachments,
        vk_message_id=vk_message_id,
    )
    session.add(message)
    await session.flush()
    return message


async def clear_messages(
    session: AsyncSession,
    peer_id: int,
    count: int,
) -> int:
    """Удалить последние count сообщений чата из БД.

    Возвращает количество удалённых.
    """
    if count <= 0:
        return 0
    stmt = (
        select(Message.id)
        .where(Message.peer_id == peer_id)
        .order_by(Message.id.desc())
        .limit(count)
    )
    result = await session.execute(stmt)
    ids = [row[0] for row in result.all()]
    if not ids:
        return 0

    await session.execute(delete(Message).where(Message.id.in_(ids)))
    await session.flush()
    return len(ids)