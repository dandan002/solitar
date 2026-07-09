# Phase 1: App Skeleton — Implementation Plan (DONE)

**Goal:** A runnable monorepo where `npm run dev` starts both a FastAPI backend (health endpoint) and a React/Vite TS frontend that successfully calls it through the Vite dev proxy. Full lint/format/test harness wired and passing.

**Reference:** `SPEC.md:286-293` (Phase 1 scope), `SPEC.md:268-282` (config env vars), `SPEC.md:89-152` (API design for later phases).

## Prerequisites

1. `brew install uv` — uv isn't installed yet (`uv not found` at planning time).
2. Whisper/Piper are **not** needed this phase (those land in Phases 4/5).
3. Node v26 and Python 3.12 are already installed and confirmed.

## Confirmed tooling decisions

| Area            | Choice                                                    | Rationale                                             |
| --------------- | --------------------------------------------------------- | ----------------------------------------------------- |
| Backend deps    | uv + `pyproject.toml`                                     | Fast modern resolver, lockfile, works great on 3.12  |
| Backend layout  | `backend/app/` package + `main.py`                        | Standard FastAPI layout, scales to later modules    |
| Frontend lang   | TypeScript                                               | Catches interface drift with SSE contract            |
| Frontend PM     | npm                                                       | Already installed with Node 26                       |
| Dev orchestration | Root `package.json` + `concurrently`                   | Single `npm run dev` starts both services           |
| Frontend→backend | Vite dev proxy on `/api` → `localhost:8000`            | No CORS config needed, all later routes covered      |
| Quality tooling | ruff + ESLint/Prettier + pytest + vitest                 | Full harness now, trivial green test each            |

All backend routes live under `/api` (matches SPEC's `/api/conversation/...` and `/api/audio/...`), so the single Vite proxy rule covers all later phases.

## Target structure

```
solitar/
├── package.json                 # root: concurrently runs backend + frontend
├── .gitignore
├── README.md
├── docs/
│   ├── plan-phase-1.md          # this plan
│   └── agents/...               # existing
├── backend/
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── README.md
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # create_app() factory, mounts routers
│   │   ├── config.py            # Settings (all SPEC env vars + defaults)
│   │   └── api/
│   │       ├── __init__.py
│   │       └── health.py        # GET /api/health -> {"status":"ok"}
│   └── tests/
│       ├── __init__.py
│       └── test_health.py       # TestClient asserts health 200
└── frontend/
    ├── package.json
    ├── vite.config.ts           # server.proxy['/api'] -> localhost:8000
    ├── tsconfig.json
    ├── index.html
    ├── README.md
    └── src/
        ├── main.tsx
        ├── App.tsx              # fetches /api/health, shows status
        ├── App.test.ts          # vitest trivial green test
        └── api/health.ts        # typed fetchHealth() -> { status: string }
```

## Tasks (logical checkpoints)

### Task 0 — Install uv

- `brew install uv`
- Verify: `uv --version`

### Task 1 — Root scaffolding & dev orchestration

- Root `package.json` (private, `type: "module"`) with scripts:
  - `dev`: `concurrently -k "npm:dev:backend" "npm:dev:frontend"`
  - `dev:backend`: `cd backend && uv run uvicorn app.main:app --reload --port 8000`
  - `dev:frontend`: `cd frontend && npm run dev`
- `concurrently` added as root devDependency.
- `.gitignore`: `node_modules/`, `.venv/`, `__pycache__/`, `*.pyc`, `dist/`, `.runtime/`, `*.log`, `.DS_Store`.
- Verify: `npm install` at root installs `concurrently`.

### Task 2 — Backend skeleton (FastAPI + uv + ruff + pytest)

- `backend/pyproject.toml`:
  - Deps: `fastapi`, `uvicorn[standard]`, `pydantic-settings`.
  - Dev deps: `ruff`, `pytest`, `httpx`.
  - Ruff config: line-length 100, py3.12 target, `I` import-sort enabled.
  - pytest config: `testpaths = ["tests"]`.
- `backend/app/config.py`:
  - `Settings(BaseSettings)` with all SPEC env vars and defaults:
    - `OLLAMA_BASE_URL=http://localhost:11434`
    - `OLLAMA_MODEL=qwen3.5:latest`
    - `OLLAMA_SUMMARY_MODEL=""`
    - `SUMMARY_EVERY_N_TURNS=6`
    - `RECENT_TURNS=6`
    - `RUNTIME_DIR=.runtime`
    - `TTS_COMMAND=piper`
    - `STT_COMMAND=whisper-cli`
  - `get_settings()` accessor (`functools.lru_cache`).
- `backend/app/api/health.py`:
  - `router = APIRouter(prefix="/api")`
  - `GET /health` → `{"status": "ok"}`.
- `backend/app/main.py`:
  - `create_app()` factory returns `FastAPI` instance, mounts `health.router`.
  - App instance exposed as `app = create_app()` for `uvicorn app.main:app`.
- `backend/tests/test_health.py`:
  - Uses `fastapi.testclient.TestClient` to assert health returns 200 and `status == "ok"`.
- `uv sync` to materialize `.venv` + `uv.lock`.
- Verify: `uv run ruff check .` and `uv run pytest`.

### Task 3 — Frontend skeleton (Vite React TS + ESLint/Prettier + vitest)

- Scaffold via `npm create vite@latest frontend -- --template react-ts`.
- `frontend/vite.config.ts`:
  - Add `server.proxy["/api"] = "http://localhost:8000"` (with `changeOrigin: true`).
- `frontend/src/api/health.ts`:
  - `export interface HealthResponse { status: string }`
  - `fetchHealth(): Promise<HealthResponse>` calling `/api/health`.
- `frontend/src/App.tsx`:
  - On mount, call `fetchHealth()`.
  - Render status ("Connecting…" → "Backend: ok").
  - Minimal push-to-talk placeholder button (non-functional stub for Phase 2).
- `frontend/src/App.test.ts`:
  - Vitest trivial green test (renders the app title).
- Dev deps: `vitest`, `@testing-library/react`, `@testing-library/jest-dom`, `jsdom`, `eslint`, `@typescript-eslint/*`, `prettier`.
- Config: `vitest.config` (jsdom env), ESLint flat config, `.prettierrc`.
- `npm install` in `frontend/`.
- Verify: `npm run lint`, `npm test -- --run`.

### Task 4 — Verification & docs

- Full checks:
  - Backend: `cd backend && uv run ruff check . && uv run pytest`
  - Frontend: `cd frontend && npm run lint && npm test -- --run`
  - E2E smoke: `npm run dev` → open `http://localhost:5173`, confirm "Backend: ok" appears (proxy + health).
- `backend/README.md`, `frontend/README.md`, root `README.md`:
  - Setup: `brew install uv` → `npm install` → `cd backend && uv sync` → `npm run dev`.

## Out of scope (later phases)

- Push-to-talk recording, upload, SSE stream (Phase 2)
- Ollama streaming / session history (Phase 3)
- STT `whisper.cpp` adapter (Phase 4)
- TTS Piper adapter / audio serving (Phase 5)
- Summary memory (Phase 6)

## Definition of done

1. `npm run dev` brings up both services; `http://localhost:5173` shows "Backend: ok".
2. `uv run pytest` passes (health test).
3. `npm test -- --run` passes (App test).
4. `ruff check .` and `npm run lint` are clean.
5. `README.md` files present with setup instructions.

## Status: COMPLETE

All definition-of-done criteria met. Committed as part of Phase 1 + review fixes.