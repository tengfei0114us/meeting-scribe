#!/usr/bin/env python3
"""Regenerate whisper_prompt.txt from glossary.md.

This is the bottom half of the correction flywheel: after adding new terms to the
glossary, run this script so whisper's initial prompt picks them up — otherwise the
glossary only fixes errors AFTER transcription and the transcription layer itself
never improves.

Term sources (exactly two, to stay controllable — correction tables do NOT feed the
prompt, they only serve post-hoc fixing):
  1. the "## Priority terms" section (current high-frequency vocabulary)
  2. key people's names + the "right" column of the name-correction table

whisper.cpp truncates an over-long initial prompt from the FRONT and keeps the tail,
so names go last (they must never be dropped) and over-budget priority terms are
dropped from the front — the priority section orders itself "later = more important".

Usage: python3 gen_whisper_prompt.py [--dry-run]
Honors $MEETING_SCRIBE_HOME (default ~/.meeting-scribe).
"""
import os
import re
import sys
import pathlib

SCRIBE_HOME = pathlib.Path(os.environ.get("MEETING_SCRIBE_HOME", "~/.meeting-scribe")).expanduser()
GLOSSARY = SCRIBE_HOME / "glossary.md"
CONFIG = SCRIBE_HOME / "config.yaml"
OUT = SCRIBE_HOME / "whisper_prompt.txt"

# whisper.cpp caps the initial prompt at 224 tokens. CJK runs ~1-2 chars/token, so
# 720 UTF-8 bytes (~230 CJK chars) is safe; Latin text is ~4 chars/token, safer still.
BYTE_BUDGET = 720

DEFAULT_HEADER = "This recording is an internal work meeting. Key terms:"


def read_header() -> str:
    """context_hint from config.yaml (naive flat-YAML parse — one string key)."""
    if CONFIG.exists():
        m = re.search(r'^context_hint:\s*["\']?(.+?)["\']?\s*$', CONFIG.read_text(encoding="utf-8"), re.M)
        if m and m.group(1).strip():
            return m.group(1).strip()
    return DEFAULT_HEADER


def clean_term(raw: str) -> list[str]:
    """A cell may hold 'A / B' or 'A (B)' — split and de-noise."""
    raw = re.sub(r"\*\*", "", raw).strip()
    out = []
    for t in re.split(r"\s*/\s*", raw):
        t = re.sub(r"[（(].*?[)）]", "", t).strip()
        # drop empties, pure punctuation, and long descriptive phrases
        if t and len(t) <= 18 and not re.fullmatch(r"[\s、,.－—-]*", t):
            out.append(t)
    return out


def section(text: str, title_re: str) -> str:
    """Content between a '## xxx'/'### xxx' heading and the next same-level heading."""
    m = re.search(rf"^#{{2,3}}\s*{title_re}.*?\n(.*?)(?=^#{{2,3}}\s|\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def correct_column(sec: str) -> list[str]:
    """Second data column ("right" spelling) of a markdown table; skips header/rule rows."""
    header_words = {"right", "should be", "correct", "正确", ""}
    terms = []
    for line in sec.splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) >= 3 and cells[1] and not set(cells[2]) <= {"-", " ", ":"}:
            if cells[2].lower() in header_words:
                continue
            terms.extend(clean_term(cells[2]))
    return terms


def main() -> None:
    if not GLOSSARY.exists():
        sys.exit(f"glossary not found: {GLOSSARY} — run first-time setup or copy "
                 "prompts/glossary.template.md there")
    g = GLOSSARY.read_text(encoding="utf-8")

    priority = []
    sec = section(g, r"(?:Priority terms|prompt 优先词)")
    for line in sec.splitlines():
        line = line.strip().lstrip("-").strip()
        if line.startswith(("#", ">", "|")) or not line:
            continue
        for t in re.split(r"[、,，]\s*", line):
            priority.extend(clean_term(t))

    people = correct_column(section(g, r"(?:Name corrections|人名误识)"))
    for m in re.finditer(r"^-\s*\*\*(.+?)\*\*", section(g, r"(?:Key people|关键协作者)"), re.M):
        people.extend(clean_term(m.group(1)))

    # assemble in ascending importance (whisper.cpp keeps the tail): priority → people
    seen, ordered = set(), []
    for t in priority + people:
        if t not in seen:
            seen.add(t)
            ordered.append(t)

    header = read_header()
    cjk = bool(re.search(r"[一-鿿]", header))
    sep, period = ("、", "。") if cjk else (", ", ".")

    def render(terms: list[str]) -> str:
        return header + " " + sep.join(terms) + period

    # over budget: drop from the front (least important first)
    terms = ordered[:]
    while terms and len(render(terms).encode("utf-8")) > BYTE_BUDGET:
        terms.pop(0)

    prompt = render(terms)
    if "--dry-run" in sys.argv:
        print(f"[dry-run] {len(prompt.encode('utf-8'))}B, {len(terms)}/{len(ordered)} terms")
        print(prompt)
        return

    OUT.write_text(prompt + "\n", encoding="utf-8")
    dropped = len(ordered) - len(terms)
    print(f"whisper_prompt.txt updated: {len(prompt.encode('utf-8'))}B, {len(terms)} terms"
          + (f" ({dropped} low-priority terms dropped for budget)" if dropped else ""))


if __name__ == "__main__":
    main()
