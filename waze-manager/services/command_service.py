"""Сервис команд: справочник команд и автоответов."""

from __future__ import annotations

from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.auto_reply import AutoReply
from models.command import Command


async def get_command_by_name(
    session: AsyncSession,
    name: str,
) -> Command | None:
    """Найти команду по имени (без учёта регистра)."""
    stmt = select(Command).where(func.lower(Command.name) == name.lower())
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_command_by_alias(
    session: AsyncSession,
    alias: str,
) -> Command | None:
    """Найти команду по имени или алиасу."""
    cmd = await get_command_by_name(session, alias)
    if cmd is not None:
        return cmd

    stmt = select(Command).where(Command.enabled.is_(True))
    result = await session.execute(stmt)
    alias_lower = alias.lower()
    for command in result.scalars().all():
        aliases = command.aliases or []
        if any(a.lower() == alias_lower for a in aliases):
            return command
    return None


async def list_commands(
    session: AsyncSession,
    only_enabled: bool = True,
) -> Sequence[Command]:
    """Список команд."""
    stmt = select(Command).order_by(
        Command.priority_required.desc(), Command.name
    )
    if only_enabled:
        stmt = stmt.where(Command.enabled.is_(True))
    result = await session.execute(stmt)
    return result.scalars().all()


async def list_commands_by_priority(
    session: AsyncSession,
    min_priority: int,
) -> Sequence[Command]:
    """Команды с priority_required >= min_priority."""
    stmt = (
        select(Command)
        .where(
            Command.enabled.is_(True),
            Command.priority_required >= min_priority,
        )
        .order_by(Command.priority_required.desc(), Command.name)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def create_command(
    session: AsyncSession,
    name: str,
    aliases: list[str] | None = None,
    description: str | None = None,
    response_template: str | None = None,
    priority_required: int = 0,
    is_custom: bool = False,
) -> Command:
    """Создать команду."""
    if await get_command_by_name(session, name) is not None:
        raise ValueError(f"Команда '{name}' уже существует")

    command = Command(
        name=name,
        aliases=aliases or [],
        description=description,
        response_template=response_template,
        priority_required=priority_required,
        enabled=True,
        is_custom=is_custom,
    )
    session.add(command)
    await session.flush()
    return command


async def update_command_priority(
    session: AsyncSession,
    name: str,
    priority: int,
) -> bool:
    """Изменить требуемый приоритет команды."""
    command = await get_command_by_name(session, name)
    if command is None:
        return False
    command.priority_required = priority
    await session.flush()
    return True


async def set_command_enabled(
    session: AsyncSession,
    name: str,
    enabled: bool,
) -> bool:
    """Включить/выключить команду."""
    command = await get_command_by_name(session, name)
    if command is None:
        return False
    command.enabled = enabled
    await session.flush()
    return True


async def list_auto_replies(
    session: AsyncSession,
    only_enabled: bool = True,
) -> Sequence[AutoReply]:
    """Список автоответов."""
    stmt = select(AutoReply).order_by(AutoReply.id)
    if only_enabled:
        stmt = stmt.where(AutoReply.enabled.is_(True))
    result = await session.execute(stmt)
    return result.scalars().all()


async def find_auto_reply(
    session: AsyncSession,
    text: str,
) -> AutoReply | None:
    """Найти автоответ по вхождению ключевого слова."""
    stmt = select(AutoReply).where(AutoReply.enabled.is_(True))
    result = await session.execute(stmt)
    text_lower = text.lower()
    for reply in result.scalars().all():
        if reply.keyword.lower() in text_lower:
            return reply
    return None


async def create_auto_reply(
    session: AsyncSession,
    keyword: str,
    response_template: str,
) -> AutoReply:
    """Создать автоответ."""
    reply = AutoReply(
        keyword=keyword,
        response_template=response_template,
        enabled=True,
    )
    session.add(reply)
    await session.flush()
    return reply