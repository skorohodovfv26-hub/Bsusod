"""Хендлеры команд модерации (приоритет 20)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from models.chat_member import ChatMember
from models.user import User
from services import moderation_service, role_service
from utils.args import parse_user_id
from utils.timeparse import parse_duration


def _resolve_target(message: Message, args: list[str]) -> int:
    """Цель: из аргумента, reply или сам автор."""
    if args:
        parsed = parse_user_id(args[0])
        if parsed is not None:
            return parsed
    if message.reply_message is not None:
        return message.reply_message.from_id
    return message.from_id


async def _check_immunity(
    session: AsyncSession,
    peer_id: int,
    target_id: int,
    actor_id: int,
) -> bool:
    """True, если цель под иммунитетом и автор её не перебивает."""
    if not await moderation_service.has_immunity(session, peer_id, target_id):
        return False
    actor_priority = await role_service.get_user_priority(session, peer_id, actor_id)
    target_priority = await role_service.get_user_priority(session, peer_id, target_id)
    return target_priority >= actor_priority


@register("mute")
async def cmd_mute(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Замутить пользователя."""
    target = _resolve_target(message, args)
    if target == message.from_id:
        await message.answer("Нельзя замутить самого себя.")
        return

    duration = None
    reason_parts: list[str] = []
    for arg in args[1:]:
        if duration is None:
            duration = parse_duration(arg)
            if duration is not None:
                continue
        reason_parts.append(arg)

    if duration is None:
        await message.answer("Укажите время: 10s/10m/10h/10d.")
        return

    if await _check_immunity(session, message.peer_id, target, message.from_id):
        await message.answer("У пользователя иммунитет.")
        return

    reason = " ".join(reason_parts).strip() or None
    await moderation_service.mute_user(
        session, message.peer_id, target, duration, reason
    )
    await message.answer(f"@id{target} замучен на {duration}.")


