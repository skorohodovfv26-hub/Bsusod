"""Сид стран по умолчанию."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.country import Country

DEFAULT_COUNTRIES = [
    "Россия",
    "США",
    "Германия",
    "Франция",
    "Италия",
    "Испания",
    "Япония",
    "Китай",
    "Бразилия",
    "Канада",
    "Австралия",
    "Индия",
    "Мексика",
    "Турция",
    "Польша",
    "Швеция",
    "Норвегия",
    "Финляндия",
    "Швейцария",
    "Нидерланды",
    "Бельгия",
    "Австрия",
    "Греция",
    "Португалия",
    "Чехия",
    "Венгрия",
    "Румыния",
    "Болгария",
    "Украина",
    "Казахстан",
]


async def seed_countries(session: AsyncSession) -> None:
    """Создать страны по умолчанию, если их нет."""
    result = await session.execute(select(Country.name))
    existing = {row[0].lower() for row in result.all()}

    for name in DEFAULT_COUNTRIES:
        if name.lower() not in existing:
            session.add(Country(name=name))

    await session.flush()