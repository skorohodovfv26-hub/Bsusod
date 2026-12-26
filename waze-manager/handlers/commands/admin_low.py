"""Хендлеры команд администраторов (приоритет 40)."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from models.user import User
from services import chat_manager, moderation_service, role_service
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


@register("ban")
async def cmd_ban(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Забанить пользователя."""
    target = _resolve_target(message, args)
    if target == message.from_id:
        await message.answer("Нельзя забанить самого себя.")
        return

    duration = None
    reason_parts: list[str] = []
    for arg in args[1:]:
        if duration is None and arg.isdigit():
            duration = timedelta(days=int(arg))
            continue
        reason_parts.append(arg)

    reason = " ".join(reason_parts).strip() or None
    await moderation_service.ban_user(
        session, message.peer_id, target, duration, reason
    )
    until_text = f"на {duration.days} дн." if duration else "навсегда"
    await message.answer(f"@id{target} забанен {until_text}.")


@register("unban")
async def cmd_unban(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Разбанить пользователя."""
    target = _resolve_target(message, args)
    ok = await moderation_service.unban_user(session, message.peer_id, target)
    await message.answer(
        f"@id{target} разбанен." if ok else "Пользователь не забанен."
    )


@register("banlist")
async def cmd_banlist(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список забаненных."""
    bans = await moderation_service.list_active_bans(session, message.peer_id)
    if not bans:
        await message.answer("Забаненных нет.")
        return
    lines = ["Забаненные:"]
    for b in bans:
        until = b.until.strftime("%Y-%m-%d") if b.until else "навсегда"
        lines.append(f"@id{b.user_id} до {until}")
    await message.answer("\n".join(lines))


@register("helper")
async def cmd_helper(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Выдать приоритет 20."""
    target = _resolve_target(message, args)
    await role_service.set_user_priority(session, message.peer_id, target, 20)
    await message.answer(f"@id{target} получил роль помощника (20).")


@register("unhelper")
async def cmd_unhelper(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять приоритет 20."""
    target = _resolve_target(message, args)
    await role_service.reset_user_priority(session, message.peer_id, target)
    await message.answer(f"@id{target} лишён роли помощника.")


@register("role")
async def cmd_role(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Выдать роль по приоритету."""
    target = _resolve_target(message, args)
    role_args = args[1:] if args and parse_user_id(args[0]) is not None else args
    if not role_args:
        await message.answer("Укажите приоритет роли.")
        return
    try:
        priority = int(role_args[0])
    except ValueError:
        await message.answer("Приоритет должен быть числом.")
        return

    actor_priority = await role_service.get_user_priority(
        session, message.peer_id, message.from_id
    )
    if priority > actor_priority:
        await message.answer("Нельзя выдать роль выше своей.")
        return

    await role_service.set_user_priority(session, message.peer_id, target, priority)
    await message.answer(f"@id{target} получил роль {priority}.")


@register("removerole")
async def cmd_removerole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять роль."""
    target = _resolve_target(message, args)
    if await role_service.is_last_owner(session, message.peer_id, target):
        await message.answer("Нельзя снять последнего владельца.")
        return
    await role_service.reset_user_priority(session, message.peer_id, target)
    await message.answer(f"Роль @id{target} снята.")


@register("roles")
async def cmd_roles(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список ролей из справочника."""
    roles = await role_service.list_roles(session)
    if not roles:
        await message.answer("Роли не настроены.")
        return
    lines = ["Роли:"]
    for r in roles:
        lines.append(f"{r.priority} - {r.name}")
    await message.answer("\n".join(lines))


@register("silence")
async def cmd_silence(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Переключить режим тишины."""
    state = await chat_manager.toggle_silence(session, message.peer_id)
    await message.answer(
        "Режим тишины включён." if state else "Режим тишины выключен."
    )


@register("getbynick")
async def cmd_getbynick(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Найти пользователей по части никнейма."""
    query = " ".join(args).strip()
    if not query:
        await message.answer("Укажите часть никнейма.")
        return
    result = await session.execute(
        select(User).where(User.nickname.ilike(f"%{query}%"))
    )
    users = result.scalars().all()
    if not users:
        await message.answer("Никого не найдено.")
        return
    lines = ["Найдены:"]
    for u in users:
        lines.append(f"@id{u.user_id} - {u.nickname}")
    await message.answer("\n".join(lines))


@register("mutes")
async def cmd_mutes(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список замученных."""
    mutes = await moderation_service.list_active_mutes(session, message.peer_id)
    if not mutes:
        await message.answer("Замученных нет.")
        return
    lines = ["Замученные:"]
    for m in mutes:
        lines.append(f"@id{m.user_id} до {m.until:%Y-%m-%d %H:%M}")
    await message.answer("\n".join(lines))


@register("moderlist")
async def cmd_moderlist(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список модераторов (40)."""
    members = await role_service.list_members_by_min_priority(
        session, message.peer_id, 40
    )
    if not members:
        await message.answer("Модераторов нет.")
        return
    lines = ["Модераторы:"]
    for m in members:
        lines.append(f"@id{m.user_id} (приоритет {m.priority})")
    await message.answer("\n".join(lines))


@register("adminlist")
async def cmd_adminlist(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список администраторов (60+)."""
    members = await role_service.list_members_by_min_priority(
        session, message.peer_id, 60
    )
    if not members:
        await message.answer("Администраторов нет.")
        return
    lines = ["Администраторы:"]
    for m in members:
        lines.append(f"@id{m.user_id} (приоритет {m.priority})")
    await message.answer("\n".join(lines))


@register("ownerlist")
async def cmd_ownerlist(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список владельцев (100)."""
    members = await role_service.list_members_by_min_priority(
        session, message.peer_id, 100
    )
    if not members:
        await message.answer("Владельцев нет.")
        return
    lines = ["Владельцы:"]
    for m in members:
        lines.append(f"@id{m.user_id}")
    await message.answer("\n".join(lines))


@register("whois")
async def cmd_whois(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Вся инфа о пользователе."""
    target = _resolve_target(message, args)
    result = await session.execute(select(User).where(User.user_id == target))
    user = result.scalar_one_or_none()

    priority = await role_service.get_user_priority(
        session, message.peer_id, target
    )
    role = await role_service.get_role_by_priority(session, priority)
    role_name = role.name if role else str(priority)

    warns = await moderation_service.count_active_warns(
        session, message.peer_id, target
    )
    mute = await moderation_service.get_active_mute(
        session, message.peer_id, target
    )
    ban = await moderation_service.get_active_ban(
        session, message.peer_id, target
    )

    lines = [
        f"ID: {target}",
        f"Никнейм: {user.nickname if user and user.nickname else '-'}",
        f"Роль: {role_name}",
        f"Предов: {warns}",
        f"Мут: {'да' if mute else 'нет'}",
        f"Бан: {'да' if ban else 'нет'}",
    ]
    await message.answer("\n".join(lines))