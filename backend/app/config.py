from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3.5:latest"
    ollama_summary_model: str = ""
    summary_every_n_turns: int = 6
    recent_turns: int = 6
    runtime_dir: str = ".runtime"
    tts_command: str = "piper"
    stt_command: str = "whisper-cli"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
