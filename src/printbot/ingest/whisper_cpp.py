import asyncio
import re
import tempfile
from asyncio.subprocess import PIPE, Process
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from printbot.ingest.errors import TranscriptionError

_NON_SPEECH_TAG = re.compile(r"\[[A-Z_ ]+\]")
_READ_CHUNK_BYTES = 4096


@dataclass(frozen=True)
class WhisperCppSettings:
    whisper_binary: str
    model_path: Path
    ffmpeg_binary: str = "ffmpeg"
    language: str = "auto"
    threads: int = 4
    timeout_seconds: float = 300.0
    max_output_bytes: int = 65536


class WhisperCppTranscriber:
    def __init__(self, settings: WhisperCppSettings) -> None:
        self._settings = settings

    async def transcribe(self, path: Path) -> str:
        with tempfile.TemporaryDirectory(prefix="printbot-whisper-") as work_dir:
            wav_path = Path(work_dir) / "audio.wav"
            await self._run(
                [
                    self._settings.ffmpeg_binary,
                    "-nostdin",
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    str(path),
                    "-ar",
                    "16000",
                    "-ac",
                    "1",
                    str(wav_path),
                ]
            )
            output = await self._run(
                [
                    self._settings.whisper_binary,
                    "-m",
                    str(self._settings.model_path),
                    "-f",
                    str(wav_path),
                    "-nt",
                    "-l",
                    self._settings.language,
                    "-t",
                    str(self._settings.threads),
                ]
            )
        return _clean_transcript(output.decode("utf-8", errors="replace"))

    async def _run(self, command: Sequence[str]) -> bytes:
        name = Path(command[0]).name
        try:
            process = await asyncio.create_subprocess_exec(
                *command,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
        except OSError as error:
            raise TranscriptionError(f"cannot start {name}: {error}") from error
        try:
            output = await asyncio.wait_for(
                self._collect(process, name), self._settings.timeout_seconds
            )
        except TimeoutError as error:
            raise TranscriptionError(
                f"{name} timed out after {self._settings.timeout_seconds:g}s"
            ) from error
        finally:
            await _terminate(process)
        if process.returncode != 0:
            raise TranscriptionError(f"{name} exited with code {process.returncode}")
        return output

    async def _collect(self, process: Process, name: str) -> bytes:
        stdout = process.stdout
        assert stdout is not None
        output = bytearray()
        while chunk := await stdout.read(_READ_CHUNK_BYTES):
            output.extend(chunk)
            if len(output) > self._settings.max_output_bytes:
                raise TranscriptionError(
                    f"{name} output exceeds {self._settings.max_output_bytes} bytes"
                )
        await process.wait()
        return bytes(output)


async def _terminate(process: Process) -> None:
    if process.returncode is None:
        process.kill()
    await process.wait()


def _clean_transcript(text: str) -> str:
    without_tags = _NON_SPEECH_TAG.sub(" ", text)
    return " ".join(without_tags.split())
