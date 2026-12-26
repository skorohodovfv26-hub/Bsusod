"""Хендлеры команд администраторов (приоритет 60)."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from services import (
    chat_manager,
    moderation_service,
    role_service,
    vk_client,
)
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


@register("moder")
async def cmd_moder(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Выдать приоритет 40."""
    target = _resolve_target(message, args)
    await role_service.set_user_priority(session, message.peer_id, target, 40)
    await message.answer(f"@id{target} стал модератором (40).")


@register("unmoder")
async def cmd_unmoder(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять приоритет 40."""
    target = _resolve_target(message, args)
    await role_service.reset_user_priority(session, message.peer_id, target)
    await message.answer(f"@id{target} лишён роли модератора.")


@register("delete")
async def cmd_delete(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Удалить пересланное сообщение (или reply)."""
    target_msg = message.reply_message
    if target_msg is None:
        await message.answer("Ответьте на сообщение, которое нужно удалить.")
        return
    ok = await vk_client.delete_message(message.peer_id, target_msg.id)
    await message.answer(
        "Сообщение удалено." if ok else "Не удалось удалить сообщение."
    )


@register("welcome")
async def cmd_welcome(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Установить/сбросить приветствие."""
    text = " ".join(args).strip()
    await chat_manager.set_welcome(session, message.peer_id, text or None)
    if text:
        await message.answer("Приветствие установлено.")
    else:
        await message.answer("Приветствие сброшено.")


@register("setrules")
async def cmd_setrules(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Установить/сбросить правила."""
    text = " ".join(args).strip()
    await chat_manager.set_rules(session, message.peer_id, text or None)
    if text:
        await message.answer("Правила установлены.")
    else:
        await message.answer("Правила сброшены.")


@register("immunity")
async def cmd_immunity(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Выдать иммунитет."""
    target = _resolve_target(message, args)
    duration = None
    rest = args[1:] if args and parse_user_id(args[0]) is not None else args
    if rest:
        from utils.timeparse import parse_duration
        duration = parse_duration(rest[0])

    await moderation_service.grant_immunity(
        session, message.peer_id, target, duration
    )
    days = duration.days if duration else 30
    await message.answer(f"@id{target} получил иммунитет на {days} дн.")


@register("immunities")
async def cmd_immunities(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список иммунитетов."""
    items = await moderation_service.list_immunities(session, message.peer_id)
    if not items:
        await message.answer("Иммунитетов нет.")
        return
    lines = ["Иммунитеты:"]
    for imm in items:
        lines.append(f"@id{imm.user_id} до {imm.until:%Y-%m-%d}")
    await message.answer("\n".join(lines))


@register("clear")
async def cmd_clear(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Очистить последние N сообщений из БД."""
    count = 10
    if args and args[0].isdigit():
        count = int(args[0])
    deleted = await chat_manager.clear_messages(session, message.peer_id, count)
    await message.answer(f"Удалено из истории: {deleted}.")


@register("say")
async def cmd_say(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Сказать от бота."""
    text = " ".join(args).strip()
    if not text:
        await message.answer("Укажите текст.")
        return
    await message.answer(text)