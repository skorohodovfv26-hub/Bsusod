"""Хендлеры игровых команд: casino, roulette."""

from __future__ import annotations

import random

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from services import economy_service


@register("casino")
async def cmd_casino(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Казино: ставка EUR. 50% x2, 10% x5, 40% проигрыш."""
    if not args or not args[0].isdigit():
        await message.answer("Укажите ставку в EUR.")
        return

    bet = int(args[0])
    if bet <= 0:
        await message.answer("Ставка должна быть больше нуля.")
        return

    user = await economy_service.get_user(session, message.from_id)
    if user is None or user.balance_eur < bet:
        await message.answer("Недостаточно EUR.")
        return

    roll = random.random()
    if roll < 0.5:
        win = bet
        user.balance_eur += win
        text = f"Победа! Выигрыш: {win} EUR (x2)."
    elif roll < 0.6:
        win = bet * 4
        user.balance_eur += win
        text = f"Джекпот! Выигрыш: {win} EUR (x5)."
    else:
        user.balance_eur -= bet
        text = f"Проигрыш: -{bet} EUR."

    await session.flush()
    await message.answer(text)


@register("roulette")
async def cmd_roulette(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Рулетка: ставка и цвет/число (упрощённо)."""
    if len(args) < 2 or not args[0].isdigit():
        await message.answer("Формат: roulette <ставка> <красное/чёрное/число>.")
        return

    bet = int(args[0])
    choice = args[1].lower()

    user = await economy_service.get_user(session, message.from_id)
    if user is None or user.balance_eur < bet:
        await message.answer("Недостаточно EUR.")
        return

    number = random.randint(0, 36)
    color = "красное" if number % 2 == 0 and number != 0 else "чёрное"

    if choice in ("красное", "чёрное"):
        if choice == color:
            user.balance_eur += bet
            text = f"Выпало {number} ({color}). Победа: +{bet} EUR."
        else:
            user.balance_eur -= bet
            text = f"Выпало {number} ({color}). Проигрыш: -{bet} EUR."
    elif choice.isdigit() and int(choice) == number:
        user.balance_eur += bet * 35
        text = f"Выпало {number}! Точное попадание: +{bet * 35} EUR."
    else:
        user.balance_eur -= bet
        text = f"Выпало {number} ({color}). Проигрыш: -{bet} EUR."

    await session.flush()
    await message.answer(text)