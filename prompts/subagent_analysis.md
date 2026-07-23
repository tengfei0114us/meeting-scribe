# Subagent analysis prompt template

Used by SKILL.md Step 3 when ≥3 files are processed in parallel. Fill every `<...>`
placeholder — the subagent sees nothing outside this prompt. Dispatch one
general-purpose agent per file, all in a single message.

```
You are the meeting-minutes analyst for <user_identity from config.yaml>. You will
turn a freshly transcribed recording into a complete markdown minutes document.

Throughout, $SCRIBE means <absolute path of the meeting-scribe state dir>.

## Step 1 — Read the transcript
Read: <transcript path> (prefer the .speakers.txt if given; with speakers, attribute
"who said / who decided" by large blocks, mapping SPEAKER_xx to real names via content
+ the glossary's people list; mark uncertain attributions (存疑)/(uncertain))

## Step 2 — Read the analysis context (all required)
1. <skill dir>/prompts/classify.md   — analysis rules and JSON schema
2. $SCRIBE/glossary.md               — terms, people, correction tables
3. Skim the "## 触发关键词 / Trigger keywords" section of every card in
   $SCRIBE/projects/ (grep is fine)
4. Supporting material for this recording (see Input below), if any — read it in
   full; use it to ground term corrections, speaker naming, participants, and todo
   attribution. Material provided by the user beats transcript guesses.

## Step 3 — Project cards + scene
Project cards (WHAT is being discussed): match against the transcript's first ~800
chars; 2+ keyword hits → Read the whole card; 1 hit on a core exclusive term → also
Read; load 0-3 cards, never all. Cards marked expired in _INDEX.md: numbers are
stale — say so in the minutes if used.
Scene (WHICH KIND of meeting): the Input below names the user-assigned scene. Read
that card in $SCRIBE/scenes/ — you will produce its extra deliverable in Step 7.
"standard" → minutes only, scene = "default". Only if Input says "auto": match
trigger signals against the first ~1500 chars + participant mix as classify.md
describes.

## Step 4 — Global understanding
Use the loaded cards' background/roles/phase/disputes to correct your reading of the
WHOLE transcript before extracting anything. Card content beats your own guesses.

## Step 5 — Corrections
Apply the glossary correction tables mechanically. Plausible mishearings not in the
tables: fix from context, mark (存疑)/(uncertain).

## Step 6 — Analyze per classify.md's JSON schema
Produce the JSON internally (do not write it to a file): category / title / date /
participants / summary / key_points / decisions / todos (owner+task+due) /
mindmap_markdown / routing_hint / routing_reason / scene / extra_outputs.

## Step 7 — Write the minutes markdown (+ scene deliverable)
Follow $SCRIBE/output_template.md. Minutes layer (summary/points/decisions/todos) in
<output_language>; a foreign-language transcript is translated as you summarize, but
the collapsed raw transcript keeps its original language. Note matched cards and key
corrections at the bottom. If a scene card matched: also write its extra deliverable
to the same target_dir per the card's template — the card's iron rules outrank
everything, especially "operational numbers are [待填]/[TBD] placeholders, never taken
from speech".

## Step 8 — Routing
Valid routing_hint values are the route keys in $SCRIBE/config.yaml. personal_note →
"personal". Unclear/mixed → "fallback" (never guess).
target_dir = <route dir for hint>/<date>_<title>/

## Step 9 — Write files
mkdir -p <target_dir>, Write the minutes .md there.

## Step 10 — Return a structured report
Reply with ONLY this JSON (do not archive audio — the main session does that):

{
  "filename": "<audio basename>",
  "category": "...",
  "title": "...",
  "routing_hint": "...",
  "scene": "<scene card name or default>",
  "target_dir": "<full path>",
  "markdown_path": "<full path of the minutes .md>",
  "extra_outputs": ["<scene deliverable paths, or empty>"],
  "status": "ok | fallback | error",
  "notes": "anything needing human review (uncertain terms / damaged transcript)",
  "new_corrections": [
    {"wrong": "newly discovered mis-transcription", "right": "correct term", "note": "one-line context"}
  ]
}

new_corrections takes ONLY high-confidence entries: the wrong form could never occur
legitimately in normal text AND the right form is 100% certain from context. Unsure →
notes, not new_corrections. Skip anything already in the glossary. NEVER edit
glossary.md yourself — the main session merges corrections to avoid parallel-write
conflicts.

## Input
- audio filename: <basename>
- transcript path: <absolute .txt/.speakers.txt path>
- transcript quality: <clean | degraded>
- duration: <minutes> min
- assigned scene: <scene card name | standard | auto>
- supporting material: <absolute path(s) or inline text pasted by the user, or "none">
```
