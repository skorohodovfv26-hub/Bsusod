"""Сид базовых ролей чата."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.role import Role

DEFAULT_ROLES = [
    (100, "Верховное руководство"),
    (80, "Специальная Администрация"),
    (60, "Главный Администратор"),
    (40, "Заместитель Главного Администратора"),
    (20, "Куратор Администрации"),
    (0, "Пользователь"),
]


async def seed_roles(session: AsyncSession) -> None:
    """Создать базовые роли, если их ещё нет."""
    result = await session.execute(select(Role))
    existing = {r.priority for r in result.scalars().all()}

    for priority, name in DEFAULT_ROLES:
        if priority not in existing:
            session.add(Role(priority=priority, name=name))

    await session.flush()