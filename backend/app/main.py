from fastapi import FastAPI

from app.api import conversation, health


def create_app() -> FastAPI:
    app = FastAPI(title="Solitar")
    app.include_router(health.router)
    app.include_router(conversation.router)
    return app


app = create_app()
