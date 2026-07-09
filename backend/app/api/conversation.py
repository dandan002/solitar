from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from starlette.responses import StreamingResponse

from app.services.session_store import session_store
from app.services.turn_manager import turn_manager

router = APIRouter(prefix="/api/conversation")


@router.post("/turn")
async def create_turn(
    audio: UploadFile = File(...),
    sessionId: str = Form(...),
) -> dict[str, str]:
    session_store.get_or_create(sessionId)

    audio_bytes = await audio.read()
    try:
        turn = turn_manager.create_turn(
            session_id=sessionId,
            audio_bytes=audio_bytes,
            filename=audio.filename or "audio.webm",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    turn_manager.start_turn(turn)

    return {"turnId": turn.turn_id}


@router.get("/turn/{turn_id}/events")
async def stream_turn_events(
    turn_id: str,
    sessionId: str = Query(..., description="Session ID that owns this turn"),
) -> StreamingResponse:
    turn = turn_manager.get(turn_id)
    if turn is None or turn.session_id != sessionId:
        raise HTTPException(status_code=404, detail="Turn not found")

    return StreamingResponse(
        turn.stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
