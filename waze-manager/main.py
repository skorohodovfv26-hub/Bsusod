"""Точка входа: запуск бота, Long Poll, инициализация БД и сидов."""

from __future__ import annotations

import asyncio

from vkbottle import Bot

from config.settings import settings
from db.engine import init_db, session_factory
from handlers.events import register_handlers
from handlers.messages import register_message_handlers
from seeds.commands import seed_commands
from seeds.countries import seed_countries
from seeds.roles import seed_roles
from utils.logger import get_logger, setup_logging

logger = get_logger(__name__)


async def run_seeds() -> None:
    """Прогнать все сиды при старте."""
    async with session_factory() as session:
        await seed_roles(session)
        await seed_commands(session)
        await seed_countries(session)
        await session.commit()


async def main() -> None:
    """Инициализация и запуск Long Poll."""
    setup_logging()
    logger.info("Запуск VK Chat Manager")

    await init_db()
    await run_seeds()

    bot = Bot(token=settings.vk_token)
    register_handlers(bot)
    register_message_handlers(bot)

    logger.info("Бот запущен, слушаем Long Poll")
    await bot.run_polling()


if __name__ == "__main__":
    asyncio.run(main())