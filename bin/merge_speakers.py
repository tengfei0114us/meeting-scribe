#!/usr/bin/env python3
"""Merge whisper SRT + pyannote diar.json -> speaker-attributed transcript.

Usage:
  merge_speakers.py <srt> <diar.json> [name_map.json]

name_map.json is optional and maps anonymous labels to real names:
  {"SPEAKER_00": "Alice", "SPEAKER_01": "Bob"}
Output: <basename>.speakers.txt next to the srt (consecutive lines by the same
speaker are merged into one paragraph).
"""
import sys, os, json, re

def parse_srt(path):
    items = []
    for b in open(path, encoding='utf-8').read().strip().split('\n\n'):
        lines = b.split('\n')
        if len(lines) < 3:
            continue
        m = re.search(r'(\d\d):(\d\d):(\d\d)[,.](\d+)\s*-->\s*(\d\d):(\d\d):(\d\d)[,.](\d+)', lines[1])
        if not m:
            continue
        g = list(map(int, m.groups()))
        start = g[0]*3600 + g[1]*60 + g[2] + g[3]/1000
        end   = g[4]*3600 + g[5]*60 + g[6] + g[7]/1000
        text = ' '.join(lines[2:]).strip()
        if text:
            items.append({'start': start, 'end': end, 'text': text})
    return items

def speaker_at(diar, start, end):
    best, best_ov = None, 0.0
    for d in diar:
        ov = max(0.0, min(end, d['end']) - max(start, d['start']))
        if ov > best_ov:
            best_ov, best = ov, d['speaker']
    return best

def fmt(sec):
    return f"{int(sec//60):02d}:{int(sec%60):02d}"

def main():
    if len(sys.argv) < 3:
        sys.exit("usage: merge_speakers.py <srt> <diar.json> [name_map.json]")
    srt, diarf = sys.argv[1], sys.argv[2]
    namemap = {}
    if len(sys.argv) > 3 and os.path.exists(sys.argv[3]):
        namemap = json.load(open(sys.argv[3]))

    items = parse_srt(srt)
    diar = json.load(open(diarf))

    out_lines, buf, cur_spk, seg_start = [], [], None, 0.0
    def flush(end):
        if buf:
            name = namemap.get(cur_spk, cur_spk)
            out_lines.append(f"[{name} {fmt(seg_start)}-{fmt(end)}] " + ''.join(buf))
    for it in items:
        spk = speaker_at(diar, it['start'], it['end']) or cur_spk or 'SPEAKER_?'
        if spk != cur_spk:
            flush(it['start']); buf, cur_spk, seg_start = [], spk, it['start']
        buf.append(it['text'])
    flush(items[-1]['end'] if items else 0)

    out = os.path.splitext(srt)[0] + '.speakers.txt'
    open(out, 'w', encoding='utf-8').write('\n'.join(out_lines))
    spks = sorted(set(namemap.get(d['speaker'], d['speaker']) for d in diar))
    print(f"{len(out_lines)} speaker turns, speakers: {spks} -> {out}")

if __name__ == '__main__':
    main()
