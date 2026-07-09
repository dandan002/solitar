# Backend

FastAPI backend for the Solitar voice assistant POC.

## Stack

- Python 3.12, FastAPI, Pydantic Settings
- uv for dependency management
- ruff for linting, pytest for tests

## Commands

```bash
uv sync                  # install deps
uv run uvicorn app.main:app --reload --port 8000  # start dev server
uv run ruff check .      # lint
uv run pytest            # run tests
```

## Configuration

All settings are environment variables with defaults (see `app/config.py`):

| Variable                | Default                  |
| ----------------------- | ------------------------ |
| `OLLAMA_BASE_URL`      | `http://localhost:11434` |
| `OLLAMA_MODEL`         | `qwen3.5:latest`         |
| `OLLAMA_SUMMARY_MODEL` | (empty, falls back to model) |
| `SUMMARY_EVERY_N_TURNS` | `6`                     |
| `RECENT_TURNS`         | `6`                      |
| `RUNTIME_DIR`          | `.runtime`               |
| `TTS_COMMAND`          | `piper`                  |
| `STT_COMMAND`          | `whisper-cli`            |

## API

- `GET /api/health` — health check, returns `{"status":"ok"}`