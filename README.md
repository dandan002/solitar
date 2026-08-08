# Solitar

Local-first voice assistant POC. Browser records speech, FastAPI backend transcribes with `whisper.cpp`, streams an Ollama LLM response via SSE, and synthesizes playback audio with Piper.

## Prerequisites

- **Node.js** >= 20
- **Python** >= 3.12
- **uv** — install with `brew install uv`
- **Ollama** already running locally

## Setup

```bash
brew install uv          # if not already installed
npm install              # root dev deps (concurrently)
cd backend && uv sync    # backend Python deps
cd frontend && npm install  # frontend deps
```

## Development

From the repo root:

```bash
npm run dev
```

This starts both services:

- **Backend**: FastAPI on http://localhost:8000
- **Frontend**: Vite dev server on http://localhost:5173

The Vite dev server proxies `/api` requests to the backend, so the browser only talks to the frontend origin.

## Verification

```bash
# Backend (13 tests)
cd backend && uv run ruff check . && uv run pytest

# Frontend (5 tests)
cd frontend && npm run lint && npm run format:check && npm test
```

## Project structure

```
solitar/
├── package.json          # root: concurrently orchestration
├── backend/              # FastAPI backend (uv + pyproject.toml)
│   └── app/
│       ├── main.py       # app factory
│       ├── config.py     # env-based settings
│       ├── api/          # route modules (health, conversation)
│       └── services/     # session store, turn manager
└── frontend/             # React + Vite + TypeScript
    └── src/
        ├── App.tsx       # main UI (push-to-talk, conversation)
        ├── api/          # typed API client modules
        └── hooks/        # useRecorder, useConversation
```

See `SPEC.md` for the full project specification and `docs/plan-phase-*.md` for phase plans.