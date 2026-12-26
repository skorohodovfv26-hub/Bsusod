"""Реестр команд и диспетчер: парсинг, проверка прав, вызов."""

from __future__ import annotations

from typing import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from services import command_service, role_service

CommandHandler = Callable[[AsyncSession, Message, list[str]], Awaitable[None]]

_REGISTRY: dict[str, CommandHandler] = {}


def register(name: str, handler: CommandHandler) -> None:
    """Зарегистрировать обработчик команды по каноническому имени."""
    _REGISTRY[name.lower()] = handler


def get_handler(name: str) -> CommandHandler | None:
    """Получить обработчик по каноническому имени."""
    return _REGISTRY.get(name.lower())


def list_registered() -> list[str]:
    """Список зарегистрированных команд."""
    return sorted(_REGISTRY.keys())


async def dispatch_command(
    session: AsyncSession,
    message: Message,
    body: str,
) -> None:
    """Разобрать тело команды и вызвать обработчик."""
    parts = body.split()
    if not parts:
        return

    cmd_name = parts[0].lower()
    args = parts[1:]

    cmd = await command_service.get_command_by_alias(session, cmd_name)
    canonical = cmd.name if cmd is not None else cmd_name

    handler = get_handler(canonical)
    if handler is None:
        return

    required = cmd.priority_required if cmd is not None else 0
    if required > 0:
        priority = await role_service.get_user_priority(
            session, message.peer_id, message.from_id
        )
        if priority < required:
            await message.answer("Недостаточно прав для этой команды.")
            return

    await handler(session, message, args)