@register("unmute")
async def cmd_unmute(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Размутить пользователя."""
    target = _resolve_target(message, args)
    ok = await moderation_service.unmute_user(session, message.peer_id, target)
    await message.answer(
        f"@id{target} размучен." if ok else "Пользователь не в муте."
    )


@register("kick")
async def cmd_kick(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Кикнуть пользователя."""
    target = _resolve_target(message, args)
    if target == message.from_id:
        await message.answer("Нельзя кикнуть самого себя.")
        return

    if await _check_immunity(session, message.peer_id, target, message.from_id):
        await message.answer("У пользователя иммунитет.")
        return

    from services.vk_client import kick_user
    ok = await kick_user(message.peer_id, target)
    await message.answer(
        f"@id{target} исключён." if ok else "Не удалось исключить."
    )


@register("warn")
async def cmd_warn(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Выдать предупреждение."""
    target = _resolve_target(message, args)
    if target == message.from_id:
        await message.answer("Нельзя предупредить самого себя.")
        return

    if await _check_immunity(session, message.peer_id, target, message.from_id):
        await message.answer("У пользователя иммунитет.")
        return

    reason = " ".join(args[1:]).strip() or None
    _, banned = await moderation_service.warn_and_maybe_ban(
        session, message.peer_id, target, reason
    )
    text = f"@id{target} получил предупреждение."
    if banned:
        text += " Достигнут лимит - выдан бан на 1 день."
    await message.answer(text)


@register("unwarn")
async def cmd_unwarn(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять последний пред."""
    target = _resolve_target(message, args)
    ok = await moderation_service.remove_last_warn(
        session, message.peer_id, target, message.from_id
    )
    await message.answer(
        f"Пред снят с @id{target}." if ok else "Активных предов нет."
    )


@register("warns")
async def cmd_warns(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Активные преды пользователя."""
    target = _resolve_target(message, args)
    warns = await moderation_service.get_active_warns(
        session, message.peer_id, target
    )
    if not warns:
        await message.answer("Активных предупреждений нет.")
        return
    lines = [f"Предупреждения @id{target}:"]
    for w in warns:
        lines.append(f"- {w.created_at:%Y-%m-%d}: {w.reason or 'без причины'}")
    await message.answer("\n".join(lines))


@register("warnhistory")
async def cmd_warnhistory(session: AsyncSession, message: Message, args: list[str]) -> None:
    """История предов пользователя."""
    target = _resolve_target(message, args)
    warns = await moderation_service.get_warn_history(
        session, message.peer_id, target
    )
    if not warns:
        await message.answer("История предупреждений пуста.")
        return
    lines = [f"История предов @id{target}:"]
    for w in warns:
        status = "снят" if w.removed_at else "активен"
        lines.append(
            f"- {w.created_at:%Y-%m-%d} ({status}): {w.reason or 'без причины'}"
        )
    await message.answer("\n".join(lines))


@register("warnlist")
async def cmd_warnlist(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список пользователей с активными предами."""
    rows = await moderation_service.list_users_with_warns(
        session, message.peer_id
    )
    if not rows:
        await message.answer("Пользователей с предами нет.")
        return
    lines = ["Пользователи с предами:"]
    for user_id, count in rows:
        lines.append(f"@id{user_id} - {count}")
    await message.answer("\n".join(lines))


@register("baninfo")
async def cmd_baninfo(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Инфо о бане пользователя."""
    target = _resolve_target(message, args)
    ban = await moderation_service.get_active_ban(
        session, message.peer_id, target
    )
    if ban is None:
        await message.answer("Пользователь не забанен.")
        return
    until = ban.until.strftime("%Y-%m-%d %H:%M") if ban.until else "навсегда"
    await message.answer(
        f"@id{target} забанен до {until}. Причина: {ban.reason or 'не указана'}"
    )


@register("nick")
async def cmd_nick(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Показать никнейм пользователя."""
    target = _resolve_target(message, args)
    result = await session.execute(select(User).where(User.user_id == target))
    user = result.scalar_one_or_none()
    if user is None or not user.nickname:
        await message.answer("Никнейм не установлен.")
        return
    await message.answer(f"Никнейм @id{target}: {user.nickname}")


@register("setnick")
async def cmd_setnick(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Установить никнейм."""
    target = _resolve_target(message, args)
    nick_parts = args[1:] if args and parse_user_id(args[0]) is not None else args
    nickname = " ".join(nick_parts).strip()
    if not nickname:
        await message.answer("Укажите никнейм.")
        return

    result = await session.execute(select(User).where(User.user_id == target))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(user_id=target)
        session.add(user)
    user.nickname = nickname
    await session.flush()
    await message.answer(f"Никнейм @id{target} установлен: {nickname}")


@register("removenick")
async def cmd_removenick(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Удалить никнейм."""
    target = _resolve_target(message, args)
    result = await session.execute(select(User).where(User.user_id == target))
    user = result.scalar_one_or_none()
    if user is None or not user.nickname:
        await message.answer("Никнейма и так нет.")
        return
    user.nickname = None
    await session.flush()
    await message.answer(f"Никнейм @id{target} удалён.")


@register("nlist")
async def cmd_nlist(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список пользователей с никами."""
    result = await session.execute(
        select(User).where(User.nickname.is_not(None))
    )
    users = result.scalars().all()
    if not users:
        await message.answer("Никнеймов нет.")
        return
    lines = ["Пользователи с никами:"]
    for u in users:
        lines.append(f"@id{u.user_id} - {u.nickname}")
    await message.answer("\n".join(lines))


@register("nonames")
async def cmd_noname(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Пользователи без ников."""
    result = await session.execute(
        select(ChatMember).where(ChatMember.peer_id == message.peer_id)
    )
    members = result.scalars().all()
    if not members:
        await message.answer("Участники ещё не синхронизированы.")
        return

    user_ids = [m.user_id for m in members]
    result = await session.execute(
        select(User).where(
            User.user_id.in_(user_ids),
            User.nickname.is_(None),
        )
    )
    no_nick = result.scalars().all()
    if not no_nick:
        await message.answer("У всех участников есть ники.")
        return
    lines = ["Без ников:"]
    for u in no_nick:
        lines.append(f"@id{u.user_id}")
    await message.answer("\n".join(lines))


@register("checknicks")
async def cmd_checknicks(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Удалить ники у вышедших из чата (упрощённо)."""
    # УПРОЩЕНИЕ: без запроса участников из VK просто чистим ники
    # пользователей, которых нет в chat_members.
    result = await session.execute(
        select(ChatMember.user_id).where(ChatMember.peer_id == message.peer_id)
    )
    member_ids = {row[0] for row in result.all()}
    if not member_ids:
        await message.answer("Участники не синхронизированы.")
        return

    result = await session.execute(
        select(User).where(User.nickname.is_not(None))
    )
    users = result.scalars().all()
    removed = 0
    for u in users:
        if u.user_id not in member_ids:
            u.nickname = None
            removed += 1

    await session.flush()
    await message.answer(f"Удалено ников у вышедших: {removed}")


@register("zov")
async def cmd_zov(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Упомянуть всех."""
    text = " ".join(args).strip()
    result = await session.execute(
        select(ChatMember.user_id).where(ChatMember.peer_id == message.peer_id)
    )
    ids = [row[0] for row in result.all()]
    if not ids:
        await message.answer("Участники не синхронизированы.")
        return
    mentions = " ".join(f"@id{i}" for i in ids)
    await message.answer(f"{text}\n{mentions}".strip())


@register("reg")
async def cmd_reg(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Дата регистрации в VK."""
    target = _resolve_target(message, args)
    from services.vk_client import get_api
    try:
        users = await get_api().users.get(user_ids=[target])
        if not users:
            await message.answer("Пользователь не найден.")
            return
        # В VK API нет прямой даты регистрации в users.get,
        # поэтому показываем заглушку.
        await message.answer(
            "Дата регистрации недоступна через API без отдельного запроса."
        )
    except Exception:
        await message.answer("Не удалось получить данные.")


@register("nomention")
async def cmd_nomention(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Отключить упоминания в чате (упрощённо)."""
    # УПРОЩЕНИЕ: отдельного поля нет, храним в чате через prefix не выйдет.
    await message.answer("Функция отключения упоминаний в разработке.")


@register("chatinfo")
async def cmd_chatinfo(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Инфо о беседе."""
    from services.vk_client import get_chat_info
    info = await get_chat_info(message.peer_id)
    if info is None:
        await message.answer("Не удалось получить информацию о беседе.")
        return
    await message.answer(
        f"Название: {info['title']}\n"
        f"Участников: {info['members_count']}\n"
        f"Chat ID: {info['chat_id']}"
    )