#!/usr/bin/env python3
"""Speaker diarization (pyannote): <audio> -> <audio>.diar.json

Usage:
  diarize.py <audio> [--speakers N]   # pass N when the speaker count is known — steadier results

Runs inside the optional .venv-diar environment (pyannote.audio + torch).
Reads the Hugging Face token from ~/.config/pyannote/token.
"""
import sys, os, json
os.environ.setdefault('HF_HUB_OFFLINE', '1')  # models are pre-cached; offline load avoids flaky proxies

def main():
    if len(sys.argv) < 2:
        sys.exit("usage: diarize.py <audio> [--speakers N]")
    audio = sys.argv[1]
    if not os.path.exists(audio):
        sys.exit("file not found: " + audio)
    num_spk = None
    if '--speakers' in sys.argv:
        num_spk = int(sys.argv[sys.argv.index('--speakers') + 1])

    tok_f = os.path.expanduser('~/.config/pyannote/token')
    if not os.path.exists(tok_f):
        sys.exit("missing Hugging Face token file: " + tok_f)
    token = open(tok_f).read().strip()

    import torch
    from pyannote.audio import Pipeline
    pipe = Pipeline.from_pretrained("pyannote/speaker-diarization-community-1", token=token)
    if pipe is None:
        sys.exit("Pipeline load failed: make sure you accepted the terms for ALL THREE gated repos "
                 "(speaker-diarization-3.1, segmentation-3.0, speaker-diarization-community-1) — "
                 "missing segmentation-3.0 is the classic silent 401")

    if torch.backends.mps.is_available():
        try:
            pipe.to(torch.device("mps"))
        except Exception:
            pass  # fall back to CPU when an op lacks MPS support

    kw = {'num_speakers': num_spk} if num_spk else {}
    dia = pipe(audio, **kw)
    # pyannote 4.x returns DiarizeOutput — take the exclusive diarization (one speaker
    # per instant); older versions return an Annotation directly.
    ann = getattr(dia, 'exclusive_speaker_diarization', None) or getattr(dia, 'speaker_diarization', None) or dia
    segs = [{"start": round(t.start, 2), "end": round(t.end, 2), "speaker": spk}
            for t, _, spk in ann.itertracks(yield_label=True)]
    out = audio + '.diar.json'
    json.dump(segs, open(out, 'w'), ensure_ascii=False, indent=2)
    spks = sorted(set(s['speaker'] for s in segs))
    print(f"{len(segs)} segments, {len(spks)} speakers: {spks} -> {out}")

if __name__ == '__main__':
    main()
