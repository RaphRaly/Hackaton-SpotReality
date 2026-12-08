"""Dana's side (port 8001): the gateway, the Guard's draft, the mandate, the screens' commands."""

import os
from contextlib import asynccontextmanager
import threading

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from typing import Literal

from . import catalogue, identity, llm, mandate, opening
from .assistant_trial import router as trial_router
from .events import EventBus
from .gateway import Gateway, MandateError

DANA_URL = os.environ.get("DANA_URL", "http://127.0.0.1:8001")

bus = EventBus("dana")
gateway = Gateway(bus)
identity.owner_token()  # created at startup so Dana's screen proxy can read it
mandate.authority()  # Dana's root key, at startup: an unusable SPOTREALITY_MANDATE_KEY stops the server


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Only when the server really starts (not on import, so never during tests): warm the LLM up.
    # Not under `make dev` (SPOTREALITY_WARMUP=0): --reload restarts on every change and each warm-up costs
    # Gemini quota (free tier: 20 requests a day per model). `make stage` warms up once.
    if os.environ.get("SPOTREALITY_WARMUP", "1") != "0":
        threading.Thread(target=llm.warm_up, daemon=True, name="llm-warm-up").start()  # no key: instant no-op
    yield


app = FastAPI(title="SpotReality · Dana's side", lifespan=lifespan)

app.include_router(trial_router)

OPEN_PATHS = {"/api/health", "/api/purposes"}  # /api/purposes: a read-only list of frozen templates, no data  # everything else under /api/ is Dana's control panel


@app.middleware("http")
async def only_dana_reaches_her_controls(request: Request, call_next):
    """The insurer's agent shares this port for /a2a/*: Dana's controls answer only to her owner token."""
    path = request.url.path
    if path.startswith("/api/") and path not in OPEN_PATHS and not identity.is_owner(request.headers.get(identity.OWNER_HEADER)):
        return JSONResponse({"detail": "Dana's controls answer only to Dana (owner token missing or wrong)"}, status_code=401)
    return await call_next(request)


class DraftIn(BaseModel):
    purpose: str | None = None  # absent and no intent: car_claim, as before
    requested: list[str] = []
    intent: str | None = None  # free text: for a purpose no template covers, the live Guard proposes the items


class OpenIn(BaseModel):
    purpose: str
    intent: str = ""
    lang: Literal["he", "en"] = "en"


class SignIn(BaseModel):
    purpose: str = "car_claim"
    items: list[str]


class DecisionIn(BaseModel):
    request_id: str
    item: str
    accept: bool


@app.get("/.well-known/agent.json")
@app.get("/.well-known/agent-card.json")  # the A2A v1.0 path
def agent_card() -> dict:
    return identity.agent_card("dana", DANA_URL)


@app.get("/api/purposes")
def purposes() -> list[dict]:
    """The frozen purpose templates (purposes.json), for the screens' purpose picker."""
    return [{"id": p.id, "label_en": p.label_en, "label_he": p.label_he, "expected": sorted(p.expected),
             "never_in_scope": sorted(p.never_in_scope)}
            for p in (catalogue.PURPOSES[i] for i in catalogue.FROZEN_PURPOSES)]


@app.get("/api/vault")
def vault() -> dict:
    """Dana's whole memory for her own screen (owner token only: never in OPEN_PATHS). Every vault item with its
    value, its domain and whether it is NEVER shareable, plus the derived items computed by code (derived_from)."""
    def label(item: str) -> str:
        return item.split(".", 1)[-1].replace("_", " ").capitalize()
    out: dict = {item: {"label_en": label(item), "domain": catalogue.ITEMS.get(item, item.split(".")[0]),
                        "value": value, "never": item in catalogue.NEVER}
                 for item, value in gateway.vault.items() if not item.startswith("_")}
    for derived_id, d in catalogue.DERIVED.items():
        if d.source in gateway.vault:
            out[derived_id] = {"label_en": label(derived_id), "domain": catalogue.ITEMS[derived_id],
                               "value": d.compute(gateway.vault[d.source]), "never": False, "derived_from": d.source}
    return out


@app.post("/api/agent/open")
def agent_open(body: OpenIn) -> dict:
    """Dana's agent writes the opening message to the other agent. The LLM sees the purpose label, the intent
    and the labels of the items Dana signed, never a value; scripted text on any doubt."""
    if body.purpose not in catalogue.PURPOSES:
        raise HTTPException(400, f"unknown purpose: {body.purpose}")
    m = gateway.mandate
    signed = sorted(m.items | m.reserved_for_expert) if m is not None and m.purpose == body.purpose and not m.revoked else []
    message, source = opening.write(body.purpose, body.intent, body.lang, signed, gateway.vault)
    bus.publish("dana.opening", {"purpose": body.purpose, "message": message, "source": source})
    return {"message": message, "source": source}


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "side": "dana"}


