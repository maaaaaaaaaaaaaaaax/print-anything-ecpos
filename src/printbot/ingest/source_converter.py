from printbot.ingest.plain_text import Conversion, PlainTextConverter
from printbot.ingest.voice import VoiceConverter
from printbot.kernel import Source, TextSource


class SourceConverter:
    def __init__(self, text: PlainTextConverter, voice: VoiceConverter) -> None:
        self._text = text
        self._voice = voice

    async def convert(self, source: Source) -> Conversion:
        if isinstance(source, TextSource):
            return await self._text.convert(source)
        return await self._voice.convert(source)
