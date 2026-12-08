"""A short-lived, single-request mandate with only the values entered in the local form."""
import secrets
import threading
import time
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StringConstraints

from . import catalogue, identity, llm, mandate
from .events import EventBus
from .gateway import Gateway

# Every catalogue item can be entered in the local form; the sign() call below still refuses the NEVER ones.
FieldId = Literal[tuple(catalogue.ITEMS)]  # type: ignore[valid-type]
Value = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)] | int | float | bool


class TrialIn(BaseModel):
    values: dict[FieldId, Value] = Field(min_length=1, max_length=len(catalogue.ITEMS))
    allow: list[FieldId] = Field(max_length=len(catalogue.ITEMS))


router = APIRouter()
_trials: dict[str, tuple[float, Gateway]] = {}
_lock = threading.Lock()


def _expire() -> None:
    now = time.monotonic()
    for key in [k for k, (deadline, _) in _trials.items() if deadline <= now]:
        del _trials[key]


@router.post("/api/trials")
def start_trial(body: TrialIn) -> dict:
    # An item can be ticked if it was entered, or if code derives it from an entered one (full address -> city).
    derivable = {d.derived_item for source, d in catalogue.DERIVATIONS.items() if source in body.values}
    if set(body.allow) - body.values.keys() - derivable or set(body.allow) & catalogue.NEVER:
        raise HTTPException(400, "Select a shareable field from this vault.")
    gateway = Gateway(EventBus("dana"), vault=dict(body.values))
    with _lock:
        _expire()
        if len(_trials) >= 64:
            raise HTTPException(429, "Too many unfinished tests. Try again in a moment.")
        gateway.sign("car_claim", body.allow, ttl_s=120, budget=1)
        key = secrets.token_hex(16)
        _trials[key] = (time.monotonic() + 120, gateway)
    return {"trial_id": key}


def _trial(key: str, consume: bool = False) -> Gateway:
    with _lock:
        _expire()
        entry = _trials.pop(key, None) if consume else _trials.get(key)
        if not entry:
            raise HTTPException(404, "This test has finished or expired.")
        return entry[1]


@router.get("/a2a/trials/{key}/mandate")
def trial_mandate(key: str, nonce: str | None = None) -> dict:
    """Same contract as /a2a/mandate: signed by Dana's identity key and bound to the caller's nonce."""
    if not isinstance(nonce, str) or not identity.NONCE.match(nonce):
        raise HTTPException(400, "nonce required: 32 lowercase hex characters")
    m = _trial(key).mandate
    return identity.sign_response({"biscuit": m.token, "public_key": mandate.authority().public_key_hex}, "dana",
                                  audience="insurer", in_reply_to=nonce)


@router.post("/a2a/trials/{key}/request")
def trial_request(key: str, body: dict) -> dict:
    gateway = _trial(key, consume=True)
    result = gateway.handle(body)
    source = None
    if result.get("note_answer"):
        source = "llm" if llm.last_source("note") == "llm" else "fallback"
    sender = body.get("sender") if isinstance(body, dict) else None
    auth = body.get(identity.AUTH_KEY) if isinstance(body, dict) else None
    nonce = auth.get("nonce") if isinstance(auth, dict) else None
    return identity.sign_response(
        {**result, "source": source}, "dana",
        audience=sender if isinstance(sender, str) and identity.NAME.match(sender) else "unknown",
        in_reply_to=nonce if isinstance(nonce, str) and identity.NONCE.match(nonce) else None)