@app.get("/api/events")
def events() -> StreamingResponse:
    return StreamingResponse(bus.stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/state")
def state() -> dict:
    m = gateway.mandate
    return {
        "mandate": None if m is None else {
            "mandate_id": m.mandate_id, "purpose": m.purpose, "items": sorted(m.items),
            "reserved_for_expert": sorted(m.reserved_for_expert), "used": m.used,
            "budget": m.budget, "revoked": m.revoked, "expires_at": m.expires_at,
        },
        "leaks": gateway.leaks,
        "blocked": gateway.blocked,
        "pending": [{"request_id": r, "item": i} for (r, i) in gateway.pending],
        "topics": [{"request_id": r, "item": i} for (r, i) in gateway.topics],
    }


@app.post("/api/mandate/draft")
def draft(body: DraftIn) -> dict:
    try:
        purpose = body.purpose if body.purpose is not None or body.intent else "car_claim"
        return gateway.draft(purpose, body.requested, body.intent)
    except MandateError as e:
        raise HTTPException(400, str(e))


@app.post("/api/mandate/sign")
def sign(body: SignIn) -> dict:
    try:
        m = gateway.sign(body.purpose, body.items)
    except MandateError as e:
        raise HTTPException(400, str(e))
    return {"mandate_id": m.mandate_id}


@app.post("/api/mandate/revoke")
def revoke() -> dict:
    try:
        gateway.revoke()
    except MandateError as e:
        raise HTTPException(400, str(e))
    return {"ok": True}


@app.post("/api/inspector/decision")
def decision(body: DecisionIn) -> dict:
    try:
        return gateway.resolve(body.request_id, body.item, body.accept)
    except MandateError as e:
        raise HTTPException(400, str(e))


@app.post("/api/mandate/extend")
def extend(body: DecisionIn) -> dict:
    """Dana's answer to a new topic mid-conversation: sign an extended mandate (accept) or decline."""
    try:
        return gateway.extend(body.request_id, body.item, body.accept)
    except MandateError as e:
        raise HTTPException(400, str(e))


@app.post("/api/control/reset")
def reset() -> dict:
    gateway.reset()
    return {"ok": True}


@app.get("/a2a/mandate")
def a2a_mandate(nonce: str | None = None) -> dict:
    """Dana's agent hands the insurer the token she signed, with her public key, signed by her identity key
    and bound to the caller's `nonce`: the Biscuit key is authenticated, not taken on trust."""
    if not isinstance(nonce, str) or not identity.NONCE.match(nonce):
        raise HTTPException(400, "nonce required: 32 lowercase hex characters")
    m = gateway.mandate
    if m is None:
        raise HTTPException(404, "no mandate signed by Dana")
    return identity.sign_response({"biscuit": m.token, "public_key": mandate.authority().public_key_hex}, "dana",
                                  audience="insurer", in_reply_to=nonce)


@app.post("/a2a/request")
def a2a_request(request: dict) -> dict:
    """The insurer's agent calls this with a signed request (identity.py), checked at step 1.
    Plain HTTP, not A2A transport: see docs/research/a2a-spike.md."""
    answer = gateway.handle(request)
    # Signed after the gateway (so after the leak scan): exactly what leaves is what is signed. Refusals too.
    sender = request.get("sender") if isinstance(request, dict) else None
    auth = request.get(identity.AUTH_KEY) if isinstance(request, dict) else None
    nonce = auth.get("nonce") if isinstance(auth, dict) else None
    return identity.sign_response(
        answer, "dana",
        audience=sender if isinstance(sender, str) and identity.NAME.match(sender) else "unknown",
        in_reply_to=nonce if isinstance(nonce, str) and identity.NONCE.match(nonce) else None)


# --- Everyday tasks: Dana's own AI (Gemini, Claude...) behind the gateway. See tasks.py. ---------------

from .tasks import TaskError, book  # noqa: E402


class TaskIn(BaseModel):
    purpose: str
    site_url: str = ""


class FieldsIn(BaseModel):
    fields: list[str]


class TaskDecisionIn(BaseModel):
    accept: bool = True
    approve: list[str] = []


def _task_call(f):
    try:
        return f()
    except TaskError as e:
        raise HTTPException(400, str(e))


@app.post("/agent/tasks")
def agent_start_task(body: TaskIn) -> dict:
    return _task_call(lambda: book.start(body.purpose, body.site_url).public())


@app.post("/agent/tasks/{task_id}/fields")
def agent_report_fields(task_id: str, body: FieldsIn) -> dict:
    return _task_call(lambda: book.report_fields(task_id, body.fields).public())


@app.get("/agent/tasks/{task_id}/data")
def agent_task_data(task_id: str) -> dict:
    return _task_call(lambda: book.release(task_id))


@app.get("/api/tasks")
def dana_tasks() -> dict:
    return {"tasks": book.all(), "leaks": book.leaks}


@app.post("/api/tasks/{task_id}/decision")
def dana_task_decision(task_id: str, body: TaskDecisionIn) -> dict:
    return _task_call(lambda: book.decide(task_id, body.approve, body.accept).public())


@app.post("/api/tasks/reset")
def dana_tasks_reset() -> dict:
    book.reset()
    return {"ok": True}
