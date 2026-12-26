"""Хендлеры команд администраторов (приоритет 80)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from services import role_service, vk_client
from utils.args import parse_user_id


def _resolve_target(message: Message, args: list[str]) -> int:
    """Цель: из аргумента, reply или сам автор."""
    if args:
        parsed = parse_user_id(args[0])
        if parsed is not None:
            return parsed
    if message.reply_message is not None:
        return message.reply_message.from_id
    return message.from_id


@register("admin")
async def cmd_admin(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Выдать приоритет 60."""
    target = _resolve_target(message, args)
    await role_service.set_user_priority(session, message.peer_id, target, 60)
    await message.answer(f"@id{target} стал администратором (60).")


@register("unadmin")
async def cmd_unadmin(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять приоритет 60."""
    target = _resolve_target(message, args)
    await role_service.reset_user_priority(session, message.peer_id, target)
    await message.answer(f"@id{target} лишён роли администратора.")


@register("newrole")
async def cmd_newrole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Создать новую роль: newrole <приоритет> <название>."""
    if len(args) < 2 or not args[0].isdigit():
        await message.answer("Формат: newrole <приоритет> <название>.")
        return

    priority = int(args[0])
    name = " ".join(args[1:]).strip()
    try:
        await role_service.create_role(session, priority, name)
    except ValueError as exc:
        await message.answer(str(exc))
        return
    await message.answer(f"Роль {priority} - {name} создана.")


@register("delrole")
async def cmd_delrole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Удалить роль по приоритету."""
    if not args or not args[0].isdigit():
        await message.answer("Укажите приоритет роли.")
        return
    priority = int(args[0])
    ok = await role_service.delete_role(session, priority)
    await message.answer(
        f"Роль {priority} удалена." if ok else "Роль не найдена."
    )


@register("pin")
async def cmd_pin(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Закрепить сообщение."""
    await message.answer("Закрепление сообщений выполняется вручную в VK.")


@register("unpin")
async def cmd_unpin(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Открепить сообщение."""
    await message.answer("Открепление сообщений выполняется вручную в VK.")


@register("inactive")
async def cmd_inactive(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Кикнуть неактивных."""
    days = int(args[0]) if args and args[0].isdigit() else 30
    # УПРОЩЕНИЕ: требует синхронизации last_active_at и запроса участников.
    await message.answer(
        f"Кик неактивных за {days} дн. требует синхронизации активности."
    )


@register("setup")
async def cmd_setup(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Быстрая настройка беседы."""
    await message.answer(
        "Быстрая настройка: установите приветствие (/welcome), "
        "правила (/setrules) и роли (/role)."
    )