#!/usr/bin/env bash
set -euo pipefail

# Usage: transcribe.sh <audio-file> [lang]
#   lang: whisper language code, default zh; use "auto" for mixed-language meetings
# Output: <audio-file>.txt and <audio-file>.srt in the same directory; stdout is the .txt path.
# Requires: whisper-cli (from `brew install whisper-cpp`), ffmpeg, and a ggml model
# under $MEETING_SCRIBE_HOME/models/ (default ~/.meeting-scribe/models/).
#
# The parameter choices below are deliberate power/speed tuning — always call this
# script instead of invoking whisper-cli by hand.

if [[ $# -lt 1 ]]; then
  echo "usage: $0 <audio-file> [lang]" >&2
  exit 2
fi

AUDIO="$1"
LANG_CODE="${2:-zh}"
if [[ ! -f "$AUDIO" ]]; then
  echo "file not found: $AUDIO" >&2
  exit 2
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCRIBE_HOME="${MEETING_SCRIBE_HOME:-$HOME/.meeting-scribe}"
MODEL="${WHISPER_MODEL:-}"

if [[ -z "$MODEL" ]]; then
  # turbo first: ~5x faster than large-v3 with near-identical accuracy for meeting
  # minutes, so the GPU runs flat-out for minutes instead of tens of minutes
  for candidate in ggml-large-v3-turbo.bin ggml-large-v3.bin ggml-medium.bin ggml-small.bin ggml-base.bin; do
    if [[ -f "$SCRIBE_HOME/models/$candidate" ]]; then
      MODEL="$SCRIBE_HOME/models/$candidate"
      break
    fi
  done
fi

if [[ ! -f "${MODEL:-/nonexistent}" ]]; then
  echo "no whisper model found under $SCRIBE_HOME/models/" >&2
  echo "download one with: $SCRIPT_DIR/download-model.sh large-v3-turbo" >&2
  exit 3
fi

if ! command -v whisper-cli >/dev/null 2>&1; then
  echo "whisper-cli not found. install with: brew install whisper-cpp" >&2
  exit 4
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg not found. install with: brew install ffmpeg" >&2
  exit 5
fi

DIR="$(dirname "$AUDIO")"
BASE="$(basename "${AUDIO%.*}")"
TMPDIR="$(mktemp -d)"
trap 'rm -rf "$TMPDIR"' EXIT

# whisper-cli wants 16kHz mono wav; normalize with ffmpeg.
WAV="$TMPDIR/audio.wav"
ffmpeg -y -loglevel error -i "$AUDIO" -ar 16000 -ac 1 -c:a pcm_s16le "$WAV"

# Domain vocabulary as initial prompt — regenerate with gen_whisper_prompt.py
# whenever the glossary changes, or new terms never reach the transcription layer.
PROMPT_FILE="$SCRIBE_HOME/whisper_prompt.txt"
PROMPT_ARGS=()
if [[ -f "$PROMPT_FILE" ]]; then
  PROMPT_CONTENT="$(tr '\n' ' ' < "$PROMPT_FILE")"
  PROMPT_ARGS=(--prompt "$PROMPT_CONTENT")
fi

# P-cores only: with Metal doing the heavy lifting, CPU threads are auxiliary;
# saturating every core (incl. E-cores) just heats the SoC and starves foreground
# apps. On non-Apple hardware the sysctl fails and we fall back to 4 threads.
THREADS="$(sysctl -n hw.perflevel0.physicalcpu 2>/dev/null || echo 4)"

# caffeinate: a sleep mid-transcription corrupts/loses output silently.
CAFF=()
command -v caffeinate >/dev/null 2>&1 && CAFF=(caffeinate -i)

"${CAFF[@]}" whisper-cli \
  -m "$MODEL" \
  -l "$LANG_CODE" \
  -bs 1 \
  -otxt \
  -osrt \
  -of "$DIR/$BASE" \
  -t "$THREADS" \
  "${PROMPT_ARGS[@]}" \
  "$WAV" >&2

# Output validation: a long recording yielding a near-empty transcript means the run
# silently failed (sleep interruption, wrong file, whisper bailout) — fail loudly so
# callers never mistake it for success. Bytes not chars: locale-proof.
TXT="$DIR/$BASE.txt"
if [[ ! -s "$TXT" ]]; then
  echo "transcript missing or empty: $TXT" >&2
  exit 6
fi
DUR="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$WAV" 2>/dev/null | cut -d. -f1)"
BYTES="$(wc -c < "$TXT" | tr -d ' ')"
UNIQ="$(sort -u "$TXT" | grep -c . || true)"
LINES="$(grep -c . "$TXT" || true)"
# Degenerate = near-empty, or almost no distinct lines, or a huge transcript that is
# >90% repeated lines (loop hallucination can emit 10k copies of one sentence — big
# byte count, tiny content). Real speech never repeats one line hundreds of times.
if [[ "${DUR:-0}" -gt 60 ]] && { [[ "$BYTES" -lt 120 || "$UNIQ" -lt 3 ]] || [[ "$LINES" -gt 100 && "$UNIQ" -lt 10 ]]; }; then
  echo "transcript degenerate: ${BYTES}B, ${UNIQ}/${LINES} unique lines for ${DUR}s audio — treating as failure (silence or loop hallucination)" >&2
  exit 6
fi

echo "$TXT"
