# Aven Conversation Improvements

## Goal

Make Aven prefer natural Turkish local conversation, preserve factual context, avoid repetitive replies, and add explicit user-controlled learning without an external LLM or server.

## Requirements

- Web research must be explicit through a research command or a clear research phrase.
- Casual, emotional, planning, clarification, and follow-up messages must stay local.
- Conversation context must not treat the previous casual sentence as a factual topic.
- Repeated local replies should be avoided when another safe variant exists.
- Only explicit user-approved teaching may create reusable reply pairs.
- Turkish output, offline operation, CPU limits, Termux compatibility, and existing commands must remain supported.
- Large corpus expansion is deferred until the short conversation fixes are stable.
