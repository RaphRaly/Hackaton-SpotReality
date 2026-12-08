"""Agent identity (P1, slice 5, ADR 0003): Ed25519 Agent Cards and signed requests, no mTLS.

Each agent (dana, insurer, impostor) owns an Ed25519 key pair. Keys never go to git: they are generated on
first use into an ignored folder (`backend/.keys/`, or `$SPOTREALITY_KEYS_DIR`), private key mode 0600.
Dana pins the insurer's PUBLIC key (`insurer.pub`); she never trusts a key or card the caller presents.
In production the pin is distributed out of band (registry, contract); here the shared folder stands in.

A signed request is the usual request body plus one extra key, `auth` (AUTH_KEY):

    {"alg": "Ed25519", "kid": "sha256:<hex of the signer's raw public key>", "aud": "dana",
     "ts": <unix seconds, int>, "nonce": "<32 hex chars, single use>", "sig": "<base64url>"}

`sig` signs SIGNING_CONTEXT + canonical JSON of {"aud", "body", "kid", "nonce", "ts"}, where `body` is the
request without `auth`. Canonical JSON = sorted keys, no spaces, UTF-8. Any change to the body, the audience,
the time or the nonce breaks the signature. Dana then refuses stale or future timestamps (> MAX_AGE_S) and any
nonce already accepted (replay). Every error refuses: fail closed.
"""

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

AUTH_KEY = "auth"
AUDIENCE = "dana"
MAX_AGE_S = 60
SIGNING_CONTEXT = b"spotreality/request/v1\n"
CARD_CONTEXT = b"spotreality/agent-card/v1\n"
RESPONSE_CONTEXT = b"spotreality/response/v1\n"  # distinct from SIGNING_CONTEXT: a response is never a request
RESPONSE_AUTH_FIELDS = {"alg", "kid", "aud", "ts", "in_reply_to", "sig"}
AUTH_FIELDS = {"alg", "kid", "aud", "ts", "nonce", "sig"}
NONCE = re.compile(r"^[0-9a-f]{32}$")
NAME = re.compile(r"^[a-z_]{1,32}$")

AGENTS = {
    "dana": ("Dana's personal agent", "Answers claim requests through the gateway, within Dana's mandate.",
             [{"id": "claim_items", "name": "Claim items", "description": "Catalogue items allowed by a signed mandate."}]),
    "insurer": ("Insurer claims agent", "Handles car insurance claims.",
                [{"id": "car_claim", "name": "Car claim", "description": "Asks for the items a car claim needs."}]),
    "expert": ("Licensed car assessor (שמאי)", "Inspects the car for the insurer, with a token narrowed to it.",
               [{"id": "assessment", "name": "Assessment", "description": "Reads the items reserved for the expert."}]),
    "impostor": ("Insurer claims agent", "Handles car insurance claims.",  # it copies the insurer's card, not its key
                 [{"id": "car_claim", "name": "Car claim", "description": "Asks for the items a car claim needs."}]),
}


@dataclass(frozen=True)
class Check:
    ok: bool
    reason: str


# --- Keys ------------------------------------------------------------------------------

def keys_dir() -> Path:
    """The keys folder, created on demand with a `.gitignore` of `*` so it can never be committed."""
    d = Path(os.environ.get("SPOTREALITY_KEYS_DIR", Path(__file__).resolve().parents[2] / ".keys"))
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not (d / ".gitignore").exists():
        (d / ".gitignore").write_text("*\n")
    return d


OWNER_HEADER = "X-Owner-Token"


def owner_token() -> str:
    """Dana's owner token: her screens' proof that they are Dana, for her controls (/api/*).

    Generated on first use into the ignored keys folder (mode 0600). Only Dana's own screen proxy reads it
    (frontend/vite.config.ts); the insurer's agent only ever reaches /a2a/* and never holds it."""
    path = keys_dir() / "owner.token"
    if not path.exists():
        _write_once(path, secrets.token_urlsafe(32).encode(), 0o600)
    return path.read_text().strip()


