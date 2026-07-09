# Phase 2: Browser Recording And Turn Jobs — Implementation Plan (DONE)

**Goal:** Push-to-talk browser recording uploads audio to the backend, which starts a background turn job and streams placeholder events back via SSE.

**Reference:** `SPEC.md:294-300` (Phase 2 scope), `SPEC.md:89-152` (API design), `SPEC.md:76-88` (UX flow).

## What was built

### Backend

- `app/services/session_store.py` — in-memory session store keyed by `sessionId` (stores transcript history, summary, recent messages).
- `app/services/turn_manager.py` — turn state with event buffer + asyncio signaling, background task emitting placeholder event sequence (transcribing → transcript → generating → tokens → synthesizing → final). Strong task references via `_running_tasks` set. Session ID sanitization to prevent path traversal in audio file paths.
- `app/api/conversation.py` — `POST /api/conversation/turn` (accepts multipart audio + sessionId, returns turnId), `GET /api/conversation/turn/{turnId}/events` (SSE stream, `sessionId` required via `Query(...)`).

### Frontend

- `hooks/useRecorder.ts` — MediaRecorder wrapper with quick-tap guard (`stopRequestedRef`).
- `hooks/useConversation.ts` — SSE event handling via EventSource, message accumulation, token streaming, status tracking, unmount cleanup.
- `api/conversation.ts` — `createTurn()` + `streamTurnEvents()` (separate `final`/`error` completion paths).
- `App.tsx` — push-to-talk button, conversation display, status labels, error display (mic + conversation), sessionId in localStorage.

### Tests

- Backend: 9 tests (health, create turn, session creation, path traversal sanitization, dot-session rejection, 404 unknown turn, 422 missing sessionId, wrong session 404, placeholder SSE events).
- Frontend: 3 tests (title + health status, push-to-talk button, conversation container).

## Code review fixes applied

1. Quick tap no longer leaks mic stream (removed early-return guard, `stopRecording` sets `stopRequestedRef`).
2. `eventSourceRef` assigned + `useEffect` unmount cleanup.
3. Connection-loss `onerror` no longer overrides error status with `done`.
4. `error` SSE event no longer calls `onDone`.
5. Background task references retained via `_running_tasks` set.
6. `sessionId` required on events stream (`Query(...)`).
7. Session ID sanitized via `Path.name` to prevent path traversal in audio file paths.
8. `getUserMedia` rejection handled with user-facing error message.

## Status: COMPLETE

All tasks done, code reviewed, fixes applied, tests passing.