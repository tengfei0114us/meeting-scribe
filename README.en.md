# meeting-scribe

**Your AI meeting scribe: recordings → context-aware minutes, locally**

English | [中文](README.md)

> Turn a pile of unlistened recordings into speaker-attributed, structured meeting
> minutes with todos — confirmed with you, auto-filed by project, drafted for
> delivery — and it **gets more accurate the more you use it**. An agent skill that
> transcribes 100% locally via whisper.cpp; works with Claude Code, Codex, or any
> AI coding assistant that can follow a SKILL.md.

Drop a recording from your computer or phone into an inbox folder — or just say
"**I have a new recording**" and let it find the file itself. Your assistant will:
transcribe locally (with hallucination detection and rescue) → diarize speakers → check with you
what kind of meeting each one was and whether you have an agenda or prior notes to
feed it → analyze through your glossary and project cards → produce minutes /
decisions / todos / a mind map plus scene-specific deliverables → bring you its
uncertain words for a one-shot batch confirmation (each confirmation permanently
improves your glossary) → archive by project → and ask whether to deliver: email
becomes a draft in your drafts folder, chat gets a ≤10-line plain-text digest. A
three-hour meeting costs you the record button and one click on Send.

No dedicated AI recorder gadget needed: **your phone and laptop are the recording
end**; transcription stays on your machine, intelligence lives in your own AI
assistant.

## Why not just another transcription tool

Transcription tools stop at audio → text. This skill tackles the three harder stages:

1. **Understanding** — a two-layer context system (project cards + scene cards) lets
   the AI confirm *which project this is about* and *what kind of meeting it was*
   before analyzing; you can also feed it the agenda, attendee list, or previous
   minutes. It knows "selling leads" isn't "selling goods", and that "a Costco-style
   membership" in a negotiation is an analogy, not a signed term.
2. **A correction flywheel** — the AI surfaces every word it's unsure about; you
   confirm or fix once; the entry joins your personal glossary, which is auto-compiled
   into whisper's initial prompt. AI discovers, you decide — so no wrong rule ever
   pollutes the glossary, and next time whisper hears the term right the first time.
