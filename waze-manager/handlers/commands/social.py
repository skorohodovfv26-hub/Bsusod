"""Хендлеры социальных команд: kiss, hug, marriage, divorce."""

from __future__ import annotations

import random

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from services import social_service
from utils.args import parse_user_id

_KISS_TEMPLATES = [
    "поцеловал(а) {target}",
    "нежно чмокнул(а) {target} в щёку",
    "страстно поцеловал(а) {target}",
]

_HUG_TEMPLATES = [
    "крепко обнял(а) {target}",
    "приобнял(а) {target}",
    "сжал(а) {target} в объятиях",
]


def _resolve_target(message: Message, args: list[str]) -> int:
    """Целевой пользователь: из аргумента или reply."""
    if args:
        parsed = parse_user_id(args[0])
        if parsed is not None:
            return parsed
    if message.reply_message is not None:
        return message.reply_message.from_id
    return message.from_id


@register("kiss")
async def cmd_kiss(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Поцеловать пользователя."""
    target = _resolve_target(message, args)
    text = random.choice(_KISS_TEMPLATES).format(target=f"@id{target}")
    await message.answer(f"@id{message.from_id} {text}")


@register("hug")
async def cmd_hug(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Обнять пользователя."""
    target = _resolve_target(message, args)
    text = random.choice(_HUG_TEMPLATES).format(target=f"@id{target}")
    await message.answer(f"@id{message.from_id} {text}")


@register("marriage")
async def cmd_marriage(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Предложить брак."""
    target = _resolve_target(message, args)
    ok, reason = await social_service.propose_marriage(
        session, message.from_id, target
    )
    if not ok:
        await message.answer(reason)
        return
    await message.answer(f"@id{message.from_id} и @id{target} теперь в браке.")


@register("divorce")
async def cmd_divorce(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Расторгнуть брак."""
    ok, reason = await social_service.divorce(session, message.from_id)
    await message.answer(reason if not ok else "Брак расторгнут.")