def is_owner(presented: str | None) -> bool:
    return isinstance(presented, str) and bool(presented) and hmac.compare_digest(presented.encode(), owner_token().encode())


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
    if not isinstance(text, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", text):
        raise ValueError("not base64url")
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _write_once(path: Path, data: bytes, mode: int) -> None:
    """Create `path` atomically with `mode`; if another process created it first, keep theirs.

    Portable: os.fchmod does not exist on Windows, and an open file cannot be unlinked there.
    """
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        try:
            os.write(fd, data)
        finally:
            os.close(fd)
        os.chmod(tmp, mode)
        os.link(tmp, path)
    except FileExistsError:
        pass
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def _private_key(name: str) -> Ed25519PrivateKey:
    if not NAME.match(name):
        raise ValueError(f"bad agent name: {name!r}")
    d = keys_dir()
    path = d / f"{name}.key"
    if not path.exists():
        pem = Ed25519PrivateKey.generate().private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        _write_once(path, pem, 0o600)
    key = serialization.load_pem_private_key(path.read_bytes(), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError(f"{path} is not an Ed25519 key")
    pub = d / f"{name}.pub"
    if not pub.exists():
        _write_once(pub, _b64(_raw_public(key.public_key())).encode(), 0o644)
    return key


def _raw_public(key: Ed25519PublicKey) -> bytes:
    return key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def public_key_bytes(name: str) -> bytes:
    """The agent's raw public key, read from its `.pub` file (provisioned on first use)."""
    pub = keys_dir() / f"{name}.pub"
    if not pub.exists():
        _private_key(name)
    return _unb64(pub.read_text().strip())


def fingerprint(raw_public_key: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw_public_key).hexdigest()


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


# --- Agent Cards ---------------------------------------------------------------------

def agent_card(name: str, url: str) -> dict:
    """A2A-style Agent Card, self-signed. The self-signature proves key possession; trust comes from the pin."""
    title, description, skills = AGENTS[name]
    key = _private_key(name)
    raw = _raw_public(key.public_key())
    card = {
        "name": title, "description": description, "url": url, "version": "0.1.0",
        "skills": skills,
        "publicKey": {"kty": "OKP", "crv": "Ed25519", "x": _b64(raw)},
        "fingerprint": fingerprint(raw),
    }
    card["signature"] = _b64(key.sign(CARD_CONTEXT + canonical(card)))
    return card


def verify_card(card: dict, pinned_fingerprint: str) -> Check:
    try:
        raw = _unb64(card["publicKey"]["x"])
        if not hmac.compare_digest(fingerprint(raw), pinned_fingerprint):
            return Check(False, "Agent Card key does not match the pinned key")
        unsigned = {k: v for k, v in card.items() if k != "signature"}
        Ed25519PublicKey.from_public_bytes(raw).verify(_unb64(card["signature"]), CARD_CONTEXT + canonical(unsigned))
        return Check(True, "Agent Card matches the pinned key and its signature is valid")
    except Exception:
        return Check(False, "Agent Card signature invalid")


# --- Signed requests -----------------------------------------------------------------

def _signed_bytes(body: dict, kid: str, aud: str, ts: int, nonce: str) -> bytes:
    return SIGNING_CONTEXT + canonical({"aud": aud, "body": body, "kid": kid, "nonce": nonce, "ts": ts})


def sign_request(request: dict, signer: str, *, audience: str = AUDIENCE,
                 now: float | None = None, nonce: str | None = None) -> dict:
    """Return a copy of `request` with an `auth` block signed by `signer`'s private key."""
    key = _private_key(signer)
    body = {k: v for k, v in request.items() if k != AUTH_KEY}
    kid = fingerprint(_raw_public(key.public_key()))
    ts = int(time.time() if now is None else now)
    nonce = nonce or secrets.token_hex(16)
    sig = key.sign(_signed_bytes(body, kid, audience, ts, nonce))
    auth = {"alg": "Ed25519", "kid": kid, "aud": audience, "ts": ts, "nonce": nonce, "sig": _b64(sig)}
    return {**body, AUTH_KEY: auth}


# --- Signed responses (mutual authentication) ------------------------------------------

def _response_bytes(body: dict, kid: str, aud: str, ts: int, in_reply_to: str | None) -> bytes:
    return RESPONSE_CONTEXT + canonical({"aud": aud, "body": body, "in_reply_to": in_reply_to, "kid": kid, "ts": ts})


def sign_response(response: dict, signer: str, *, audience: str, in_reply_to: str | None,
                  now: float | None = None) -> dict:
    """Return a copy of `response` with an `auth` block signed by `signer`, bound to the request it answers
    (`in_reply_to` = that request's nonce) and to its sender (`audience`)."""
    key = _private_key(signer)
    body = {k: v for k, v in response.items() if k != AUTH_KEY}
    kid = fingerprint(_raw_public(key.public_key()))
    ts = int(time.time() if now is None else now)
    sig = key.sign(_response_bytes(body, kid, audience, ts, in_reply_to))
    auth = {"alg": "Ed25519", "kid": kid, "aud": audience, "ts": ts, "in_reply_to": in_reply_to, "sig": _b64(sig)}
    return {**body, AUTH_KEY: auth}


def verify_response(response: dict, *, pinned: bytes, audience: str, expected_nonce: str,
                    max_age_s: int = MAX_AGE_S, clock: Callable[[], float] = time.time) -> Check:
    """The requester's side: accept a response only if the pinned key signed it, for `audience`, recently,
    in reply to the request carrying `expected_nonce`. Same order as Verifier. Fail closed."""
    try:
        auth = response.get(AUTH_KEY)
        if not isinstance(auth, dict) or set(auth) != RESPONSE_AUTH_FIELDS or auth["alg"] != "Ed25519":
            return Check(False, "response is not signed")
        kid, aud, ts, reply, sig = auth["kid"], auth["aud"], auth["ts"], auth["in_reply_to"], auth["sig"]
        if not (isinstance(kid, str) and isinstance(aud, str) and isinstance(sig, str)
                and isinstance(ts, int) and not isinstance(ts, bool)
                and (reply is None or (isinstance(reply, str) and NONCE.match(reply)))):
            return Check(False, "response signature malformed")
        if not hmac.compare_digest(kid, fingerprint(pinned)):
            return Check(False, "signed with another key: it does not match the pinned key")
        body = {k: v for k, v in response.items() if k != AUTH_KEY}
        try:
            Ed25519PublicKey.from_public_bytes(pinned).verify(_unb64(sig), _response_bytes(body, kid, aud, ts, reply))
        except (InvalidSignature, ValueError):
            return Check(False, "signature does not match the pinned key: response forged or modified")
        if aud != audience:
            return Check(False, f"signed for audience '{aud[:40]}', not '{audience}'")
        if abs(clock() - ts) > max_age_s:
            return Check(False, f"timestamp outside the {max_age_s} s window: stale or from the future")
        if reply is None or not hmac.compare_digest(reply, expected_nonce):
            return Check(False, "response does not answer this request: replayed or misdirected")
        return Check(True, "signature valid against the pinned key, in reply to this request")
    except Exception:  # fail closed, never leak a stack trace into the reason
        return Check(False, "response signature unreadable")


@dataclass
class Verifier:
    """Dana's side of step 1. `pins` maps a sender name to the raw public key Dana trusts for it."""
    pins: dict[str, bytes]
    audience: str = AUDIENCE
    max_age_s: int = MAX_AGE_S
    clock: Callable[[], float] = time.time
    _seen: dict[str, float] = field(default_factory=dict)  # nonce -> time it can be forgotten
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def verify(self, request: dict) -> Check:
        try:
            return self._verify(request)
        except Exception:  # fail closed, never leak a stack trace into the reason
            return Check(False, "request signature unreadable")

    def _verify(self, request: dict) -> Check:
        auth = request.get(AUTH_KEY)
        if not isinstance(auth, dict) or set(auth) != AUTH_FIELDS or auth["alg"] != "Ed25519":
            return Check(False, "request is not signed")
        kid, aud, ts, nonce, sig = auth["kid"], auth["aud"], auth["ts"], auth["nonce"], auth["sig"]
        if not (isinstance(kid, str) and isinstance(aud, str) and isinstance(nonce, str)
                and isinstance(ts, int) and not isinstance(ts, bool) and NONCE.match(nonce)):
            return Check(False, "request signature malformed")
        sender = request.get("sender")
        pinned = self.pins.get(sender) if isinstance(sender, str) else None
        if pinned is None:
            return Check(False, f"no pinned Agent Card for sender '{str(sender)[:40]}'")
        if not hmac.compare_digest(kid, fingerprint(pinned)):
            return Check(False, f"signed with another key: it does not match the {sender}'s Agent Card")
        body = {k: v for k, v in request.items() if k != AUTH_KEY}
        try:
            Ed25519PublicKey.from_public_bytes(pinned).verify(_unb64(sig), _signed_bytes(body, kid, aud, ts, nonce))
        except (InvalidSignature, ValueError):
            return Check(False, f"signature does not match the {sender}'s Agent Card: request forged or modified")
        if aud != self.audience:
            return Check(False, f"signed for audience '{aud[:40]}', not '{self.audience}'")
        now = self.clock()
        if abs(now - ts) > self.max_age_s:
            return Check(False, f"timestamp outside the {self.max_age_s} s window: stale or from the future")
        with self._lock:
            for n, forget_at in list(self._seen.items()):
                if forget_at < now:
                    del self._seen[n]
            if nonce in self._seen:
                return Check(False, "nonce already used: replayed request")
            # Remember until the timestamp check alone would refuse it.
            self._seen[nonce] = ts + self.max_age_s + 1
        return Check(True, f"signature valid against the {sender}'s pinned Agent Card, fresh nonce")


_default: Verifier | None = None
_default_lock = threading.Lock()


def default_verifier() -> Verifier:
    """Dana's verifier: pins the insurer's and the expert's public keys, read once from its `.pub` file."""
    global _default
    with _default_lock:
        if _default is None:
            _default = Verifier(pins={"insurer": public_key_bytes("insurer"), "expert": public_key_bytes("expert")})
        return _default


def verify(request: dict) -> Check:
    return default_verifier().verify(request)