3. **Reliability** — every defensive rule in the pipeline comes from a real incident
   (see [Battle scars](#battle-scars)).

## Features

- **Fully local transcription**: whisper.cpp with deliberate power/speed tuning
  (P-cores only, sleep-proof, output validation); audio never leaves your machine —
  the analysis layer runs in your own AI assistant's session
- **"I have a new recording" just works**: three-layer discovery — inbox dirs →
  Voice Memos library → Spotlight whole-disk recent-audio search (finds audio someone
  sent you over chat, too); after processing it offers to adopt that folder into your
  inbox config, so the setup grows out of real usage
- **Three-stage hallucination rescue**: loop detection → whisperX (VAD) →
  slice-and-retranscribe for big files → dedup-degrade as a last resort
- **Speaker diarization** (optional module): local pyannote, graceful degradation on
  any failure; real names confirmed once, auto-mapped afterwards
- **Four built-in meeting scenes** — sales call / team weekly / BD & negotiation /
  personal thinking — each with its own extra deliverable (client follow-up card /
  weekly-report draft / negotiation brief / idea notes); you approve the scene per
  recording in one word, or add your own scene cards
- **Uncertain-term review loop**: everything the AI wasn't sure about — words,
  numbers, speaker names — comes to you as one numbered list; confirmed entries go
  straight into your glossary
- **One step short of sent**: email drafts land in your drafts folder or a pre-filled
  compose window (**never auto-sent**); chat channels get a ≤10-line plain-text digest
- **Apple Voice Memos as a source** (optional): iPhone recordings flow in via iCloud;
  the library is treated as strictly read-only
- **Cloud-sync-safe**: local scratch dir, byte-count verification, independent
  re-checks — OneDrive/iCloud/Dropbox sync jitter can't corrupt a batch
- **Parallel at scale**: ≥3 files fan out to concurrent subagents (assistants
  without subagent support fall back to sequential processing)

## Three touchpoints, everything else autonomous

| Pause | What you're asked | Fast path |
|---|---|---|
| Before analysis | Scene per recording (suggestions given) + any agenda/notes to feed in | "all as suggested" |
| Before archiving | Batch-confirm uncertain words / speaker names | auto-skipped when none |
| After archiving | Deliver? Email draft or chat digest | "no" |

Say "fully automatic" and all three are skipped. The touchpoints aren't overhead —
they're the intake valves of the flywheel: scene confirmations calibrate the trigger
rules, term confirmations feed the glossary.

## Quick start

Requires macOS + an AI coding assistant that can execute agent skills (Claude Code,
Codex, …) + Homebrew.

```bash
brew install whisper-cpp ffmpeg
# Claude Code users: cloning into the skills dir makes it auto-discoverable
git clone https://github.com/tengfei0114us/meeting-scribe.git ~/.claude/skills/meeting-scribe
# Other assistants: clone anywhere and point your agent at SKILL.md (or reference it from AGENTS.md)
~/.claude/skills/meeting-scribe/bin/download-model.sh large-v3-turbo   # ~1.6GB; add --mirror in mainland China
```

Open your AI assistant and say: **"process my recordings"**.

First run triggers an interview-style setup — where recordings arrive, who you are,
where minutes should be filed, who you work with — and generates everything under
`~/.meeting-scribe/`.

**Mechanism/state separation**: this repo contains only mechanism (scripts + prompt
templates). All private content — config, glossary, cards, logs — lives in
`~/.meeting-scribe/`, so `git pull` never conflicts and your business context can
never leak into a fork.

## How recordings get in (phones included)

| Recorded where | Path into the pipeline |
|---|---|
| On the Mac (QuickTime / meeting apps / anything) | Drop into an inbox dir, or just say "I have a new recording" (Spotlight, whole disk, last 48h) |
| iPhone Voice Memos | **Zero-touch**: iCloud sync lands it in the Mac's Voice Memos library; back at the computer, say "process my recordings" |
| Android / other recorder apps | Sync the app's folder via Dropbox/Syncthing and point an inbox dir at it; or transfer the file over and say "I have a new recording" |
| Sent to you over chat/email | "I have a new recording" — the Spotlight layer finds chat apps' saved audio |

**Honest boundary**: this skill runs on a computer — transcription needs local
whisper compute and a full filesystem, so a phone-side AI app cannot execute this
pipeline today. The phone's role is the recording end; the computer is the
processing end. iPhone Voice Memos + iCloud is currently the smoothest phone path.

## Optional modules

**Speaker diarization** — create `~/.meeting-scribe/.venv-diar` with python 3.11,
`pip install pyannote.audio torch`, accept the terms of ALL THREE gated Hugging Face
repos (`pyannote/speaker-diarization-community-1`, `speaker-diarization-3.1`,
`segmentation-3.0` — missing one causes a cryptic 401), put your HF token in
`~/.config/pyannote/token`. Honest capability note: long solo passages attribute
well; rapid crosstalk blurs, and the speaker count is occasionally off by one —
uncertain attributions go through the review loop instead of being guessed.

**whisperX rescue** — `~/.meeting-scribe/.venv-whisperx` with `pip install whisperx`.
Optional: without it the rescue ladder skips straight to slice-and-retranscribe.

**Voice Memos source** — enable during setup and grant your AI assistant's desktop
app Full Disk Access. The skill only ever copies out of the library; deletion stays
yours, in the app.

## Delivery (optional, after archiving)

- **Email**: recipients + subject collected, then a DRAFT is created — via an email
  tool you've already set up in your session, or a pre-filled macOS Mail.app compose
  window. The skill never sends and never touches your email credentials; the Send
  click is yours.
- **Chat digest**: for WeChat/Feishu/Slack — plain text, no markdown syntax, single
  line breaks, ≤10 lines: one-line conclusion, 3-5 key points, todos with owners.
  Copy-paste ready.

## Battle scars

This pipeline ran for four months on hundreds of real meeting recordings before being
open-sourced. Every rule earned its place:

- **The laptop-heater incident** → always transcribe through `bin/transcribe.sh`,
  never hand-rolled whisper-cli: 18 saturated threads bought zero extra quality
- **The cloud-sync swap incident** → two different recordings produced byte-identical
  transcript openings (sync jitter + tmp cleaning silently swapped files). Hence:
  local scratch dir, byte-count checks after every copy, full stop on any
  "file exists, then doesn't" signal
- **Loop hallucination** → far-field audio makes whisper repeat one sentence hundreds
  of times; a max-consecutive-repeat check after every run catches it
- **whisperX SIGKILL** → on 1h+ files its memory peak gets killed by the OS — after
  truncating the output file it was supposed to fix. Big files go straight to slicing
- **Deterministic decoding** → re-running the same file with the same settings
  reproduces the identical hallucination byte-for-byte; slicing resets the decoder
  per segment
- **Voice Memos gotchas** → scan `.qta` too; never open the DB with `immutable=1`
  (newest rows live in the WAL); `ZDATE` is a Core Data timestamp (+978307200)

## Honest limits

- Chinese meeting WER ~10-15% (worse far-field) — exactly why the flywheel and the
  "numbers are `[TBD]` placeholders" iron rule exist
- Local diarization is at the open-source ceiling, not magic
- Transcription is local; the analysis layer runs in your AI assistant session under
  your environment's data policies
- macOS-first (Voice Memos / caffeinate / P-core detection / Mail.app drafts); the
  core pipeline runs on Linux with those gracefully degraded

## License

MIT © [Tengfei Cai](https://github.com/tengfei0114us)
