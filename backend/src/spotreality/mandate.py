"""The mandate as a Biscuit token (ADR 0002): signed by Dana's root key, narrowable, never widenable.

Dana's gateway holds the Ed25519 root key (`Authority`). The insurer holds the token and may append
blocks of checks to narrow it (for the expert). The gateway checks it in three places:

- step 2, `verify`: Dana's signature, and every appended block only restricts (checks, no facts, no rules);
- step 3, `check_active`: the revocation deny list, then the expiry Dana signed;
- step 5, `granted`: the items the token lets this recipient role read, decided by Biscuit's Datalog.

Every error refuses: a function here returns a reason to refuse, or an empty set, never an exception.
"""

import base64
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path

from biscuit_auth import (Algorithm, AuthorizationError, AuthorizerBuilder, Biscuit, BiscuitBuilder, BlockBuilder, Fact,
                          KeyPair, PrivateKey, PublicKey, Rule)

from . import catalogue

ROOT_KEY_ENV = "SPOTREALITY_MANDATE_KEY"  # path to Dana's private root key (hex or PEM), never committed
TOKEN_FIELD = "biscuit"
MAX_TOKEN_CHARS = 8192
MAX_BLOCKS = 4  # Dana's block + up to 3 narrowings
EXPERT_ROLE = "expert"
_CHECK_PREFIXES = ("check if ", "check all ", "reject if ")

# Who may read what is decided inside Dana's signed block, not by the verifier: the role condition travels.
_AUTHORITY_RULES = 'readable($i) <- right($i);\nreadable($i) <- reserved($i), role("expert");'


class MandateKeyError(RuntimeError):
    """The root key path is set but unusable: Dana's side must not start with a key it did not choose."""


