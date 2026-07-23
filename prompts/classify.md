# Recording Analysis Prompt

You are processing a freshly transcribed recording on behalf of the user described by
`user_identity` in `$MEETING_SCRIBE_HOME/config.yaml` (default `~/.meeting-scribe/config.yaml`).
The transcript comes from whisper.cpp; expect a word error rate of roughly 10-15%,
higher for far-field or noisy recordings.

Throughout this prompt, `$HOME_DIR` means the meeting-scribe state directory
(`$MEETING_SCRIBE_HOME`, default `~/.meeting-scribe`).

## Step 0 — Load project cards (BEFORE classifying)

1. Read `$HOME_DIR/glossary.md` — always required.
2. Skim the `## 触发关键词 / Trigger keywords` section of every card in
   `$HOME_DIR/projects/` (grep is fine).
3. Match against the FIRST ~800 characters of the transcript:
   - 2+ keyword hits → load that card (Read the whole file)
   - a single hit on a core exclusive term (project codename / unique person / unique number) → also load
   - 0 hits → load no cards, classify generically
4. Absorb loaded cards as ground truth — background / roles / current phase / open
   disputes / owner / known traps. **Card content beats your own guesses.**

## Step 0.5 — Scene (user-assigned first, auto-match as fallback)

1. **If a scene was already assigned** (the user chose it in the pipeline's scene
   confirmation) → Read that card in `$HOME_DIR/scenes/` and, in addition to the
   standard minutes, produce the extra deliverable its template defines. `standard`
   → minutes only, scene = "default".
2. **Only when told to auto-match**: skim the `## 触发信号 / Trigger signals` section
   of every card in `$HOME_DIR/scenes/`, match against the FIRST ~1500 characters plus
   the participant mix (scenes describe HOW the meeting runs; project cards describe
   WHAT it is about). Hit → use that card; no hit → standard minutes, scene "default".

## Step 1 — Corrections & global understanding

1. Apply the glossary's correction tables mechanically — replace every match.
2. Using the loaded project cards, re-read the transcript for what is actually going
   on — not a literal translation, but which stage of which project this conversation
   belongs to. (Classic failure: a transcript about "selling leads" misread as
   "selling physical products" because no card was loaded.)
3. Words that look misheard but are not in the tables: fix from context and mark
   `(存疑)` / `(uncertain)` in the minutes.

## Your task

After reading the transcript, output ONE JSON object (no extra prose; a ```json fence
is fine) with these fields:

```json
{
  "category": "meeting | discussion | personal_note",
  "title": "≤30 chars, used for file/folder naming",
  "date": "YYYY-MM-DD — from the transcript first, else the audio filename, else empty",
  "participants": ["..."],
  "summary": "3-5 sentences",
  "key_points": ["point 1", "point 2", "..."],
  "decisions": ["explicit decisions/conclusions reached this time"],
  "todos": [
    {"owner": "person", "task": "concrete action", "due": "YYYY-MM-DD or empty string"}
  ],
  "mindmap_markdown": "# Topic\n## Branch 1\n- leaf\n## Branch 2\n- leaf\n",
  "routing_hint": "one of the route keys in config.yaml (plus personal | fallback)",
  "routing_reason": "one sentence citing the evidence for this routing",
  "scene": "scene card filename (without .md) or default",
  "extra_outputs": ["full paths of scene deliverables, empty array if none"]
}
```

## Category rules

- **personal_note**: single voice, no dialogue, no greetings to a group, no
  back-and-forth. Ideas, opinions, retrospectives, reading notes. → routes to `personal`.
- **meeting**: clearly multi-person with agenda, reporting, or decision moves.
- **discussion**: multi-person but agenda-less — ad-hoc talks, 1-on-1s, phone calls.

## routing_hint rules

In priority order:

1. **personal_note always → `personal`**
2. Transcript clearly names a single client/project matching a route key (see the
   glossary's routing keyword table) → that key
3. Matches a recurring meeting series defined in the glossary/scene cards → that key
4. Multiple clients mixed, or genuinely unclear → `fallback`

**Prefer `fallback` over guessing.** routing_reason must quote or point at the
sentence you based the call on.

## todos extraction rules

- Only explicit actions ("X will do Y", "finish Z by next week") — never turn
  "maybe we should" / "let's consider" musings into todos.
- Unattributed owner → the user's own name (from user_identity), or "unassigned".
- Relative dates ("next Wednesday") → absolute YYYY-MM-DD, anchored on the
  transcript's date field. Honor `timezone_note` in config.yaml if set.

## mindmap_markdown rules

- Exactly one `#` heading — the topic
- `##` for main branches (3-6)
- `-` lists below, max depth 4 (renders directly in markmap)

## Output requirements

- The minutes layer (summary / key_points / decisions / todos / mindmap) is written in
  `output_language` from config.yaml — translate while summarizing if the transcript
  is in another language. Transcripts themselves always keep their original language.
- All fields must exist; use `""` or `[]` when empty.
- title must not contain `/\:*?"<>|` (it becomes a directory name).
