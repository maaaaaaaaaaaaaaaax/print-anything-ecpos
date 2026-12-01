from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from aiogram.types import Chat, Message, Update, User, Voice

from printbot.messaging import VoiceSettings, start, submit_text, submit_voice


def message(text: str) -> Message:
    user = User(id=42, is_bot=False, first_name="Test")
    chat = Chat(id=42, type="private")
    return Message(
        message_id=1,
        date=datetime.now(UTC),
        chat=chat,
        from_user=user,
        text=text,
    )


async def test_start_acknowledges_message(monkeypatch) -> None:
    telegram_message = message("/start")
    answer = AsyncMock()
    monkeypatch.setattr(Message, "answer", answer)

    await start(telegram_message)

    answer.assert_awaited_once_with("Printbot is ready.")


async def test_text_message_is_queued(monkeypatch) -> None:
    telegram_message = message("hello")
    answer = AsyncMock()
    service = AsyncMock()
    service.submit.return_value = object()
    update = Update(update_id=7, message=telegram_message)
    monkeypatch.setattr(Message, "answer", answer)

    await submit_text(telegram_message, update, service)

    service.submit.assert_awaited_once_with(
        chat_id=42,
        telegram_update_id=7,
        text="hello",
    )
    answer.assert_awaited_once_with("Queued for printing.")


async def test_duplicate_text_update_is_not_acknowledged_again(monkeypatch) -> None:
    telegram_message = message("hello")
    answer = AsyncMock()
    service = AsyncMock()
    service.submit.return_value = None
    update = Update(update_id=7, message=telegram_message)
    monkeypatch.setattr(Message, "answer", answer)

    await submit_text(telegram_message, update, service)

    answer.assert_not_awaited()


def voice_message(duration: int, file_size: int | None = 1000) -> Message:
    return Message(
        message_id=1,
        date=datetime.now(UTC),
        chat=Chat(id=42, type="private"),
        from_user=User(id=42, is_bot=False, first_name="Test"),
        voice=Voice(
            file_id="f",
            file_unique_id="u",
            duration=duration,
            file_size=file_size,
        ),
    )


async def test_voice_message_is_downloaded_and_queued(monkeypatch, tmp_path: Path) -> None:
    telegram_message = voice_message(10)
    answer = AsyncMock()
    service = AsyncMock()
    service.submit_voice.return_value = object()
    bot = AsyncMock()
    monkeypatch.setattr(Message, "answer", answer)

    await submit_voice(
        telegram_message,
        Update(update_id=7, message=telegram_message),
        service,
        bot,
        VoiceSettings(tmp_path / "voice", 60),
    )

    path = tmp_path / "voice" / "7.ogg"
    bot.download.assert_awaited_once_with(telegram_message.voice, destination=path)
    service.submit_voice.assert_awaited_once_with(chat_id=42, telegram_update_id=7, path=str(path))
    answer.assert_awaited_once_with("Queued for printing.")


@pytest.mark.parametrize(("duration", "size"), [(61, 1000), (10, 20_000_000)])
async def test_over_limit_voice_message_is_rejected(
    monkeypatch, tmp_path: Path, duration: int, size: int
) -> None:
    telegram_message = voice_message(duration, size)
    answer = AsyncMock()
    service = AsyncMock()
    bot = AsyncMock()
    monkeypatch.setattr(Message, "answer", answer)

    await submit_voice(
        telegram_message,
        Update(update_id=7, message=telegram_message),
        service,
        bot,
        VoiceSettings(tmp_path, 60),
    )

    bot.download.assert_not_awaited()
    service.submit_voice.assert_not_awaited()
    answer.assert_awaited_once()
    assert "too" in str(answer.await_args)


async def test_duplicate_voice_update_is_not_downloaded_or_acknowledged(
    monkeypatch, tmp_path: Path
) -> None:
    telegram_message = voice_message(10)
    answer = AsyncMock()
    service = AsyncMock()
    service.submit_voice.return_value = None
    bot = AsyncMock()
    (tmp_path / "7.ogg").write_bytes(b"audio")
    monkeypatch.setattr(Message, "answer", answer)

    await submit_voice(
        telegram_message,
        Update(update_id=7, message=telegram_message),
        service,
        bot,
        VoiceSettings(tmp_path, 60),
    )

    bot.download.assert_not_awaited()
    answer.assert_not_awaited()


async def test_duplicate_voice_update_after_cleanup_removes_new_download(
    monkeypatch, tmp_path: Path
) -> None:
    telegram_message = voice_message(10)
    service = AsyncMock()
    service.submit_voice.return_value = None
    bot = AsyncMock()

    async def download(voice: Voice, destination: Path) -> None:
        destination.write_bytes(b"audio")

    bot.download.side_effect = download
    monkeypatch.setattr(Message, "answer", AsyncMock())

    await submit_voice(
        telegram_message,
        Update(update_id=7, message=telegram_message),
        service,
        bot,
        VoiceSettings(tmp_path, 60),
    )

    assert not (tmp_path / "7.ogg").exists()


async def test_failed_voice_download_leaves_no_partial_file(monkeypatch, tmp_path: Path) -> None:
    telegram_message = voice_message(10)
    service = AsyncMock()
    bot = AsyncMock()

    async def download(voice: Voice, destination: Path) -> None:
        destination.write_bytes(b"par")
        raise RuntimeError("network")

    bot.download.side_effect = download
    monkeypatch.setattr(Message, "answer", AsyncMock())

    with pytest.raises(RuntimeError):
        await submit_voice(
            telegram_message,
            Update(update_id=7, message=telegram_message),
            service,
            bot,
            VoiceSettings(tmp_path, 60),
        )

    assert not (tmp_path / "7.ogg").exists()
    service.submit_voice.assert_not_awaited()
