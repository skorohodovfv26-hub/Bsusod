"""Обработчики событий VK: добавление в чат, приветствие, активация."""

from __future__ import annotations

from vkbottle import Bot
from vkbottle.bot import MessageEvent

from db.engine import session_factory
from services import chat_manager, role_service
from utils.logger import get_logger

logger = get_logger(__name__)


async def handle_chat_invite(event: MessageEvent) -> None:
    """Бота добавили в беседу: регистрируем чат и шлём приветствие."""
    peer_id = event.peer_id
    group_id = abs(event.group_id) if event.group_id else 0

    async with session_factory() as session:
        chat = await chat_manager.get_or_create_chat(
            session, peer_id, group_id, title=None
        )
        welcome = chat.welcome_text
        await session.commit()

    text = welcome or "Бот добавлен в беседу. Напишите /start для активации."
    try:
        await event.ctx_api.messages.send(
            peer_id=peer_id,
            message=text,
            random_id=0,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning("handle_chat_invite send failed: %s", exc)


def register_handlers(bot: Bot) -> None:
    """Зарегистрировать обработчики событий."""
    bot.on.message_event("chat_invite_user")(handle_chat_invite)
    bot.on.message_event("chat_invite_user_by_link")(handle_chat_invite)