#!/usr/bin/env bash
set -euo pipefail

WHISPER_DIR="${WHISPER_DIR:-$HOME/whisper.cpp}"
WHISPER_MODEL="${WHISPER_MODEL:-tiny-q5_1}"
MODEL_FILE="$WHISPER_DIR/models/ggml-$WHISPER_MODEL.bin"

sudo apt-get update
sudo apt-get install -y build-essential cmake git ffmpeg

if [ -d "$WHISPER_DIR/.git" ]; then
    git -C "$WHISPER_DIR" pull --ff-only
else
    git clone --depth 1 https://github.com/ggml-org/whisper.cpp "$WHISPER_DIR"
fi

cmake -S "$WHISPER_DIR" -B "$WHISPER_DIR/build" -DCMAKE_BUILD_TYPE=Release
cmake --build "$WHISPER_DIR/build" -j "$(nproc)" --config Release
sudo install -m 0755 "$WHISPER_DIR/build/bin/whisper-cli" /usr/local/bin/whisper-cli

if [ ! -f "$MODEL_FILE" ]; then
    "$WHISPER_DIR/models/download-ggml-model.sh" "$WHISPER_MODEL"
fi

whisper-cli -m "$MODEL_FILE" -f "$WHISPER_DIR/samples/jfk.wav" -nt -l en

echo
echo "Add to .env:"
echo "WHISPER_MODEL_PATH=$MODEL_FILE"
