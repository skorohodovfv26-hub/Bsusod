"""Сервис браков."""

from __future__ import annotations

from sqlalchemy import or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.marriage import Marriage


async def get_active_marriage(
    session: AsyncSession,
    user_id: int,
) -> Marriage | None:
    """Активный брак пользователя (в любой роли)."""
    stmt = select(Marriage).where(
        Marriage.active.is_(True),
        or_(Marriage.user_id == user_id, Marriage.partner_id == user_id),
    )
    result = await session.execute(stmt)
    return result.scalars().first()


async def propose_marriage(
    session: AsyncSession,
    user_id: int,
    partner_id: int,
) -> tuple[bool, str]:
    """Заключить брак. Оба свободны, не сам с собой."""
    if user_id == partner_id:
        return False, "нельзя жениться на себе"

    if await get_active_marriage(session, user_id) is not None:
        return False, "вы уже в браке"
    if await get_active_marriage(session, partner_id) is not None:
        return False, "партнёр уже в браке"

    marriage = Marriage(user_id=user_id, partner_id=partner_id, active=True)
    session.add(marriage)
    await session.flush()
    return True, "брак заключён"


async def divorce(
    session: AsyncSession,
    user_id: int,
) -> tuple[bool, str]:
    """Расторгнуть активный брак пользователя."""
    marriage = await get_active_marriage(session, user_id)
    if marriage is None:
        return False, "вы не в браке"

    marriage.active = False
    await session.flush()
    return True, "брак расторгнут"