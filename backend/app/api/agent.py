
import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.models import User
from mcp_server.agent import chat_with_agent

router = APIRouter(prefix="/api/agent", tags=["Agent"])


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatMessage] = Field(default_factory=list)
    pending_confirmation_id: str | None = None
    pending_high_value_confirmation: bool = False


@router.post("/chat")
async def chat(
    payload: ChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
):
    authorization = request.headers.get("authorization", "")
    token_parts = authorization.split(" ", 1)

    if len(token_parts) != 2 or token_parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header",
        )

    token = token_parts[1]

    async def event_stream():
        queue = asyncio.Queue()

        async def send_event(event):
            await queue.put(event)

        async def run_agent():
            try:
                result = await chat_with_agent(
                    user_message=payload.message,
                    token=token,
                    history=[
                        item.model_dump()
                        for item in payload.history
                        if item.role in {"user", "assistant"}
                    ],
                    event_callback=send_event,
                    pending_confirmation_id=payload.pending_confirmation_id,
                    pending_high_value_confirmation=payload.pending_high_value_confirmation,
                )

                await queue.put({
                    "type": "done",
                    "reply": result["reply"],
                    "pending_confirmation_id": result.get("pending_confirmation_id"),
                    "pending_high_value_confirmation": result.get(
                        "pending_high_value_confirmation",
                        False,
                    ),
                })

            except Exception as error:
                import traceback
                print(
                    f"[AGENT API ERROR] {type(error).__name__}: {error}",
                    flush=True,
                )
                traceback.print_exc()

                await queue.put({
                    "type": "error",
                    "message": (
                        "The AI assistant is temporarily unavailable. "
                        "Please try again."
                    ),
                })

            finally:
                await queue.put(None)

        task = asyncio.create_task(run_agent())

        try:
            while True:
                event = await queue.get()

                if event is None:
                    break

                yield f"data: {json.dumps(event)}\n\n"

        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
