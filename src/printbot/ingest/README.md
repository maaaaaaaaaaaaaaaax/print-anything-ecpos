# ingest

Turns a `Source` into a `Document` of blocks. Depends on `kernel` only.

## Current implementation

`PlainTextConverter` turns a `TextSource` into a `Document` with one paragraph and preserves the
original line breaks and text. It returns a typed `Conversion` value. Conversion errors are
represented by `ConversionError`.

`VoiceConverter` turns a `VoiceSource` into a one-paragraph `Document` through a `Transcriber`
port (`transcribe(path) -> str`). It deletes the audio file afterwards, also on failure, and maps
`TranscriptionError` and blank transcripts to `ConversionError`. `SourceConverter` dispatches a
`Source` to the plain text or voice converter by kind.

`WhisperCppTranscriber` implements `Transcriber` with two bounded subprocesses: `ffmpeg` converts
the audio to 16 kHz mono wav in a temp dir, then `whisper-cli` (whisper.cpp) prints the text
(`-nt`, `-l`, `-t`). Settings come from `WhisperCppSettings` (binaries, model path, language,
threads, timeout, stdout size cap). Timeouts and oversized output kill the process; start failures
and non-zero exits raise `TranscriptionError`. Non-speech tags such as `[BLANK_AUDIO]` are removed.

## Planned

A converter protocol and registry, content-type detection, and converters for markdown, code files,
URLs, images, PDFs, Office files, and a receipt fallback. Heavy tools will run through a bounded
`ProcessRunner` port.
