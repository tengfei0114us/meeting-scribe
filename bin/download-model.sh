#!/usr/bin/env bash
set -euo pipefail

# Download a ggml whisper model into $MEETING_SCRIBE_HOME/models/.
#
# Usage: download-model.sh [model] [--mirror]
#   model:    large-v3-turbo (default, ~1.6GB — best speed/quality for minutes)
#             large-v3 (~3.1GB, max accuracy) | medium | small | base
#   --mirror: fetch via hf-mirror.com instead of huggingface.co
#             (use this on mainland-China networks)
#
# Resumable: re-run the same command after a dropped connection and curl
# continues where it left off (-C -). Flaky proxied HF downloads are normal;
# loop-until-done beats fancy accelerators.

MODEL_NAME="large-v3-turbo"
HOST="huggingface.co"
for arg in "$@"; do
  case "$arg" in
    --mirror) HOST="hf-mirror.com" ;;
    *) MODEL_NAME="$arg" ;;
  esac
done

SCRIBE_HOME="${MEETING_SCRIBE_HOME:-$HOME/.meeting-scribe}"
DEST_DIR="$SCRIBE_HOME/models"
FILE="ggml-${MODEL_NAME}.bin"
URL="https://${HOST}/ggerganov/whisper.cpp/resolve/main/${FILE}"

mkdir -p "$DEST_DIR"
echo "downloading $FILE from $HOST ..." >&2
curl -L --fail -C - -o "$DEST_DIR/$FILE" "$URL"

BYTES="$(stat -f %z "$DEST_DIR/$FILE" 2>/dev/null || stat -c %s "$DEST_DIR/$FILE")"
if [[ "$BYTES" -lt 100000000 ]]; then
  echo "downloaded file is suspiciously small (${BYTES}B) — likely an error page, deleting" >&2
  rm -f "$DEST_DIR/$FILE"
  exit 1
fi
echo "OK: $DEST_DIR/$FILE (${BYTES} bytes)"
