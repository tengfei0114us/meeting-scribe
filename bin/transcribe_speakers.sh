#!/usr/bin/env bash
# Transcribe + speaker diarization + merge, for multi-speaker recordings.
#   Usage: transcribe_speakers.sh <audio> [lang] [num_speakers]
#   Output: <basename>.srt / .txt (whisper) + <basename>.speakers.txt (with speakers);
#           stdout is the path downstream analysis should read.
# Diarization is an OPTIONAL module: if the .venv-diar environment is missing or any
# step fails, this degrades to plain transcription without interrupting the pipeline.
# Optional <basename>.namemap.json ({"SPEAKER_00":"Real Name",...}) maps labels to names.
set -uo pipefail

if [[ $# -lt 1 ]]; then
  echo "usage: $0 <audio> [lang] [num_speakers]" >&2
  exit 2
fi

AUDIO="$1"
LANG_CODE="${2:-zh}"
NUMSPK="${3:-}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SCRIBE_HOME="${MEETING_SCRIBE_HOME:-$HOME/.meeting-scribe}"
VENV="$SCRIBE_HOME/.venv-diar/bin/python"
DIR="$(dirname "$AUDIO")"
BASE="$(basename "${AUDIO%.*}")"
SRT="$DIR/$BASE.srt"

# 1. whisper.cpp transcription → BASE.srt / BASE.txt
"$SCRIPT_DIR/transcribe.sh" "$AUDIO" "$LANG_CODE" >&2 || { echo "transcription failed" >&2; exit 1; }

# 2-4. diarization (only if the venv exists; any failure degrades, never blocks minutes)
if [ -x "$VENV" ] && [ -f "$SRT" ]; then
  TMP="$(mktemp -d)"; WAV="$TMP/d.wav"
  if ffmpeg -y -loglevel error -i "$AUDIO" -ar 16000 -ac 1 "$WAV" 2>/dev/null; then
    SPKARG=""; [ -n "$NUMSPK" ] && SPKARG="--speakers $NUMSPK"
    # shellcheck disable=SC2086  # SPKARG is intentionally word-split
    if HF_HUB_OFFLINE=1 "$VENV" "$SCRIPT_DIR/diarize.py" "$WAV" $SPKARG >&2; then
      NAMEMAP="$DIR/$BASE.namemap.json"; MAP=""; [ -f "$NAMEMAP" ] && MAP="$NAMEMAP"
      # shellcheck disable=SC2086
      python3 "$SCRIPT_DIR/merge_speakers.py" "$SRT" "$WAV.diar.json" $MAP >&2 \
        || echo "[diar] merge failed, falling back to plain transcript" >&2
    else
      echo "[diar] diarization failed, falling back to plain transcript (minutes unaffected)" >&2
    fi
  fi
  rm -rf "$TMP"
fi

# Prefer the speaker-attributed transcript; fall back to plain text.
if [ -f "$DIR/$BASE.speakers.txt" ]; then
  echo "$DIR/$BASE.speakers.txt"
else
  echo "$DIR/$BASE.txt"
fi