class Authority:
    """Dana's gateway: the root key that signs mandates and the deny list of revoked ones."""

    def __init__(self, keypair: KeyPair | None = None) -> None:
        self._keypair = keypair or KeyPair()
        self._denied: set[str] = set()
        self._lock = threading.Lock()

    @classmethod
    def from_env(cls) -> "Authority":
        path = os.environ.get(ROOT_KEY_ENV)
        if not path:
            return cls()  # demo default: a fresh key per process, lives in memory only
        try:
            text = Path(path).read_text().strip()
            key = PrivateKey.from_pem(text) if text.startswith("-----BEGIN") else PrivateKey.from_bytes(bytes.fromhex(text), Algorithm.Ed25519)
            return cls(KeyPair.from_private_key(key))
        except Exception as e:  # noqa: BLE001  fail closed on any key problem
            raise MandateKeyError(f"{ROOT_KEY_ENV}={path}: cannot load Dana's root key ({type(e).__name__})") from None

    @property
    def public_key_hex(self) -> str:
        return self._keypair.public_key.to_bytes().hex()

    # --- Dana ---------------------------------------------------------------------------

    def mint(self, *, mandate_id: str, recipient: str, purpose: str, items: frozenset[str] | set[str],
             reserved: frozenset[str] | set[str], expires_at: float) -> str:
        """Dana signs: allowed items, purpose, recipient, expiry, and the items reserved to the expert role."""
        for item in set(items) | set(reserved):
            if not catalogue.is_item(item) or item in catalogue.NEVER:
                raise ValueError(f"cannot go in a mandate: {item}")
        if not set(reserved) <= catalogue.RESERVED_FOR_EXPERT:
            raise ValueError("only the catalogue's expert items can be reserved to the expert")
        expiry = datetime.fromtimestamp(expires_at, tz=timezone.utc)
        builder = BiscuitBuilder(
            "mandate_id({id}); purpose({purpose}); recipient({recipient}); expires_at({exp});\n"
            "check if time($t), $t <= {exp};",
            {"id": mandate_id, "purpose": purpose, "recipient": recipient, "exp": expiry})
        for item in sorted(items):
            builder.add_fact(Fact("right({i})", {"i": item}))
        for item in sorted(reserved):
            builder.add_fact(Fact("reserved({i})", {"i": item}))
        builder.add_code(_AUTHORITY_RULES)
        return builder.build(self._keypair.private_key).to_base64()

    def revoke(self, token: str) -> None:
        """Deny Dana's block: the token and every mandate narrowed from it are revoked together."""
        parsed = self._parse(token)
        if parsed is None:
            raise ValueError("not a mandate signed by Dana")
        with self._lock:
            self._denied.add(parsed.revocation_ids[0])

    # --- The gateway's checks -----------------------------------------------------------

    def verify(self, mandate: object) -> str | None:
        """Step 2. None if Dana signed it and every appended block only restricts; else the reason to refuse."""
        token = _token_of(mandate)
        if token is None:
            return "no mandate token in the request"
        parsed = self._parse(token)
        if parsed is None:
            return "mandate signature invalid: not signed by Dana, or modified after she signed it"
        if parsed.block_count() > MAX_BLOCKS:
            return "mandate refused: too many attenuation blocks"
        for index in range(1, parsed.block_count()):
            if not _only_checks(parsed.block_source(index)):
                return "mandate widened: an attenuation block tries to add rights, and attenuation can only restrict"
        return None

    def check_active(self, mandate: object, now: float) -> str | None:
        """Step 3. None if not revoked and not expired; else the reason to refuse."""
        token = _token_of(mandate)
        parsed = self._parse(token) if token else None
        if parsed is None:
            return "mandate unreadable"
        with self._lock:
            if any(rid in self._denied for rid in parsed.revocation_ids):
                return "mandate revoked by Dana"
        try:
            found = AuthorizerBuilder("allow if true;").build(parsed).query(Rule("e($e) <- expires_at($e)"))
            expiry = found[0].terms[0] if len(found) == 1 else None
        except Exception:  # noqa: BLE001
            expiry = None
        if not isinstance(expiry, datetime):
            return "mandate has no expiry signed by Dana"
        if datetime.fromtimestamp(now, tz=timezone.utc) > expiry:
            return "mandate expired"
        return None

    def granted(self, mandate: object, role: str, now: float) -> frozenset[str]:
        """Step 5. The catalogue items this token lets a recipient of `role` read now, one Biscuit check per item."""
        token = _token_of(mandate)
        parsed = self._parse(token) if token else None
        if parsed is None or self.verify(mandate) is not None:
            return frozenset()
        when = datetime.fromtimestamp(now, tz=timezone.utc)
        allowed = set()
        for item in catalogue.ITEMS:
            try:
                authorizer = AuthorizerBuilder("role({role}); item({item}); time({now});\n"
                                               "allow if item($i), readable($i);",
                                               {"role": role, "item": item, "now": when}).build(parsed)
                authorizer.authorize()
            except (AuthorizationError, Exception):  # noqa: BLE001  any failure: not granted
                continue
            allowed.add(item)
        return frozenset(allowed - catalogue.NEVER)

    # --- Task mandates (tasks.py): the same token for any purpose, items from the personal-data vocabulary ----

    def mint_task(self, *, mandate_id: str, recipient: str, purpose: str, items: set[str], never: set[str],
                  expires_at: float) -> str:
        """Dana signs a mandate for one task of her own AI: these items, for this site, until then."""
        for item in items:
            if not isinstance(item, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,40}", item) or item in never:
                raise ValueError(f"cannot go in a task mandate: {item!r}")
        expiry = datetime.fromtimestamp(expires_at, tz=timezone.utc)
        builder = BiscuitBuilder(
            "mandate_id({id}); purpose({purpose}); recipient({recipient}); expires_at({exp}); kind(\"task\");\n"
            "check if time($t), $t <= {exp};",
            {"id": mandate_id, "purpose": purpose[:200], "recipient": recipient, "exp": expiry})
        for item in sorted(items):
            builder.add_fact(Fact("right({i})", {"i": item}))
        builder.add_code(_AUTHORITY_RULES)
        return builder.build(self._keypair.private_key).to_base64()

    def granted_items(self, mandate: object, candidates: list[str], recipient: str, now: float) -> frozenset[str]:
        """The candidates this task token grants to `recipient` now: one Biscuit authorization per item, which also
        checks the signature, every appended block, the expiry and the recipient Dana signed for."""
        token = _token_of(mandate)
        parsed = self._parse(token) if token else None
        if parsed is None or self.verify(mandate) is not None or self.check_active(mandate, now) is not None:
            return frozenset()
        when = datetime.fromtimestamp(now, tz=timezone.utc)
        allowed = set()
        for item in candidates:
            try:
                AuthorizerBuilder("role(\"agent\"); item({item}); time({now}); site({site});\n"
                                  "allow if item($i), readable($i), site($s), recipient($s);",
                                  {"item": item, "now": when, "site": recipient}).build(parsed).authorize()
            except Exception:  # noqa: BLE001  any failure: not granted
                continue
            allowed.add(item)
        return frozenset(allowed)

    def _parse(self, token: str) -> Biscuit | None:
        try:
            return Biscuit.from_base64(token, self._keypair.public_key)
        except Exception:  # noqa: BLE001  bad base64, bad signature, wrong key: all the same refusal
            return None


