import pytest
from pydantic import TypeAdapter, ValidationError

from printbot.kernel import Source, TextSource, VoiceSource

source_adapter: TypeAdapter[Source] = TypeAdapter(Source)


def test_source_parses_text_and_voice_by_kind() -> None:
    assert source_adapter.validate_json('{"kind": "text", "text": "hi"}') == TextSource(text="hi")
    assert source_adapter.validate_json('{"kind": "voice", "path": "/a.ogg"}') == VoiceSource(
        path="/a.ogg"
    )


def test_source_requires_kind() -> None:
    with pytest.raises(ValidationError):
        source_adapter.validate_json('{"text": "hi"}')


def test_voice_source_rejects_empty_path() -> None:
    with pytest.raises(ValidationError):
        VoiceSource(path="")
