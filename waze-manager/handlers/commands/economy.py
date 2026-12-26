"""Хендлеры экономических команд."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from services import economy_service
from utils.args import parse_user_id


@register("bonus")
async def cmd_bonus(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Ежедневный бонус."""
    ok = await economy_service.claim_bonus(session, message.from_id)
    if not ok:
        await message.answer("Бонус уже получен или кулдаун 24 часа.")
        return
    await message.answer("Бонус получен: +500 EUR и +500 USD.")


@register("balance")
async def cmd_balance(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Показать баланс."""
    user = await economy_service.get_user(session, message.from_id)
    if user is None:
        await message.answer("Пользователь не найден.")
        return
    await message.answer(
        f"Баланс: {user.balance_eur} EUR, {user.balance_usd} USD."
    )


@register("transfer")
async def cmd_transfer(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Перевод средств: transfer <ID> <сумма> <eur/usd>."""
    if len(args) < 3:
        await message.answer("Формат: transfer <ID> <сумма> <eur/usd>.")
        return

    target = parse_user_id(args[0])
    if target is None or not args[1].isdigit():
        await message.answer("Неверный ID или сумма.")
        return

    amount = int(args[1])
    currency = args[2].lower()
    ok = await economy_service.transfer(
        session, message.from_id, target, amount, currency
    )
    if not ok:
        await message.answer("Перевод не выполнен.")
        return
    await message.answer(
        f"Переведено {amount} {currency.upper()} пользователю @id{target}."
    )


@register("exchange")
async def cmd_exchange(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Обмен валют: exchange <сумма> <eur/usd> <в eur/usd>."""
    if len(args) < 3 or not args[0].isdigit():
        await message.answer("Формат: exchange <сумма> <eur/usd> <в eur/usd>.")
        return

    amount = int(args[0])
    from_cur = args[1].lower()
    to_cur = args[2].lower()
    result = await economy_service.exchange(
        session, message.from_id, amount, from_cur, to_cur
    )
    if result is None:
        await message.answer("Обмен не выполнен.")
        return
    await message.answer(
        f"Обменяно {amount} {from_cur.upper()} -> {int(result)} {to_cur.upper()}."
    )


@register("top")
async def cmd_top(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Топ по балансу."""
    top = await economy_service.get_top(session)
    if not top:
        await message.answer("Топ пуст.")
        return
    lines = ["Топ по балансу:"]
    for i, (user, total) in enumerate(top, start=1):
        lines.append(f"{i}. @id{user.user_id} - {int(total)} EUR")
    await message.answer("\n".join(lines))