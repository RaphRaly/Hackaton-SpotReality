"""Dana's form desk over HTTP: /api/forms/*. Behind her owner token like every /api/* control (dana_app.py)."""

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from . import forms

router = APIRouter(prefix="/api/forms")
desk = forms.FormDesk()


class AnalyseIn(BaseModel):
    sample: str | None = None
    form: dict[str, Any] | None = None
    html: str | None = Field(default=None, max_length=400_000)
    pdf_base64: str | None = Field(default=None, max_length=7_000_000)
    purpose: str = ""
    ai: bool = True


class SubmitIn(BaseModel):
    sid: str = Field(max_length=64)
    decisions: dict[str, Any] = {}
    stop: bool = False


@router.get("/samples")
def samples():
    return [{"id": s["id"], "title": s["title"], "tagline": s["tagline"]} for s in forms.samples()]


@router.get("/purposes")
def purposes():
    return [{"key": k, "label": p.label} for k, p in forms.PURPOSES.items()]


@router.get("/profile")
def profile():
    """What Dana's assistant holds for forms, masked like on the decision screen. Secrets are never held."""
    return [{"kind": k, "label": forms.KINDS[k].label, "level": forms.KINDS[k].level,
             "preview": forms._preview(k, str(v))} for k, v in desk.profile.items() if k in forms.KINDS]


@router.post("/analyse")
def analyse(body: AnalyseIn):
    payload = {k: v for k, v in body.model_dump().items() if k in ("sample", "form", "html", "pdf_base64") and v is not None}
    if len(payload) != 1:
        raise HTTPException(422, "send exactly one of: sample, form, html, pdf_base64")
    try:
        form = forms.parse_any(payload)
        return desk.analyse(form, body.purpose, use_ai=body.ai)
    except forms.FormError as e:
        raise HTTPException(422, str(e)) from None


@router.post("/submit")
def submit(body: SubmitIn):
    try:
        return desk.submit(body.sid, body.decisions, body.stop)
    except forms.LeakError as e:
        raise HTTPException(409, {"message": str(e), "kinds": e.kinds, "fields": e.fields}) from None
    except forms.FormError as e:
        raise HTTPException(422, str(e)) from None


@router.get("/audit")
def audit():
    return {"ok": desk.audit.verify(), "entries": desk.audit.entries[-200:]}
