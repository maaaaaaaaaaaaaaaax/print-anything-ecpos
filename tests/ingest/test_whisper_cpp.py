import os
import stat
from pathlib import Path
from typing import Any

import pytest

from printbot.ingest import TranscriptionError, WhisperCppSettings, WhisperCppTranscriber

FAKE_FFMPEG = '#!/bin/sh\nfor last; do :; done\nprintf wav > "$last"\n'


def script(directory: Path, name: str, body: str) -> str:
    path = directory / name
    path.write_text(f"#!/bin/sh\n{body}\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


def transcriber(
    tmp_path: Path, whisper_body: str, ffmpeg_body: str | None = None, **options: Any
) -> WhisperCppTranscriber:
    ffmpeg = tmp_path / "ffmpeg"
    ffmpeg.write_text(FAKE_FFMPEG if ffmpeg_body is None else f"#!/bin/sh\n{ffmpeg_body}\n")
    ffmpeg.chmod(ffmpeg.stat().st_mode | stat.S_IEXEC)
    return WhisperCppTranscriber(
        WhisperCppSettings(
            whisper_binary=script(tmp_path, "whisper-cli", whisper_body),
            model_path=tmp_path / "model.bin",
            ffmpeg_binary=str(ffmpeg),
            **options,
        )
    )


async def test_returns_cleaned_transcript_and_passes_arguments(tmp_path: Path) -> None:
    args_file = tmp_path / "args"
    body = f'echo "$@" > {args_file}\nprintf " Hello\\n [BLANK_AUDIO]\\n  world \\n"'
    result = await transcriber(tmp_path, body, language="de", threads=2).transcribe(
        tmp_path / "in.ogg"
    )
    assert result == "Hello world"
    args = args_file.read_text()
    assert "-nt" in args
    assert "-l de" in args
    assert "-t 2" in args
    assert f"-m {tmp_path / 'model.bin'}" in args


async def test_silence_tag_yields_empty_transcript(tmp_path: Path) -> None:
    result = await transcriber(tmp_path, 'echo " [BLANK_AUDIO]"').transcribe(tmp_path / "in.ogg")
    assert result == ""


async def test_nonzero_exit_raises(tmp_path: Path) -> None:
    with pytest.raises(TranscriptionError, match="exited with code 3"):
        await transcriber(tmp_path, "exit 3").transcribe(tmp_path / "in.ogg")


async def test_ffmpeg_failure_raises(tmp_path: Path) -> None:
    with pytest.raises(TranscriptionError, match="ffmpeg exited with code 1"):
        await transcriber(tmp_path, "echo hi", ffmpeg_body="exit 1").transcribe(tmp_path / "in.ogg")


async def test_missing_binary_raises(tmp_path: Path) -> None:
    missing = WhisperCppTranscriber(
        WhisperCppSettings(whisper_binary=str(tmp_path / "absent"), model_path=tmp_path / "m.bin")
    )
    with pytest.raises(TranscriptionError, match="cannot start"):
        await missing.transcribe(tmp_path / "in.ogg")


async def test_timeout_kills_process(tmp_path: Path) -> None:
    pid_file = tmp_path / "pid"
    body = f"echo $$ > {pid_file}\nexec sleep 30"
    with pytest.raises(TranscriptionError, match="timed out"):
        await transcriber(tmp_path, body, timeout_seconds=0.5).transcribe(tmp_path / "in.ogg")
    pid = int(pid_file.read_text())
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)


async def test_oversized_output_raises(tmp_path: Path) -> None:
    body = "yes x | head -c 5000"
    with pytest.raises(TranscriptionError, match="output exceeds"):
        await transcriber(tmp_path, body, max_output_bytes=100).transcribe(tmp_path / "in.ogg")
