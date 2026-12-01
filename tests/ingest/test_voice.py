from pathlib import Path

import pytest

from printbot.ingest import (
    ConversionError,
    PlainTextConverter,
    SourceConverter,
    TranscriptionError,
    VoiceConverter,
)
from printbot.kernel import Document, Paragraph, Run, TextSource, VoiceSource


class FakeTranscriber:
    def __init__(self, transcript: str = "", error: TranscriptionError | None = None) -> None:
        self._transcript = transcript
        self._error = error
        self.paths: list[Path] = []

    async def transcribe(self, path: Path) -> str:
        self.paths.append(path)
        if self._error is not None:
            raise self._error
        return self._transcript


def voice_file(tmp_path: Path) -> Path:
    path = tmp_path / "note.ogg"
    path.write_bytes(b"audio")
    return path


async def test_voice_conversion_returns_one_paragraph_and_deletes_audio(tmp_path: Path) -> None:
    path = voice_file(tmp_path)
    transcriber = FakeTranscriber(" hello world \n")

    conversion = await VoiceConverter(transcriber).convert(VoiceSource(path=str(path)))

    assert conversion.document == Document(blocks=(Paragraph(runs=(Run(text="hello world"),)),))
    assert transcriber.paths == [path]
    assert not path.exists()


async def test_voice_conversion_deletes_audio_on_failure(tmp_path: Path) -> None:
    path = voice_file(tmp_path)
    converter = VoiceConverter(FakeTranscriber(error=TranscriptionError("boom")))

    with pytest.raises(ConversionError, match="boom"):
        await converter.convert(VoiceSource(path=str(path)))

    assert not path.exists()


async def test_blank_transcript_is_a_conversion_error(tmp_path: Path) -> None:
    path = voice_file(tmp_path)

    with pytest.raises(ConversionError):
        await VoiceConverter(FakeTranscriber("  \n")).convert(VoiceSource(path=str(path)))

    assert not path.exists()


async def test_source_converter_dispatches_by_kind(tmp_path: Path) -> None:
    converter = SourceConverter(PlainTextConverter(), VoiceConverter(FakeTranscriber("spoken")))

    text = await converter.convert(TextSource(text="typed"))
    voice = await converter.convert(VoiceSource(path=str(voice_file(tmp_path))))

    assert text.document == Document(blocks=(Paragraph(runs=(Run(text="typed"),)),))
    assert voice.document == Document(blocks=(Paragraph(runs=(Run(text="spoken"),)),))
