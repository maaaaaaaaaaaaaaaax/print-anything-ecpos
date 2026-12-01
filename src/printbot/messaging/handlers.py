from dataclasses import dataclass
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message, Update

from printbot.jobs import JobService

MAX_VOICE_BYTES = 10_000_000


@dataclass(frozen=True)
class VoiceSettings:
    directory: Path
    max_seconds: int


async def start(message: Message) -> None:
    await message.answer("Printbot is ready.")


async def submit_text(message: Message, update: Update, service: JobService) -> None:
    if message.text is None or not message.text.strip():
        return
    job = await service.submit(
        chat_id=message.chat.id,
        telegram_update_id=update.update_id,
        text=message.text,
    )
    if job is not None:
        await message.answer("Queued for printing.")


async def submit_voice(
    message: Message,
    update: Update,
    service: JobService,
    bot: Bot,
    settings: VoiceSettings,
) -> None:
    voice = message.voice
    if voice is None:
        return
    if voice.duration > settings.max_seconds:
        await message.answer(f"Voice message is too long (max {settings.max_seconds} seconds).")
        return
    if voice.file_size is not None and voice.file_size > MAX_VOICE_BYTES:
        await message.answer("Voice message is too large.")
        return
    path = settings.directory / f"{update.update_id}.ogg"
    downloaded = not path.exists()
    if downloaded:
        settings.directory.mkdir(parents=True, exist_ok=True)
        try:
            await bot.download(voice, destination=path)
        except Exception:
            path.unlink(missing_ok=True)
            raise
    job = await service.submit_voice(
        chat_id=message.chat.id,
        telegram_update_id=update.update_id,
        path=str(path),
    )
    if job is None:
        if downloaded:
            path.unlink(missing_ok=True)
        return
    await message.answer("Queued for printing.")


def create_router(service: JobService, voice_settings: VoiceSettings) -> Router:
    router = Router()
    router.message.register(start, CommandStart())

    async def handle_text(message: Message, event_update: Update) -> None:
        await submit_text(message, event_update, service)

    async def handle_voice(message: Message, event_update: Update, bot: Bot) -> None:
        await submit_voice(
            message,
            event_update,
            service,
            bot,
            voice_settings,
        )

    router.message.register(handle_text, F.text)
    router.message.register(handle_voice, F.voice)
    return router
