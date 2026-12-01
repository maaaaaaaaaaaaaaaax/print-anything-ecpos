from pathlib import Path
from typing import Protocol

from printbot.ingest.errors import ConversionError, TranscriptionError
from printbot.ingest.plain_text import Conversion
from printbot.kernel import Document, Paragraph, Run, VoiceSource


class Transcriber(Protocol):
    async def transcribe(self, path: Path) -> str: ...


class VoiceConverter:
    def __init__(self, transcriber: Transcriber) -> None:
        self._transcriber = transcriber

    async def convert(self, source: VoiceSource) -> Conversion:
        path = Path(source.path)
        try:
            transcript = (await self._transcriber.transcribe(path)).strip()
        except TranscriptionError as error:
            raise ConversionError(f"transcription failed: {error}") from error
        finally:
            path.unlink(missing_ok=True)
        if not transcript:
            raise ConversionError("voice message contains no speech")
        return Conversion(document=Document(blocks=(Paragraph(runs=(Run(text=transcript),)),)))
