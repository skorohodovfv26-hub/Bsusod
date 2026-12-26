"""Системные команды бота (bot* и sys*)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from config.settings import settings
from handlers.commands.registry import register
from services import bot_admin_service, chat_manager, command_service, role_service
from utils.args import parse_user_id


async def _is_owner(user_id: int) -> bool:
    """Проверка владельца бота."""
    return user_id == settings.owner_id


async def _is_staff(session: AsyncSession, user_id: int, min_level: int = 10) -> bool:
    """Проверка стаффа бота."""
    if await _is_owner(user_id):
        return True
    level = await bot_admin_service.get_bot_role(session, user_id)
    return level is not None and level >= min_level


@register("botstats")
async def cmd_botstats(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Статистика бота."""
    if not await _is_staff(session, message.from_id):
        return
    chats = await bot_admin_service.count_chats(session)
    users = await bot_admin_service.count_users(session)
    messages = await bot_admin_service.count_messages(session)
    await message.answer(
        f"Чатов: {chats}\nПользователей: {users}\nСообщений: {messages}"
    )


@register("botuptime")
async def cmd_botuptime(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Аптайм бота."""
    if not await _is_staff(session, message.from_id):
        return
    # УПРОЩЕНИЕ: метка запуска пока не сохраняется, аптайм не вычисляется.
    await message.answer("Аптайм: недоступен без метки запуска.")


@register("botping")
async def cmd_botping(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Пинг."""
    if not await _is_staff(session, message.from_id):
        return
    await message.answer("Pong.")


@register("botversion")
async def cmd_botversion(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Версия бота."""
    if not await _is_staff(session, message.from_id):
        return
    await message.answer("VK Chat Manager v0.1.0")


@register("botgroups")
async def cmd_botgroups(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Группы бота."""
    if not await _is_staff(session, message.from_id):
        return
    ids = ", ".join(str(g) for g in settings.group_id_list) or "-"
    await message.answer(f"GROUP_IDS: {ids}")


@register("bothealth")
async def cmd_bothealth(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Здоровье бота."""
    if not await _is_staff(session, message.from_id):
        return
    await message.answer("Бот работает.")


@register("botchats")
async def cmd_botchats(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список чатов (N)."""
    if not await _is_staff(session, message.from_id):
        return
    limit = int(args[0]) if args and args[0].isdigit() else 20
    chats = await chat_manager.list_active_chats(session)
    lines = ["Чаты:"]
    for c in chats[:limit]:
        lines.append(f"- {c.peer_id}: {c.title or '-'}")
    await message.answer("\n".join(lines))


@register("botusers")
async def cmd_botusers(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список пользователей (N)."""
    if not await _is_staff(session, message.from_id):
        return
    limit = int(args[0]) if args and args[0].isdigit() else 20
    users = await bot_admin_service.list_recent_users(session, limit)
    lines = ["Пользователи:"]
    for u in users:
        lines.append(f"- @id{u.user_id}: {u.nickname or '-'}")
    await message.answer("\n".join(lines))


@register("botcommands")
async def cmd_botcommands(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список команд из БД."""
    if not await _is_staff(session, message.from_id):
        return
    commands = await command_service.list_commands(session)
    lines = ["Команды:"]
    for c in commands:
        lines.append(f"- {c.name} ({c.priority_required})")
    await message.answer("\n".join(lines))


@register("botreplies")
async def cmd_botreplies(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список автоответов."""
    if not await _is_staff(session, message.from_id):
        return
    replies = await command_service.list_auto_replies(session)
    if not replies:
        await message.answer("Автоответов нет.")
        return
    lines = ["Автоответы:"]
    for r in replies:
        lines.append(f"- {r.keyword}: {r.response_template}")
    await message.answer("\n".join(lines))


@register("boterrors")
async def cmd_boterrors(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Ошибки."""
    if not await _is_staff(session, message.from_id):
        return
    # УПРОЩЕНИЕ: выдача ошибок из логгера пока не реализована.
    await message.answer("Логи ошибок доступны в файле логов.")


@register("botlogs")
async def cmd_botlogs(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Логи."""
    if not await _is_staff(session, message.from_id):
        return
    # УПРОЩЕНИЕ: чтение логов из файла пока не реализовано.
    await message.answer("Логи смотрите в LOG_FILE.")


@register("botreload")
async def cmd_botreload(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Перезагрузка."""
    if not await _is_staff(session, message.from_id):
        return
    # УПРОЩЕНИЕ: перезапуск через systemd, внутри процесса не делаем.
    await message.answer("Перезагрузка через systemd.")


@register("botbackup")
async def cmd_botbackup(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Бэкап."""
    if not await _is_staff(session, message.from_id):
        return
    # УПРОЩЕНИЕ: резервное копирование БД пока не реализовано.
    await message.answer("Бэкап: копирование БД вручную.")


@register("syssetrole")
async def cmd_syssetrole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Назначить должность бота (только владелец)."""
    if not await _is_owner(message.from_id):
        await message.answer("Только владелец бота.")
        return
    if len(args) < 2:
        await message.answer("Формат: syssetrole <ID> <должность>.")
        return
    target = parse_user_id(args[0])
    if target is None or not args[1].isdigit():
        await message.answer("Неверный ID или уровень.")
        return
    try:
        await bot_admin_service.set_bot_role(session, target, int(args[1]))
    except ValueError as exc:
        await message.answer(str(exc))
        return
    await message.answer(f"@id{target}: должность {args[1]}.")


@register("sysremoverole")
async def cmd_sysremoverole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять должность бота (только владелец)."""
    if not await _is_owner(message.from_id):
        await message.answer("Только владелец бота.")
        return
    if not args:
        await message.answer("Укажите ID.")
        return
    target = parse_user_id(args[0])
    if target is None:
        await message.answer("Неверный ID.")
        return
    await bot_admin_service.set_bot_role(session, target, None)
    await message.answer(f"@id{target}: должность снята.")


@register("sysroles")
async def cmd_sysroles(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список должностей бота."""
    if not await _is_staff(session, message.from_id):
        return
    staff = await bot_admin_service.list_staff(session)
    if not staff:
        await message.answer("Стаффа нет.")
        return
    lines = ["Стафф бота:"]
    for u in staff:
        lines.append(
            f"- @id{u.user_id}: {bot_admin_service.get_bot_role_name(u.bot_role)}"
        )
    await message.answer("\n".join(lines))


@register("setstaff")
async def cmd_setstaff(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Назначить должность (90+)."""
    if not await _is_staff(session, message.from_id, 90):
        await message.answer("Недостаточно прав.")
        return
    if len(args) < 2:
        await message.answer("Формат: setstaff <ID> <должность>.")
        return
    target = parse_user_id(args[0])
    if target is None or not args[1].isdigit():
        await message.answer("Неверный ID или уровень.")
        return
    try:
        await bot_admin_service.set_bot_role(session, target, int(args[1]))
    except ValueError as exc:
        await message.answer(str(exc))
        return
    await message.answer(f"@id{target}: должность {args[1]}.")


@register("delstaff")
async def cmd_delstaff(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять должность (90+)."""
    if not await _is_staff(session, message.from_id, 90):
        await message.answer("Недостаточно прав.")
        return
    if not args:
        await message.answer("Укажите ID.")
        return
    target = parse_user_id(args[0])
    if target is None:
        await message.answer("Неверный ID.")
        return
    await bot_admin_service.set_bot_role(session, target, None)
    await message.answer(f"@id{target}: должность снята.")


@register("setprefix")
async def cmd_setprefix(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Установить префикс (90+)."""
    if not await _is_staff(session, message.from_id, 90):
        await message.answer("Недостаточно прав.")
        return
    # УПРОЩЕНИЕ: системный setprefix не меняет префикс чата, используйте /prefix.
    await message.answer("Используйте /prefix в чате.")


@register("sysrole")
async def cmd_sysrole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Выдать роль в текущем чате (60+)."""
    if not await _is_staff(session, message.from_id, 60):
        await message.answer("Недостаточно прав.")
        return
    if len(args) < 2 or not args[1].isdigit():
        await message.answer("Формат: sysrole <ID> <роль>.")
        return
    target = parse_user_id(args[0])
    if target is None:
        await message.answer("Неверный ID.")
        return
    actor_priority = await role_service.get_user_priority(
        session, message.peer_id, message.from_id
    )
    priority = int(args[1])
    if priority > actor_priority:
        await message.answer("Нельзя выдать роль выше своей.")
        return
    await role_service.set_user_priority(session, message.peer_id, target, priority)
    await message.answer(f"@id{target} получил роль {priority}.")


@register("sysrr")
async def cmd_sysrr(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять роль в текущем чате (60+)."""
    if not await _is_staff(session, message.from_id, 60):
        await message.answer("Недостаточно прав.")
        return
    if not args:
        await message.answer("Укажите ID.")
        return
    target = parse_user_id(args[0])
    if target is None:
        await message.answer("Неверный ID.")
        return
    await role_service.reset_user_priority(session, message.peer_id, target)
    await message.answer(f"Роль @id{target} снята.")


@register("botban")
async def cmd_botban(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Забанить пользователя ботом (60+)."""
    if not await _is_staff(session, message.from_id, 60):
        await message.answer("Недостаточно прав.")
        return
    if not args:
        await message.answer("Укажите ID.")
        return
    target = parse_user_id(args[0])
    if target is None:
        await message.answer("Неверный ID.")
        return
    await bot_admin_service.bot_ban_user(session, target)
    await message.answer(f"@id{target} забанен ботом.")


@register("botbanc")
async def cmd_botbanc(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Забанить чат ботом (60+)."""
    if not await _is_staff(session, message.from_id, 60):
        await message.answer("Недостаточно прав.")
        return
    if not args or not args[0].isdigit():
        await message.answer("Укажите peer_id чата.")
        return
    await bot_admin_service.bot_ban_chat(session, int(args[0]))
    await message.answer("Чат забанен ботом.")


@register("botbans")
async def cmd_botbans(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список банов бота."""
    if not await _is_staff(session, message.from_id):
        return
    users, chats = await bot_admin_service.list_bot_bans(session)
    lines = ["Баны бота:"]
    for u in users:
        lines.append(f"- пользователь @id{u.user_id}")
    for c in chats:
        lines.append(f"- чат {c.peer_id}")
    await message.answer("\n".join(lines) if len(lines) > 1 else "Банов нет.")


@register("staffhelp")
async def cmd_staffhelp(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Справка по системным командам."""
    await message.answer(
        "Системные команды:\n"
        "bot* - стафф (10+)\n"
        "syssetrole/sysremoverole - владелец\n"
        "sysrole/sysrr - 60+\n"
        "setstaff/delstaff - 90+\n"
        "sysroles - 40+"
    )