# deploy

Planned files for the Raspberry Pi 5:

- `printbot.service`: systemd unit, `Restart=always`, `EnvironmentFile` for secrets, `MemoryMax` as a backstop
- `99-printer.rules`: udev rule giving the service user access to the printer, `04b8:0202` for the TM-T88IV
- `install.md`: OS packages (tesseract with eng and deu, poppler-utils, LibreOffice, libmagic1) and the update flow

## Voice messages: Raspberry Pi setup

Voice messages are transcribed on the Pi with [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
and `ffmpeg`. Audio never leaves the device. The default model is the smallest multilingual one,
`ggml-tiny-q5_1.bin`, which handles English and German.

1. Run the helper from the repository root on the Pi (64-bit Raspberry Pi OS, user with sudo):

   ```sh
   bash deploy/install-whisper.sh
   ```

   It installs `build-essential`, `cmake`, `git`, and `ffmpeg`, builds whisper.cpp in
   `~/whisper.cpp`, installs `whisper-cli` to `/usr/local/bin`, downloads the tiny model, and
   transcribes a sample clip as a smoke test. It is safe to re-run.

2. Add the printed model path to `.env`, using an absolute path:

   ```sh
   WHISPER_MODEL_PATH=/home/pi/whisper.cpp/models/ggml-tiny-q5_1.bin
   VOICE_LANGUAGE=de
   ```

3. Restart the bot and send a voice message. The transcript is printed as plain text.

Settings (all optional, see `.env.example`): `WHISPER_BINARY`, `WHISPER_MODEL_PATH`,
`FFMPEG_BINARY`, `VOICE_LANGUAGE` (`auto`, `en`, `de`), `VOICE_MAX_SECONDS` (default 60),
`VOICE_TIMEOUT_SECONDS` (default 300).

### Language

`auto` detects the language per message. The tiny model misdetects short clips more often, so set
`VOICE_LANGUAGE=de` or `en` if you mostly speak one language.

### Better accuracy

Switch to a larger model for better German accuracy at the cost of speed:

```sh
WHISPER_MODEL=base-q5_1 bash deploy/install-whisper.sh
```

Then point `WHISPER_MODEL_PATH` at `ggml-base-q5_1.bin` (or `ggml-small-q5_1.bin`) and restart.
Larger models are slower; if jobs fail with a timeout, raise `VOICE_TIMEOUT_SECONDS` or lower
`VOICE_MAX_SECONDS`. Speed on the Pi 5 has not been measured yet: time a clip with
`time whisper-cli -m <model> -f <clip.wav> -nt` and compare it with the clip length.

### Updating

Re-run `bash deploy/install-whisper.sh`. It pulls whisper.cpp, rebuilds, and reinstalls the binary.

### Troubleshooting

- Job fails with a missing binary: check `which whisper-cli ffmpeg`, or set `WHISPER_BINARY` and
  `FFMPEG_BINARY` to absolute paths (needed when the service runs with a reduced `PATH`).
- Job fails with a missing model: `WHISPER_MODEL_PATH` must be absolute or relative to the
  bot's working directory.
- Job fails as empty: the clip was silent or only noise.
- Job fails with a timeout: use a smaller model or raise `VOICE_TIMEOUT_SECONDS`.
- Voice message rejected: it is longer than `VOICE_MAX_SECONDS` or larger than 10 MB.
