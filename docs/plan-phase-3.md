# Phase 3: Ollama Streaming — Implementation Plan

**Goal:** Replace placeholder LLM tokens with real Ollama chat streaming. Maintain in-memory session history across turns. Surface the model's thinking as a collapsible section in the UI. Placeholder STT transcript ("What did I ask?") stays until Phase 4.

**Reference:** `SPEC.md:302-308` (Phase 3 scope), `SPEC.md:49-60` (LLM config), `SPEC.md:154-183` (session state + memory strategy), `SPEC.md:260-265` (failure handling).

## Key research findings

- **Ollama `/api/chat`** streams NDJSON (one JSON object per line). Each chunk has `message.thinking` and/or `message.content`. Order: all thinking chunks arrive first as a block, then all content chunks, then `done: true`. No interleaving.
- **`qwen3.5:latest`** is a thinking-capable model that emits reasoning chunks separately by default. Thinking is surfaced in the UI (not disabled).
- **httpx** was previously a dev-only dep; promoted to runtime for the Ollama adapter.
- Session store already had `transcript: list[dict]`, ready to use as chat history. `summary`/`recent_messages` stay for Phase 6.

## What was built

### Backend

- `app/services/ollama.py` — `OllamaService` with `stream_chat(messages)` async generator that POSTs to Ollama `/api/chat`, iterates NDJSON lines, and yields `ChatChunk(content, thinking)` per chunk. Uses `httpx.AsyncClient` with connect/read/write timeouts. Module singleton `ollama`.
- `app/services/turn_manager.py` — rewrote `run_turn` to:
  - Emit placeholder STT transcript (Phase 4 replaces this).
  - Append user message to `session.transcript`.
  - Build `messages = [system_prompt] + session.transcript` and stream from Ollama.
  - Emit `thinking` SSE events for reasoning chunks, `token` SSE events for content chunks.
  - Append assistant message to `session.transcript` after streaming completes.
  - Error handling: `httpx.ConnectError`/`ConnectTimeout` → "Assistant is unavailable. Is Ollama running?"; `HTTPStatusError` → "Assistant returned an error." Both `recoverable: true`.
  - On error, rolls back the appended user message so history has no dangling turn.
- `SYSTEM_PROMPT` constant: "You are Solitar, a helpful voice assistant. Keep responses brief and conversational since they will be spoken aloud."
- `pyproject.toml` — promoted `httpx` from dev deps to runtime deps.

### Frontend

- `types/events.ts` — added `ThinkingEvent` interface.
- `api/conversation.ts` — added `'thinking'` to SSE event types array.
- `hooks/useConversation.ts` — added `thinking?: string` to `Message`. Accumulates `thinkingText` across thinking events and upserts the streaming assistant message early (before any content tokens arrive).
- `App.tsx` — renders a `<details className="thinking">` collapsible section for assistant messages that have thinking text. Open by default while streaming (`open={msg.streaming}`), user can toggle.
- `App.css` — styled the thinking section with muted color and left border.

### Tests

- `tests/conftest.py` — `FakeOllama` test double with configurable chunks/errors/call recording. `autouse` fixtures mock `ollama` so tests never hit real Ollama, and reset `session_store`/`turn_manager` singletons between tests.
- Backend: 13 tests total (9 original + 4 new):
  - `test_stream_emits_ollama_tokens_and_thinking` — asserts thinking + token + final events with correct text.
  - `test_thinking_events_emitted` — asserts thinking event present with text.
  - `test_session_history_accumulates` — two turns, asserts 4 transcript messages and that second Ollama call receives accumulated history + system prompt.
  - `test_ollama_unavailable_emits_error` — `ConnectError` → recoverable error event + user message rolled back from transcript.
  - `test_ollama_http_error_emits_error` — `HTTPStatusError` → recoverable error event.
- Frontend: 5 tests total (3 original + 2 new in `Thinking.test.tsx`):
  - Renders thinking in a collapsible details element.
  - Does not render thinking section for messages without thinking.

## Status: COMPLETE

All verification passing: backend 13 tests, frontend 5 tests, ruff clean, oxlint clean, prettier clean.