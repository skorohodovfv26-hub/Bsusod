"""Сервис стран: гражданство, должности, выборы."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Sequence

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.country import (
    Country,
    CountryRole,
    Election,
    ElectionCandidate,
    ElectionVote,
)

MAX_RESIDENTS = 700_000
ELECTION_DURATION = timedelta(hours=24)

MINISTER_TYPES = (
    "здравоохранения",
    "образования",
    "обороны",
    "иностранных_дел",
    "финансов",
    "внутренних_дел",
    "юстиции",
)


# ---------- Страны ----------


async def get_country_by_name(session: AsyncSession, name: str) -> Country | None:
    """Найти страну по названию (без учёта регистра)."""
    stmt = select(Country).where(func.lower(Country.name) == name.lower())
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def get_country_by_id(session: AsyncSession, country_id: int) -> Country | None:
    """Найти страну по ID."""
    stmt = select(Country).where(Country.id == country_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_countries(session: AsyncSession) -> Sequence[Country]:
    """Все страны по алфавиту."""
    stmt = select(Country).order_by(Country.name)
    result = await session.execute(stmt)
    return result.scalars().all()


async def create_country(
    session: AsyncSession,
    name: str,
    president_id: int | None = None,
) -> Country:
    """Создать страну. ValueError, если имя занято."""
    if await get_country_by_name(session, name) is not None:
        raise ValueError(f"Страна '{name}' уже существует")
    country = Country(name=name, president_id=president_id)
    session.add(country)
    await session.flush()
    return country


async def delete_country(session: AsyncSession, name: str) -> bool:
    """Удалить страну по названию."""
    country = await get_country_by_name(session, name)
    if country is None:
        return False
    await session.delete(country)
    await session.flush()
    return True


async def count_residents(session: AsyncSession, country_id: int) -> int:
    """Посчитать жителей страны (роль resident)."""
    stmt = select(func.count()).select_from(CountryRole).where(
        CountryRole.country_id == country_id,
        CountryRole.role == "resident",
    )
    result = await session.execute(stmt)
    return int(result.scalar_one())


# ---------- Гражданство и должности ----------


async def get_user_country_role(
    session: AsyncSession,
    user_id: int,
) -> CountryRole | None:
    """Вернуть роль пользователя в стране."""
    stmt = select(CountryRole).where(CountryRole.user_id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def join_country(
    session: AsyncSession,
    user_id: int,
    country_name: str,
) -> tuple[bool, str]:
    """Вступить в страну как житель."""
    if await get_user_country_role(session, user_id) is not None:
        return False, "вы уже состоите в стране"

    country = await get_country_by_name(session, country_name)
    if country is None:
        return False, "страна не найдена"
    if await count_residents(session, country.id) >= MAX_RESIDENTS:
        return False, "страна заполнена"

    session.add(CountryRole(
        country_id=country.id,
        user_id=user_id,
        role="resident",
        appointed_by=None,
        appointed_at=datetime.now(timezone.utc),
    ))
    await session.flush()
    return True, "вы стали жителем"


async def leave_country(session: AsyncSession, user_id: int) -> tuple[bool, str]:
    """Покинуть страну. Уход президента запускает выборы."""
    role = await get_user_country_role(session, user_id)
    if role is None:
        return False, "вы не состоите в стране"

    country = await get_country_by_id(session, role.country_id)
    was_president = role.role == "president"

    await session.delete(role)

    if was_president and country is not None:
        await _clear_country_positions(session, country.id)
        country.president_id = None
        _start_election_internal(session, country.id, started_by=user_id)

    await session.flush()
    return True, "вы покинули страну"


async def _clear_country_positions(session: AsyncSession, country_id: int) -> None:
    """Снять все должности (vice/minister)."""
    stmt = delete(CountryRole).where(
        CountryRole.country_id == country_id,
        CountryRole.role.in_(("vice", "minister")),
    )
    await session.execute(stmt)


async def set_president(
    session: AsyncSession,
    country_name: str,
    user_id: int,
) -> tuple[bool, str]:
    """Назначить президента (стафф-команда)."""
    country = await get_country_by_name(session, country_name)
    if country is None:
        return False, "страна не найдена"
    if country.president_id is not None:
        return False, "в стране уже есть президент"

    existing = await get_user_country_role(session, user_id)
    if existing is not None:
        if existing.country_id != country.id:
            return False, "пользователь уже в другой стране"
        existing.role = "president"
        existing.minister_type = None
        existing.appointed_by = user_id
        existing.appointed_at = datetime.now(timezone.utc)
    else:
        session.add(CountryRole(
            country_id=country.id,
            user_id=user_id,
            role="president",
            appointed_by=user_id,
            appointed_at=datetime.now(timezone.utc),
        ))

    country.president_id = user_id
    await session.flush()
    return True, "президент назначен"


async def appoint_position(
    session: AsyncSession,
    country_id: int,
    user_id: int,
    position: str,
    minister_type: str | None = None,
    appointed_by: int | None = None,
) -> tuple[bool, str]:
    """Назначить вице/министра (делает президент)."""
    if position not in ("vice", "minister"):
        return False, "неизвестная должность"
    if position == "minister" and minister_type not in MINISTER_TYPES:
        return False, "неизвестное министерство"

    target = await get_user_country_role(session, user_id)
    if target is None or target.country_id != country_id:
        return False, "пользователь не житель этой страны"
    if target.role == "president":
        return False, "нельзя назначить президента"

    target.role = position
    target.minister_type = minister_type if position == "minister" else None
    target.appointed_by = appointed_by
    target.appointed_at = datetime.now(timezone.utc)
    await session.flush()
    return True, "назначено"


async def dismiss_position(
    session: AsyncSession,
    country_id: int,
    user_id: int,
) -> tuple[bool, str]:
    """Снять должность - вернуть в resident."""
    target = await get_user_country_role(session, user_id)
    if target is None or target.country_id != country_id:
        return False, "пользователь не в этой стране"
    if target.role == "resident":
        return False, "у пользователя нет должности"
    if target.role == "president":
        return False, "президента нельзя снять - только уход/выборы"

    target.role = "resident"
    target.minister_type = None
    target.appointed_by = None
    target.appointed_at = None
    await session.flush()
    return True, "должность снята"


async def get_minister_counts(
    session: AsyncSession,
    country_id: int,
) -> dict[str, int]:
    """Кол-во занятых министерств по типам."""
    stmt = select(CountryRole.minister_type).where(
        CountryRole.country_id == country_id,
        CountryRole.role == "minister",
    )
    result = await session.execute(stmt)
    counts: dict[str, int] = {}
    for (mtype,) in result.all():
        if mtype is not None:
            counts[mtype] = counts.get(mtype, 0) + 1
    return counts


# ---------- Выборы ----------


def _start_election_internal(
    session: AsyncSession,
    country_id: int,
    started_by: int,
) -> Election:
    """Создать запись выборов без проверок."""
    now = datetime.now(timezone.utc)
    election = Election(
        country_id=country_id,
        started_by=started_by,
        started_at=now,
        ends_at=now + ELECTION_DURATION,
        is_active=True,
    )
    session.add(election)
    return election


async def start_election(
    session: AsyncSession,
    country_id: int,
    started_by: int,
) -> tuple[bool, str]:
    """Запустить выборы."""
    stmt = select(Election).where(
        Election.country_id == country_id,
        Election.is_active.is_(True),
    )
    result = await session.execute(stmt)
    if result.scalar_one_or_none() is not None:
        return False, "выборы уже идут"

    _start_election_internal(session, country_id, started_by)
    await session.flush()
    return True, "выборы запущены"


async def get_active_election(
    session: AsyncSession,
    country_id: int,
) -> Election | None:
    """Активные выборы страны с ленивым закрытием по времени."""
    stmt = select(Election).where(
        Election.country_id == country_id,
        Election.is_active.is_(True),
    )
    result = await session.execute(stmt)
    election = result.scalar_one_or_none()
    if election is None:
        return None

    if datetime.now(timezone.utc) >= election.ends_at:
        await _finish_election(session, election)
        return None
    return election


async def _finish_election(
    session: AsyncSession,
    election: Election,
) -> int | None:
    """Закрыть выборы: победитель -> президент."""
    stmt = (
        select(ElectionVote.candidate_id, func.count().label("votes"))
        .where(ElectionVote.election_id == election.id)
        .group_by(ElectionVote.candidate_id)
        .order_by(func.count().desc())
    )
    result = await session.execute(stmt)
    row = result.first()
    winner_id = int(row[0]) if row else None

    election.is_active = False
    election.winner_id = winner_id

    if winner_id is not None:
        country = await get_country_by_id(session, election.country_id)
        if country is not None:
            await _apply_president(session, country, winner_id)

    await session.flush()
    return winner_id


async def _apply_president(
    session: AsyncSession,
    country: Country,
    user_id: int,
) -> None:
    """Сделать пользователя президентом страны."""
    await _clear_country_positions(session, country.id)
    target = await get_user_country_role(session, user_id)
    now = datetime.now(timezone.utc)
    if target is None:
        session.add(CountryRole(
            country_id=country.id,
            user_id=user_id,
            role="president",
            appointed_by=None,
            appointed_at=now,
        ))
    else:
        target.role = "president"
        target.minister_type = None
        target.appointed_by = None
        target.appointed_at = now
    country.president_id = user_id


async def stop_election(
    session: AsyncSession,
    country_id: int,
) -> tuple[bool, str]:
    """Досрочно закрыть выборы."""
    election = await get_active_election(session, country_id)
    if election is None:
        return False, "активных выборов нет"
    await _finish_election(session, election)
    return True, "выборы закрыты"


async def nominate(
    session: AsyncSession,
    country_id: int,
    user_id: int,
) -> tuple[bool, str]:
    """Самовыдвижение кандидатом."""
    election = await get_active_election(session, country_id)
    if election is None:
        return False, "выборы не идут"

    role = await get_user_country_role(session, user_id)
    if role is None or role.country_id != country_id:
        return False, "вы не житель этой страны"

    existing = await session.execute(
        select(ElectionCandidate).where(
            ElectionCandidate.election_id == election.id,
            ElectionCandidate.user_id == user_id,
        )
    )
    if existing.scalar_one_or_none() is not None:
        return False, "вы уже выдвинуты"

    session.add(ElectionCandidate(
        election_id=election.id,
        user_id=user_id,
    ))
    await session.flush()
    return True, "вы выдвинуты"


async def list_candidates(
    session: AsyncSession,
    election_id: int,
) -> Sequence[ElectionCandidate]:
    """Список кандидатов выборов."""
    stmt = select(ElectionCandidate).where(
        ElectionCandidate.election_id == election_id
    )
    result = await session.execute(stmt)
    return result.scalars().all()


async def vote(
    session: AsyncSession,
    country_id: int,
    voter_id: int,
    candidate_id: int,
) -> tuple[bool, str]:
    """Голосовать за кандидата."""
    election = await get_active_election(session, country_id)
    if election is None:
        return False, "выборы не идут"

    role = await get_user_country_role(session, voter_id)
    if role is None or role.country_id != country_id:
        return False, "вы не житель этой страны"

    cand = await session.execute(
        select(ElectionCandidate).where(
            ElectionCandidate.election_id == election.id,
            ElectionCandidate.user_id == candidate_id,
        )
    )
    if cand.scalar_one_or_none() is None:
        return False, "этот пользователь не кандидат"

    existing = await session.execute(
        select(ElectionVote).where(
            ElectionVote.election_id == election.id,
            ElectionVote.voter_id == voter_id,
        )
    )
    if existing.scalar_one_or_none() is not None:
        return False, "вы уже голосовали"

    session.add(ElectionVote(
        election_id=election.id,
        voter_id=voter_id,
        candidate_id=candidate_id,
    ))
    await session.flush()
    return True, "голос учтён"