"""Хендлеры команд объединений (unity и g*)."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession
from vkbottle.bot import Message

from handlers.commands.registry import register
from services import role_service, unity_service
from utils.args import parse_user_id


async def _require_unity(
    session: AsyncSession,
    message: Message,
) -> int | None:
    """Вернуть id объединения текущего чата или None."""
    unity = await unity_service.get_unity_for_chat(session, message.peer_id)
    if unity is None:
        await message.answer("Этот чат не входит в объединение.")
        return None
    return unity.id


@register("unity")
async def cmd_unity(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Свои объединения."""
    unities = await unity_service.list_owned_unities(session, message.from_id)
    if not unities:
        await message.answer("У вас нет объединений.")
        return
    lines = ["Ваши объединения:"]
    for u in unities:
        lines.append(f"- {u.name}")
    await message.answer("\n".join(lines))


@register("unites")
async def cmd_unites(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Все объединения."""
    unities = await unity_service.list_unities(session)
    if not unities:
        await message.answer("Объединений нет.")
        return
    lines = ["Все объединения:"]
    for u in unities:
        lines.append(f"- {u.name} (владелец @id{u.owner_id})")
    await message.answer("\n".join(lines))


@register("createunity")
async def cmd_createunity(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Создать объединение."""
    name = " ".join(args).strip()
    if not name:
        await message.answer("Укажите название.")
        return
    ok, reason = await unity_service.create_unity(session, name, message.from_id)
    await message.answer(reason)


@register("deleteunity")
async def cmd_deleteunity(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Удалить объединение."""
    name = " ".join(args).strip()
    if not name:
        await message.answer("Укажите название.")
        return
    ok, reason = await unity_service.delete_unity(session, name, message.from_id)
    await message.answer(reason)


@register("addunity")
async def cmd_addunity(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Добавить текущий чат в объединение."""
    name = " ".join(args).strip()
    if not name:
        await message.answer("Укажите название объединения.")
        return
    ok, reason = await unity_service.add_chat(
        session, name, message.peer_id, message.from_id
    )
    await message.answer(reason)


@register("removeunity")
async def cmd_removeunity(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Убрать текущий чат из объединения."""
    name = " ".join(args).strip()
    if not name:
        await message.answer("Укажите название объединения.")
        return
    ok, reason = await unity_service.remove_chat(
        session, name, message.peer_id, message.from_id
    )
    await message.answer(reason)


@register("editunity")
async def cmd_editunity(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Заглушка редактирования объединения."""
    await message.answer("Редактирование объединений пока не реализовано.")


@register("gkick")
async def cmd_gkick(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Кик во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gban")
async def cmd_gban(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Бан во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gunban")
async def cmd_gunban(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Разбан во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gmute")
async def cmd_gmute(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Мут во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gunmute")
async def cmd_gunmute(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Размут во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gwarn")
async def cmd_gwarn(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Варн во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gunwarn")
async def cmd_gunwarn(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снятие варна во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gzov")
async def cmd_gzov(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Упомянуть всех в объединении."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("grole")
async def cmd_grole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Роль во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gremoverole")
async def cmd_gremoverole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Снять роль во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("ghelper")
async def cmd_ghelper(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Хелпер во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gmoder")
async def cmd_gmoder(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Модер во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gadmin")
async def cmd_gadmin(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Админ во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gowner")
async def cmd_gowner(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Владелец во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gsnick")
async def cmd_gsnick(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Ник во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("grnick")
async def cmd_grnick(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Удалить ник во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gnewrole")
async def cmd_gnewrole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Новая роль во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")


@register("gdelrole")
async def cmd_gdelrole(session: AsyncSession, message: Message, args: list[str]) -> None:
    """Удалить роль во всех чатах объединения."""
    unity_id = await _require_unity(session, message)
    if unity_id is None:
        return
    await message.answer("Глобальные действия объединения в разработке.")