"""Dana's side (port 8001): the gateway, the Guard's draft, the mandate, the screens' commands."""

import os
from contextlib import asynccontextmanager
import threading

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from . import identity, llm, mandate
from .assistant_trial import router as trial_router
from .forms_api import router as forms_router
from .tasks_api import router as tasks_router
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
app.include_router(forms_router)  # Dana's form desk: /api/forms/*
app.include_router(tasks_router)  # tasks of Dana's own AI: /agent/tasks (signed), /api/tasks/* (Dana)

OPEN_PATHS = {"/api/health"}  # everything else under /api/ is Dana's control panel


@app.middleware("http")
async def only_dana_reaches_her_controls(request: Request, call_next):
    """The insurer's agent shares this port for /a2a/*: Dana's controls answer only to her owner token."""
    path = request.url.path
    if path.startswith("/api/") and path not in OPEN_PATHS and not identity.is_owner(request.headers.get(identity.OWNER_HEADER)):
        return JSONResponse({"detail": "Dana's controls answer only to Dana (owner token missing or wrong)"}, status_code=401)
    return await call_next(request)


class DraftIn(BaseModel):
    purpose: str = "car_claim"
    requested: list[str] = []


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
        return gateway.draft(body.purpose, body.requested)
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
