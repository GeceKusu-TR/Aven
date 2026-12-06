# Aven Conversation Improvements Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make Aven’s Turkish conversations local-first, context-aware, less repetitive, and explicitly teachable without an external model.

**Architecture:** Keep routing, dialogue, session state, local generation, and incremental learning as separate layers. First change routing and dialogue behavior with small deterministic rules, then add context/repetition safeguards, and finally expand explicit learning and the corpus. Web research remains an opt-in path.

**Tech Stack:** Python 3.10+, SQLite, pytest, Termux-compatible standard-library code.

**Spec:** `docs/superpowers/specs/aven-conversation-improvements.md`

## Global Constraints

- No external LLM, cloud API, model download, or server is required.
- Web research is explicit; everyday conversation stays local.
- Turkish output and existing Termux commands remain supported.
- Every behavior change follows a failing test first.
- The corpus expansion is the final phase after short fixes are stable.

## Review Focus

- Unknown emotional or planning sentences must not trigger web requests.
- Follow-up phrases must retain a factual topic but ignore casual filler as a topic.
- A short conversation must not cycle through the same reply when variants exist.
- Explicitly taught replies must survive restart without learning Aven’s own generated answers.
- Empty, Turkish-diacritic, and mixed-language inputs must remain safe and bounded.

---

### Task 1: Local-First Routing

**Files:**
- Modify: `aven/cli.py`
- Test: `tests/test_cli_commands.py`

**Interfaces:**
- Consumes the existing `route_message()` result.
- Produces local generated replies for `RouteKind.UNKNOWN` unless research was explicit.

- [ ] Write failing tests proving unknown emotional/planning input does not call `source.search()`.
- [ ] Run the focused tests and confirm they fail because unknown input currently calls `_research()`.
- [ ] Route unknown input to `_local_research_fallback()` and keep `RouteKind.RESEARCH` unchanged.
- [ ] Run focused and full tests.
- [ ] Commit `fix: keep unknown conversation local`

### Task 2: Missing Everyday Intents

**Files:**
- Modify: `aven/dialogue.py`
- Test: `tests/test_dialogue.py`, `tests/test_cli_commands.py`

**Interfaces:**
- Adds deterministic local replies for affection, planning, clarification, and frustration.

- [ ] Add failing behavior tests for each intent.
- [ ] Implement short Turkish response variants with existing profile rendering.
- [ ] Verify no web call and no source attribution for these intents.
- [ ] Commit `feat: expand local conversation intents`

### Task 3: Topic Context State

**Files:**
- Modify: `aven/session.py`, `aven/dialogue.py`, `aven/cli.py`
- Test: `tests/test_cli_commands.py`, `tests/test_session.py`

**Interfaces:**
- Add a factual-topic field distinct from the last user message.
- Preserve the topic across a follow-up and clear it with `/temizle`.

- [ ] Write failing tests for casual filler followed by a factual follow-up.
- [ ] Implement topic updates only after research or explicit topic selection.
- [ ] Verify restart and clear behavior.
- [ ] Commit `fix: preserve factual conversation context`

### Task 4: Reply Repetition Guard

**Files:**
- Modify: `aven/dialogue.py`, `aven/local_generation.py`
- Test: `tests/test_dialogue.py`, `tests/test_local_generation.py`

**Interfaces:**
- Exclude recent assistant replies from deterministic candidate selection when alternatives exist.

- [ ] Add failing tests for consecutive repeated replies.
- [ ] Implement bounded recent-reply filtering without unbounded memory.
- [ ] Verify deterministic behavior remains stable across restarts.
- [ ] Commit `feat: avoid repeated local replies`

### Task 5: Explicit Teaching

**Files:**
- Modify: `aven/commands.py`, `aven/cli.py`, `aven/incremental_learning.py`
- Test: `tests/test_cli_commands.py`, `tests/test_incremental_learning.py`

**Interfaces:**
- Add an explicit teaching command that stores only user-provided pairs as `source='training'`.
- Keep generated conversation observations out of reusable exact replies.

- [ ] Write failing tests for teaching, restart persistence, and malformed input.
- [ ] Implement the command and safe persistence path.
- [ ] Verify generated responses are not promoted automatically.
- [ ] Commit `feat: add explicit local teaching`

### Task 6: Corpus Expansion and Aven 5.1 Preparation

**Files:**
- Modify: `scripts/build_dialogue_corpus.py`, `data/turkish_dialogue_corpus.json`, `README.md`
- Test: `tests/test_corpus.py`, `tests/test_trainer.py`

**Interfaces:**
- Add examples for the new intents while preserving existing records and append-only training checkpoints.

- [x] Define target counts and new Turkish seed groups.
- [x] Add failing corpus-count and intent-coverage tests.
- [x] Generate the expanded corpus and train it locally.
- [ ] Run the full suite and Android smoke test last.
- [ ] Commit `feat: expand Aven conversation corpus`