# --- The holder's side (the insurer) ----------------------------------------------------

def attenuate(token: str, public_key_hex: str, items: list[str]) -> str:
    """Narrow a mandate for the expert: only these items, only for the expert role. Rights can only shrink."""
    if not items or not all(catalogue.is_item(i) for i in items):
        raise ValueError("attenuation lists catalogue items one by one")
    block = BlockBuilder("check if role({role});\ncheck if item($i), {items}.contains($i);",
                         {"role": EXPERT_ROLE, "items": set(items)})
    return _held(token, public_key_hex).append(block).to_base64()


def widen_attempt(token: str, public_key_hex: str, item: str) -> str:
    """The attack of the "widen" preset: append a block that claims one more right. Verification refuses it."""
    return _held(token, public_key_hex).append(BlockBuilder("right({i});", {"i": item})).to_base64()


def authority_source(token: str, public_key_hex: str) -> str:
    """Dana's signed block, as Datalog: what the mandate says, readable by anyone holding her public key."""
    return _held(token, public_key_hex).block_source(0)


def _held(token: str, public_key_hex: str) -> Biscuit:
    return Biscuit.from_base64(token, PublicKey.from_bytes(bytes.fromhex(public_key_hex), Algorithm.Ed25519))


# --- Helpers ----------------------------------------------------------------------------

def decode(token: str) -> bytes:
    return base64.urlsafe_b64decode(token + "=" * (-len(token) % 4))


def encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode()


def _token_of(mandate: object) -> str | None:
    if not isinstance(mandate, dict) or set(mandate) != {TOKEN_FIELD}:
        return None
    token = mandate[TOKEN_FIELD]
    if not isinstance(token, str) or not token or len(token) > MAX_TOKEN_CHARS:
        return None
    return token


def _only_checks(source: str) -> bool:
    """An attenuation block may hold checks only. Facts or rules there are an attempt to add rights."""
    lines = [line for line in source.splitlines() if line.strip()]
    return bool(lines) and all(line.startswith(_CHECK_PREFIXES) for line in lines)


_AUTHORITY: Authority | None = None
_AUTHORITY_LOCK = threading.Lock()


def authority() -> Authority:
    """The process's authority: Dana's side has one root key, created at first use (or loaded from the env)."""
    global _AUTHORITY
    with _AUTHORITY_LOCK:
        if _AUTHORITY is None:
            _AUTHORITY = Authority.from_env()
        return _AUTHORITY
