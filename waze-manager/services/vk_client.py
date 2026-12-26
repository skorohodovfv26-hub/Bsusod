"""Обёртка над VK API: отправка сообщений, кик, бан, инфо о юзерах."""

from __future__ import annotations

from typing import Any

from vkbottle import API

from config.settings import settings
from utils.logger import get_logger

logger = get_logger(__name__)

_api: API | None = None


def get_api() -> API:
    """Вернуть singleton API-клиент vkbottle."""
    global _api
    if _api is None:
        _api = API(token=settings.vk_token)
    return _api


async def send_message(
    peer_id: int,
    text: str,
    attachment: str | None = None,
    disable_mentions: bool = False,
) -> int:
    """Отправить сообщение в чат. Возвращает conversation_message_id."""
    api = get_api()
    params: dict[str, Any] = {
        "peer_id": peer_id,
        "message": text,
        "random_id": 0,
        "disable_mentions": int(disable_mentions),
    }
    if attachment:
        params["attachment"] = attachment

    resp = await api.messages.send(**params)
    return int(resp) if resp is not None else 0


async def delete_message(
    peer_id: int,
    cmid: int,
) -> bool:
    """Удалить сообщение по conversation_message_id."""
    api = get_api()
    try:
        await api.messages.delete(
            peer_id=peer_id,
            cmids=cmid,
            delete_for_all=1,
        )
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("delete_message failed: %s", exc)
        return False


async def kick_user(peer_id: int, user_id: int) -> bool:
    """Исключить пользователя из беседы."""
    api = get_api()
    try:
        await api.messages.removeChatUser(
            chat_id=peer_id - 2_000_000_000,
            user_id=user_id,
        )
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("kick_user failed: %s", exc)
        return False


async def get_user_info(user_id: int) -> dict[str, Any] | None:
    """Получить базовую инфу о пользователе (имя, фамилия, фото)."""
    api = get_api()
    try:
        users = await api.users.get(user_ids=[user_id], fields=["photo_100"])
        if not users:
            return None
        u = users[0]
        return {
            "id": u.id,
            "first_name": u.first_name,
            "last_name": u.last_name,
            "photo": getattr(u, "photo_100", None),
        }
    except Exception as exc:  # noqa: BLE001
        logger.warning("get_user_info failed: %s", exc)
        return None


async def get_chat_info(peer_id: int) -> dict[str, Any] | None:
    """Инфа о беседе (название, участники)."""
    api = get_api()
    try:
        chat_id = peer_id - 2_000_000_000
        resp = await api.messages.getConversationsById(
            peer_ids=[peer_id],
        )
        items = resp.items
        if not items:
            return None
        chat = items[0].chat_settings
        if chat is None:
            return None
        return {
            "title": chat.title,
            "members_count": chat.members_count,
            "chat_id": chat_id,
        }
    except Exception as exc:  # noqa: BLE001
        logger.warning("get_chat_info failed: %s", exc)
        return None