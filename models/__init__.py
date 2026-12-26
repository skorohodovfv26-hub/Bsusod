"""Модели БД. Импорт регистрирует все таблицы в metadata."""

from models.auto_reply import AutoReply
from models.chat import Chat
from models.chat_member import ChatMember
from models.command import Command
from models.country import (
    Country,
    CountryRole,
    Election,
    ElectionCandidate,
    ElectionVote,
)
from models.marriage import Marriage
from models.message import Message
from models.moderation import Ban, Immunity, Mute, Warn
from models.role import Role
from models.setting import Setting
from models.unity import Unity, UnityChat, UnityMember
from models.user import User

__all__ = [
    "AutoReply",
    "Ban",
    "Chat",
    "ChatMember",
    "Command",
    "Country",
    "CountryRole",
    "Election",
    "ElectionCandidate",
    "ElectionVote",
    "Immunity",
    "Marriage",
    "Message",
    "Mute",
    "Role",
    "Setting",
    "Unity",
    "UnityChat",
    "UnityMember",
    "User",
    "Warn",
]