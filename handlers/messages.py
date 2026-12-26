"""Обработка входящих сообщений: сохранение, тишина, автоответы, диспетчер."""

from __future__ import annotations

from datetime import datetime, timezone

from vkbottle.bot import Message

from config.settings import settings
from db.engine import session_factory
from handlers.commands.registry import dispatch_command
from services import (
    bot_admin_service,
    chat_manager,
    command_service,
    moderation_service,
)
from utils.logger import get_logger

logger = get_logger(__name__)


async def _detect_prefix(text: str, chat_prefix: str | None) -> str | None:
    """Определить префикс команды в тексте."""
    candidates: list[str] = []
    if chat_prefix:
        candidates.append(chat_prefix)
    candidates.extend(settings.prefix_list)

    for prefix in candidates:
        if prefix and text.startswith(prefix):
            return prefix
    return None


async def handle_message(message: Message) -> None:
    """Главный обработчик сообщений из бесед."""
    text = message.text or ""
    peer_id = message.peer_id
    from_id = message.from_id

    if from_id <= 0:
        return

    async with session_factory() as session:
        if await bot_admin_service.is_user_bot_banned(session, from_id):
            return
        if await bot_admin_service.is_chat_bot_banned(session, peer_id):
            return

        chat = await chat_manager.get_chat(session, peer_id)
        chat_prefix = chat.prefix if chat else None
        silence = bool(chat and chat.silence_mode)

        await chat_manager.save_message(
            session,
            peer_id=peer_id,
            from_id=from_id,
            text=text,
            attachments=None,
            vk_message_id=message.id,
        )

        prefix = await _detect_prefix(text, chat_prefix)
        if prefix is not None:
            body = text[len(prefix):].strip()
            await dispatch_command(session, message, body)
            await session.commit()
            return

        if silence:
            await session.commit()
            return

        if text:
            auto = await command_service.find_auto_reply(session, text)
            if auto is not None:
                try:
                    await message.answer(auto.response_template)
                except Exception as exc:  # noqa: BLE001
                    logger.warning("auto_reply send failed: %s", exc)
                await session.commit()
                return

        await session.commit()


def register_message_handlers(bot) -> None:
    """Зарегистрировать обработчик сообщений."""
    @bot.on.message()
    async def _on_message(message: Message) -> None:
        try:
            await handle_message(message)
        except Exception as exc:  # noqa: BLE001
            logger.exception("handle_message error: %s", exc)