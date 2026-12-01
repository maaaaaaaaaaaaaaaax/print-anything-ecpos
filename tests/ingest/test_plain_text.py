import pytest

from printbot.ingest import ConversionError, PlainTextConverter
from printbot.kernel import Document, Paragraph, Run, TextSource, VoiceSource


async def test_plain_text_conversion_preserves_text_in_one_paragraph() -> None:
    conversion = await PlainTextConverter().convert(TextSource(text="hello\nworld"))

    assert conversion.document == Document(blocks=(Paragraph(runs=(Run(text="hello\nworld"),)),))
    assert len(conversion.document.blocks) == 1


async def test_plain_text_conversion_rejects_voice_source() -> None:
    with pytest.raises(ConversionError):
        await PlainTextConverter().convert(VoiceSource(path="a.ogg"))
