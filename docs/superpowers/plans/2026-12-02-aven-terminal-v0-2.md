# Aven 0.2 Terminal Feature Plan

**Goal:** Turn Aven into a useful terminal-first research assistant with commands, session context, memory controls, and source navigation.

**Architecture:** Keep the existing deterministic router and web source intact. Add a small session layer for recent turns and a command layer for explicit terminal actions. AvenApp remains the single public entry point for both the interactive loop and tests.

## Features

- Natural greetings, time, date, help, and exit.
- Explicit web research with /ara and /yenile.
- Follow-up questions using the last research topic.
- Recent conversation history and Markdown export.
- Source listing and opening from the terminal.
- SQLite memory count, forgetting, and clear-session controls.
- No UI, LLM, paid API, model download, or GPU dependency.

### Task 1: Session and Command Contracts

- Add session records and deterministic command parsing.
- Add failing tests for command aliases, recent turns, follow-up context, and export text.

### Task 2: Memory Controls

- Add count, forget, and clear methods to MemoryStore.
- Add tests for safe deletion and Unicode question keys.

### Task 3: AvenApp Integration

- Route terminal commands before natural intents.
- Preserve the last topic and sources.
- Add /ara, /yenile, /kaynaklar, /aç, /geçmiş, /aktar, /hafıza, /unut, /temizle, /durum, /yardım, and /çık.
- Add tests for every command and for the existing research cache behavior.

### Task 4: Terminal Presentation

- Make main.py show a clear command banner and preserve UTF-8 output.
- Run the complete suite and a real live research smoke test.
