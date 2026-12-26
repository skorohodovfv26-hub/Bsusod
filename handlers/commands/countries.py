"""Хендлеры команд стран."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from config.settings import settings
from handlers.commands.registry import register
from models.country import CountryRole
from services import bot_admin_service, country_service
from utils.args import parse_user_id


async def _is_staff_80(session: AsyncSession, user_id: int) -> bool:
    """Проверка: владелец бота или должность бота 80+."""
    if user_id == settings.owner_id:
        return True
    level = await bot_admin_service.get_bot_role(session, user_id)
    return level is not None and level >= 80


@register("citizenship")
async def cmd_citizenship(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Вступить в страну."""
    name = " ".join(args).strip()
    if not name:
        await message.answer("Укажите название страны.")
        return
    ok, reason = await country_service.join_country(session, message.from_id, name)
    await message.answer(reason)


@register("leavecountry")
async def cmd_leavecountry(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Покинуть страну."""
    ok, reason = await country_service.leave_country(session, message.from_id)
    await message.answer(reason)


@register("country")
async def cmd_country(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Информация о стране."""
    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None:
        await message.answer("Вы не состоите в стране.")
        return

    country = await country_service.get_country_by_id(session, role.country_id)
    if country is None:
        await message.answer("Страна не найдена.")
        return

    residents = await country_service.count_residents(session, country.id)
    lines = [
        f"Страна: {country.name}",
        f"Президент: @id{country.president_id}" if country.president_id else "Президент: нет",
        f"Жителей: {residents}",
        f"Ваша роль: {role.role}",
    ]
    if role.minister_type:
        lines.append(f"Министерство: {role.minister_type}")
    await message.answer("\n".join(lines))


@register("countries")
async def cmd_countries(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Список стран."""
    countries = await country_service.list_countries(session)
    if not countries:
        await message.answer("Стран нет.")
        return
    lines = ["Страны:"]
    for c in countries:
        lines.append(f"- {c.name}")
    await message.answer("\n".join(lines))


@register("president")
async def cmd_president(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Президент страны пользователя."""
    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None:
        await message.answer("Вы не состоите в стране.")
        return
    country = await country_service.get_country_by_id(session, role.country_id)
    if country is None or country.president_id is None:
        await message.answer("Президента нет.")
        return
    await message.answer(f"Президент {country.name}: @id{country.president_id}")


@register("ministers")
async def cmd_ministers(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Министры страны пользователя."""
    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None:
        await message.answer("Вы не состоите в стране.")
        return

    result = await session.execute(
        select(CountryRole).where(
            CountryRole.country_id == role.country_id,
            CountryRole.role == "minister",
        )
    )
    ministers = result.scalars().all()
    if not ministers:
        await message.answer("Министров нет.")
        return
    lines = ["Министры:"]
    for m in ministers:
        lines.append(f"- @id{m.user_id}: {m.minister_type or 'без типа'}")
    await message.answer("\n".join(lines))


@register("appoint")
async def cmd_appoint(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Назначить вице/министра (президент)."""
    if len(args) < 2:
        await message.answer("Формат: appoint <ID> <вице/министр> [тип].")
        return

    target = parse_user_id(args[0])
    if target is None:
        await message.answer("Неверный ID.")
        return

    position = args[1].lower()
    if position not in ("vice", "minister"):
        await message.answer("Должность: vice или minister.")
        return

    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None or role.role != "president":
        await message.answer("Только президент может назначать.")
        return

    minister_type = args[2].lower() if len(args) > 2 else None
    ok, reason = await country_service.appoint_position(
        session, role.country_id, target, position, minister_type, message.from_id
    )
    await message.answer(reason)


@register("dismiss")
async def cmd_dismiss(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять должность (президент)."""
    if not args:
        await message.answer("Укажите ID.")
        return
    target = parse_user_id(args[0])
    if target is None:
        await message.answer("Неверный ID.")
        return

    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None or role.role != "president":
        await message.answer("Только президент может снимать должности.")
        return

    ok, reason = await country_service.dismiss_position(
        session, role.country_id, target
    )
    await message.answer(reason)


@register("candidate")
async def cmd_candidate(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Самовыдвижение кандидатом."""
    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None:
        await message.answer("Вы не состоите в стране.")
        return
    ok, reason = await country_service.nominate(
        session, role.country_id, message.from_id
    )
    await message.answer(reason)


@register("vote")
async def cmd_vote(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Голосовать за кандидата."""
    if not args:
        await message.answer("Укажите ID кандидата.")
        return
    target = parse_user_id(args[0])
    if target is None:
        await message.answer("Неверный ID.")
        return

    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None:
        await message.answer("Вы не состоите в стране.")
        return
    ok, reason = await country_service.vote(
        session, role.country_id, message.from_id, target
    )
    await message.answer(reason)


@register("election")
async def cmd_election(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Показать активные выборы."""
    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None:
        await message.answer("Вы не состоите в стране.")
        return

    election = await country_service.get_active_election(
        session, role.country_id
    )
    if election is None:
        await message.answer("Активных выборов нет.")
        return

    candidates = await country_service.list_candidates(session, election.id)
    lines = [
        f"Выборы до {election.ends_at:%Y-%m-%d %H:%M} UTC.",
        "Кандидаты: " + (", ".join(f"@id{c.user_id}" for c in candidates) or "нет"),
    ]
    await message.answer("\n".join(lines))


@register("electionstart")
async def cmd_electionstart(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Запустить выборы (стафф 80+)."""
    if not await _is_staff_80(session, message.from_id):
        await message.answer("Требуется должность бота 80+.")
        return

    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None:
        await message.answer("Вы не состоите в стране.")
        return
    ok, reason = await country_service.start_election(
        session, role.country_id, message.from_id
    )
    await message.answer(reason)


@register("electionstop")
async def cmd_electionstop(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Закрыть выборы (стафф 80+)."""
    if not await _is_staff_80(session, message.from_id):
        await message.answer("Требуется должность бота 80+.")
        return

    role = await country_service.get_user_country_role(session, message.from_id)
    if role is None:
        await message.answer("Вы не состоите в стране.")
        return
    ok, reason = await country_service.stop_election(session, role.country_id)
    await message.answer(reason)