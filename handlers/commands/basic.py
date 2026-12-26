"""Хендлеры базовых команд (приоритет 0)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from services import chat_manager, command_service, role_service
from services.stats_service import get_user_stats


@register("ping")
async def cmd_ping(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Статус бота."""
    await message.answer("Бот работает.")


@register("start")
async def cmd_start(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Активировать бота в беседе."""
    await chat_manager.activate_chat(session, message.peer_id)
    await message.answer("Бот активирован в этой беседе.")


@register("help")
async def cmd_help(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Справочник команд, сгруппированный по приоритетам."""
    min_priority = 0
    if args:
        try:
            min_priority = int(args[0])
        except ValueError:
            min_priority = 0

    commands = await command_service.list_commands_by_priority(session, min_priority)
    groups: dict[int, list[str]] = {}
    for cmd in commands:
        groups.setdefault(cmd.priority_required, []).append(cmd.name)

    lines = ["Справочник команд:"]
    for priority in sorted(groups.keys(), reverse=True):
        names = ", ".join(sorted(groups[priority]))
        lines.append(f"{priority}+: {names}")
    await message.answer("\n".join(lines))


@register("stats")
async def cmd_stats(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Статистика пользователя."""
    from utils.args import parse_user_id

    target_id = message.from_id
    if args:
        parsed = parse_user_id(args[0])
        if parsed is not None:
            target_id = parsed

    text = await get_user_stats(session, message.peer_id, target_id)
    await message.answer(text)


@register("rules")
async def cmd_rules(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Правила беседы."""
    chat = await chat_manager.get_chat(session, message.peer_id)
    if chat is None or not chat.rules_text:
        await message.answer("Правила в этой беседе не установлены.")
        return
    await message.answer(chat.rules_text)


@register("admins")
async def cmd_admins(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список руководителей (приоритет >= 40)."""
    members = await role_service.list_members_by_min_priority(
        session, message.peer_id, 40
    )
    if not members:
        await message.answer("Руководство не назначено.")
        return

    lines = ["Руководство беседы:"]
    for m in members:
        role = await role_service.get_role_by_priority(session, m.priority)
        role_name = role.name if role else str(m.priority)
        lines.append(f"id{m.user_id} - {role_name}")
    await message.answer("\n".join(lines))


@register("online")
async def cmd_online(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список онлайн (упрощённо - по last_active_at)."""
    await message.answer("Список онлайн доступен после синхронизации активности.")


@register("try")
async def cmd_try(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Попробовать действие."""
    action = " ".join(args).strip() or "что-то сделать"
    await message.answer(f"Вы попытались {action}, но ничего не вышло.")