"""Tasks over HTTP. /agent/tasks: Dana's own AI, signed requests (its pinned key, fresh nonce), signed answers.
/api/tasks/*: Dana's screen, behind her owner token like every /api/* control (dana_app.py)."""

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from . import forms, tasks
from .forms_api import desk as form_desk

router = APIRouter()
book = tasks.TaskDesk(form_desk)


class DecisionIn(BaseModel):
    decisions: dict[str, Any] = {}
    stop: bool = False


@router.post("/agent/tasks")
async def agent(request: Request):
    raw = await request.body()
    if len(raw) > 500_000:
        raise HTTPException(413, "request too large")
    try:
        body = await request.json()
        return book.handle(body)
    except (tasks.TaskError, forms.FormError) as e:
        raise HTTPException(403 if str(e).startswith(("refused", "unknown sender")) else 422, str(e)) from None
    except ValueError:
        raise HTTPException(422, "not JSON") from None


@router.get("/api/tasks")
def all_tasks():
    return book.all()


@router.post("/api/tasks/{task_id}/decision")
def decide(task_id: str, body: DecisionIn):
    try:
        return book.decide(task_id, body.decisions, body.stop)
    except forms.LeakError as e:
        raise HTTPException(409, {"message": str(e), "kinds": e.kinds, "fields": e.fields}) from None
    except (tasks.TaskError, forms.FormError) as e:
        raise HTTPException(422, str(e)) from None


@router.post("/api/tasks/{task_id}/revoke")
def revoke(task_id: str):
    try:
        return book.revoke(task_id)
    except tasks.TaskError as e:
        raise HTTPException(422, str(e)) from None
