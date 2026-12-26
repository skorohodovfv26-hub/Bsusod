"""Хендлеры команд владельцев (приоритет 100)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from services import chat_manager, command_service, role_service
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


@register("settings")
async def cmd_settings(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Показать настройки беседы."""
    chat = await chat_manager.get_chat(session, message.peer_id)
    if chat is None:
        await message.answer("Чат не зарегистрирован.")
        return
    lines = [
        f"Название: {chat.title or '-'}",
        f"Активен: {'да' if chat.is_active else 'нет'}",
        f"Тишина: {'да' if chat.silence_mode else 'нет'}",
        f"Префикс: {chat.prefix or '-'}",
        f"Приветствие: {'есть' if chat.welcome_text else '-'}",
        f"Правила: {'есть' if chat.rules_text else '-'}",
    ]
    await message.answer("\n".join(lines))


@register("sync")
async def cmd_sync(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Синхронизировать участников с БД (упрощённо)."""
    from services.vk_client import get_api
    try:
        resp = await get_api().messages.getConversationMembers(
            peer_id=message.peer_id
        )
        profiles = resp.profiles
        synced = 0
        for profile in profiles:
            await chat_manager.upsert_member(
                session, message.peer_id, profile.id
            )
            synced += 1
        await message.answer(f"Синхронизировано участников: {synced}.")
    except Exception:
        await message.answer("Не удалось синхронизировать участников.")


@register("wipe")
async def cmd_wipe(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Очистка данных чата."""
    what = args[0].lower() if args else ""
    if what not in ("warns", "bans", "roles", "nicks"):
        await message.answer("Укажите: warns / bans / roles / nicks.")
        return
    # УПРОЩЕНИЕ: реализация очистки конкретного типа данных.
    await message.answer(f"Очистка '{what}' пока не реализована.")


@register("editcmd")
async def cmd_editcmd(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Изменить приоритет команды."""
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("Формат: editcmd <команда> <приоритет>.")
        return
    name = args[0].lower()
    priority = int(args[1])
    ok = await command_service.update_command_priority(session, name, priority)
    if not ok:
        await message.answer("Команда не найдена.")
        return
    await message.answer(f"Приоритет команды {name} изменён на {priority}.")


@register("addowner")
async def cmd_addowner(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Добавить владельца (100)."""
    target = _resolve_target(message, args)
    owners = await role_service.count_owners(session, message.peer_id)
    if owners >= role_service.MAX_OWNERS_PER_CHAT:
        await message.answer("Достигнут лимит владельцев (10).")
        return
    await role_service.set_user_priority(session, message.peer_id, target, 100)
    await message.answer(f"@id{target} стал владельцем (100).")


@register("delowner")
async def cmd_delowner(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять владельца."""
    target = _resolve_target(message, args)
    if await role_service.is_last_owner(session, message.peer_id, target):
        await message.answer("Нельзя снять последнего владельца.")
        return
    await role_service.reset_user_priority(session, message.peer_id, target)
    await message.answer(f"@id{target} лишён роли владельца.")


@register("prefix")
async def cmd_prefix(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Изменить префикс команд в беседе."""
    if not args:
        await message.answer("Укажите символ префикса.")
        return
    prefix = args[0]
    if len(prefix) > 4:
        await message.answer("Префикс не длиннее 4 символов.")
        return
    await chat_manager.set_prefix(session, message.peer_id, prefix)
    await message.answer(f"Префикс установлен: {prefix}")