"""The gateway: the only exit. Deterministic, no LLM decides anything here.

Ten steps per request (README, "The gateway"). Any error refuses the request: fail closed.
Spike-dependent parts call ports.py (simulated until P1, P3, P5 replace them).
Step 5 is decided by OPA (policy/gateway.rego via policy.py): if OPA fails, every item is refused.
"""

import base64
import binascii
import codecs
import html
import json
import math
import re
import threading
import time
import unicodedata
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

from . import catalogue, guard, llm, mandate, ports
from .events import EventBus
from .policy import ItemDecision, MandateView, OpaPolicy

VAULT_PATH = Path(__file__).with_name("vault.json")
REQUEST_KEYS = {"request_id", "sender", "items", "note", "mandate", "module", "auth"}  # auth: identity.py
MAX_NOTE = 500
MAX_ITEMS = len(catalogue.ITEMS)  # a request lists each catalogue item at most once
ID_PATTERN = re.compile(r"^[A-Za-z0-9_.:-]{1,64}\Z")  # request_id, sender and module: short ids, nothing else
# Aggregation budget (step 4), per mandate. Typed items and fixed derivations already stop the classic
# "twenty yes/no questions" mosaic; what is left is repetition and probing, and both are capped here.
READS_PER_ITEM = 3  # an allowed item is answered at most 3 times: asking again adds nothing for an honest insurer
PROBE_LIMIT = 5     # after 5 items refused at step 5, the insurer is probing: the exchange stops


def load_vault() -> dict:
    data = json.loads(VAULT_PATH.read_text(encoding="utf-8"))
    data.pop("_comment", None)
    return data


@dataclass
class Mandate:
    mandate_id: str
    recipient: str
    purpose: str
    items: frozenset[str]
    reserved_for_expert: frozenset[str]
    expires_at: float
    budget: int
    token: str = ""  # the Biscuit Dana signed (base64); the insurer fetches it at GET /a2a/mandate
    used: int = 0
    revoked: bool = False
    reads_per_item: int = READS_PER_ITEM
    probe_limit: int = PROBE_LIMIT
    reads: dict[str, int] = field(default_factory=dict)
    probes: int = 0
    asked: set[str] = field(default_factory=set)  # items the Inspector or a new topic already put to Dana
    declined: set[str] = field(default_factory=set)  # new topics Dana refused: answered "Dana declined" from then on


class MandateError(ValueError):
    pass


@dataclass
class _Pending:
    item: str
    derived_item: str
    mandate_id: str = ""


@dataclass
class _Topic:
    """A late item the insurer asked for: expected for the purpose, but not in what Dana signed."""
    item: str
    mandate_id: str


@dataclass
class Gateway:
    bus: EventBus
    vault: dict = field(default_factory=load_vault)
    mandate: Mandate | None = None
    leaks: int = 0
    blocked: int = 0
    pending: dict[tuple[str, str], _Pending] = field(default_factory=dict)
    topics: dict[tuple[str, str], _Topic] = field(default_factory=dict)
    policy: OpaPolicy = field(default_factory=OpaPolicy)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    # --- Mandate (Dana's phone) --------------------------------------------------------

    def draft(self, purpose: str | None, requested: list[str], intent: str | None = None) -> dict:
        """The Guard's draft: expected items pre-ticked, unexpected ones flagged.

        A known purpose uses the frozen template (source "template"). An unknown purpose is refused, unless Dana
        gave a free-text intent: then the live Guard proposes the expected items (source "llm", or "rules" with an
        empty list when the LLM is down) and the proposal becomes a run-time purpose."""
        if not all(isinstance(i, str) and catalogue.is_item(i) for i in requested):
            raise MandateError("requested items must be catalogue ids")
        source = "template"
        if purpose in catalogue.PURPOSES:
            expected = ports.expected(purpose)
        elif intent and intent.strip():
            proposed, source = guard.propose(intent)
            try:
                purpose = guard.register_custom(intent, proposed)
            except ValueError as e:
                raise MandateError(str(e))
            expected = ports.expected(purpose)
        else:
            raise MandateError(f"unknown purpose: {purpose}")
        payload = {
            "purpose": purpose,
            "expected": sorted(expected),
            "requested": sorted(set(requested)),
            "unexpected": sorted(set(requested) - expected - _derivable_into(expected)),
            "reserved_for_expert": sorted(catalogue.RESERVED_FOR_EXPERT),
            "source": source,
        }
        self.bus.publish("mandate.drafted", payload)
        return payload

    def sign(self, purpose: str, items: list[str], recipient: str = "insurer",
             ttl_s: float = 48 * 3600, budget: int = 20) -> Mandate:
        for item in items:
            if "*" in item:
                raise MandateError("a mandate lists its items one by one: no wildcard")
            if not catalogue.is_item(item):
                raise MandateError(f"not in the catalogue: {item}")
            if item in catalogue.NEVER:
                raise MandateError(f"never shareable: {item}")
        if purpose not in catalogue.PURPOSES:
            raise MandateError(f"unknown purpose: {purpose}")
        for item in items:
            if item in catalogue.never_in_scope(purpose):
                raise MandateError(f"never shared for this purpose: {item}")
        if self.mandate is not None:  # a new mandate replaces the old one: its token must stop working
            mandate.authority().revoke(self.mandate.token)
        self.mandate = Mandate(
            mandate_id=uuid.uuid4().hex[:12],
            recipient=recipient,
            purpose=purpose,
            items=frozenset(items) - catalogue.RESERVED_FOR_EXPERT,
            reserved_for_expert=frozenset(items) & catalogue.RESERVED_FOR_EXPERT,
            expires_at=time.time() + ttl_s,
            budget=budget,
        )
        m = self.mandate
        m.token = mandate.authority().mint(mandate_id=m.mandate_id, recipient=m.recipient, purpose=m.purpose,
                                           items=m.items, reserved=m.reserved_for_expert, expires_at=m.expires_at)
        self.bus.publish("mandate.signed", {
            "mandate_id": m.mandate_id, "recipient": m.recipient, "purpose": m.purpose,
            "items": sorted(m.items), "reserved_for_expert": sorted(m.reserved_for_expert),
            "expires_at": m.expires_at, "budget": m.budget,
        })
        return m

    def revoke(self) -> None:
        if self.mandate is None:
            raise MandateError("no mandate to revoke")
        mandate.authority().revoke(self.mandate.token)
        self.mandate.revoked = True
        self.bus.publish("mandate.revoked", {"mandate_id": self.mandate.mandate_id})

    def reset(self) -> None:
        if self.mandate is not None:
            mandate.authority().revoke(self.mandate.token)
        self.mandate = None
        self.leaks = self.blocked = 0
        self.pending.clear()
        self.topics.clear()
        self.bus.clear()
        self.bus.publish("control.reset", {})
        self._publish_counter()

    # --- A request from the insurer ----------------------------------------------------

    def handle(self, request: dict) -> dict:
        """Fail closed: any error inside the ten steps refuses the whole request."""
        raw_id = request.get("request_id") if isinstance(request, dict) else None
        rid = raw_id if isinstance(raw_id, str) and ID_PATTERN.match(raw_id) else uuid.uuid4().hex[:12]
        self._last_step = (1, "schema_and_sender")
        try:
            return self._handle(request, rid)
        except Exception:
            items = request.get("items") if isinstance(request, dict) else None
            step, name = self._last_step
            return self._refuse_all(rid, step, name, "an error occurred: refused (fail closed)",
                                    items if isinstance(items, list) else [])

    def _handle(self, request: dict, rid: str) -> dict:
        if not isinstance(request, dict):
            return self._refuse_all(rid, 1, "schema_and_sender", "request is not an object", [], {})
        items = request.get("items")
        note = request.get("note", "")

        # Step 1: schema and sender. Off-schema is rejected, never cleaned.
        problem = _schema_problem(request)
        if problem:
            return self._refuse_all(rid, 1, "schema_and_sender", problem, items if isinstance(items, list) else [], request)
        self.bus.publish("request.received", {"request_id": rid, "sender": request["sender"], "items": items, "note": note})
        sender = ports.verify_sender(request)
        if not sender.ok:
            return self._refuse_all(rid, 1, "schema_and_sender", sender.reason, items)
        self._step(rid, 1, "schema_and_sender", "pass", sender.reason)

        # Step 2: mandate signature.
        m = self.mandate
        if m is None:
            return self._refuse_all(rid, 2, "mandate_signature", "no mandate signed by Dana", items)
        if request.get("mandate") is None:
            return self._refuse_all(rid, 2, "mandate_signature", "no mandate attached to the request", items)
        # The recipient, or the expert it narrowed its token to (Biscuit then grants the expert the reserved items only).
        if request["sender"] not in (m.recipient, "expert"):
            return self._refuse_all(rid, 2, "mandate_signature", f"the mandate was signed for {m.recipient}, not for this sender", items)
        signature = ports.verify_mandate(request["mandate"], request)
        if not signature.ok:
            return self._refuse_all(rid, 2, "mandate_signature", signature.reason, items)
        self._step(rid, 2, "mandate_signature", "pass", signature.reason)

        # Step 3: revocation (Dana's deny list) and the expiry she signed.
        token = request.get("mandate")
        inactive = mandate.authority().check_active(token, time.time())
        if inactive:
            return self._refuse_all(rid, 3, "revocation_and_expiry", inactive, items)
        self._step(rid, 3, "revocation_and_expiry", "pass", "mandate active")

        # Step 4: request budget and aggregation budget. Check and spend in one go, even under concurrent requests.
        with self._lock:
            refusal = _budget_problem(m, items)
            if refusal is None:
                m.used += 1
                for item in set(items) & m.items:
                    m.reads[item] = m.reads.get(item, 0) + 1
        if refusal:
            return self._refuse_all(rid, 4, "budget", refusal, items)
        self._step(rid, 4, "budget", "pass", f"request {m.used} of {m.budget}")

        # Step 5: mandate and Guard, item by item. Biscuit says what the signed token grants this sender's role;
        # OPA (policy/gateway.rego) decides on that basis; OPA down = all refused.
        granted = mandate.authority().granted(token, request["sender"], time.time())
        view = MandateView(m.purpose, request["sender"], frozenset(granted), m.reserved_for_expert, m.revoked)
        decisions = self.policy.decide(view, items)
        passed, derive, withheld, refused = [], [], [], []
        for item in items:
            d = decisions[item]
            if d.verdict == "pass" and item not in granted:  # both the policy and the signed token must agree
                d = ItemDecision("refuse", "not granted by the signed mandate", False)
            if d.verdict == "derive" and item in m.asked:  # the Inspector asks Dana once per mandate (red team)
                d = ItemDecision("withhold", "Dana was already asked about this item", False)
            if d.verdict == "ask" and item in m.declined:
                d = ItemDecision("refuse", "Dana declined", False)
            elif d.verdict == "ask" and (item in m.asked or item in catalogue.NEVER or item in catalogue.RESERVED_FOR_EXPERT):
                d = ItemDecision("withhold", "Dana was already asked about this item", False)
            if d.verdict == "refuse":
                m.probes += 1  # aggregation budget: refused items count as probes (step 4)
            {"pass": passed, "derive": derive, "ask": withheld, "withhold": withheld, "refuse": refused}[d.verdict].append(item)
            if d.alert:
                self.bus.publish("guard.alert", {"request_id": rid, "item": item, "purpose": m.purpose, "reason": d.reason})
            self._step(rid, 5, "mandate_and_guard", d.verdict, d.reason, item)
            if d.verdict == "ask":  # a new topic: hold the item, Dana may extend her mandate (mirrors the Inspector)
                self.topics[(rid, item)] = _Topic(item, m.mandate_id)
                m.asked.add(item)
                why = ("This was not predicted for this purpose and looks unusual: share it?" if d.unexpected else
                       "It is expected for this purpose but was not in what Dana signed.")
                self.bus.publish("topic.proposal", {"request_id": rid, "item": item, "why": why})

        # Step 6: build the answer from the vault, field by field, without any LLM.
        fields = {item: self._value(item) for item in passed}
        self._step(rid, 6, "build_answer", "pass", f"{len(fields)} field(s) built from the vault, no LLM")

        if "module" in request:
            estimate = self._sandbox(rid, request["module"], fields, set(m.items))
            if estimate is not None:
                fields["estimate"] = estimate

        # Step 7: Inspector. Proposes a derived item computed by code; Dana decides.
        for item in derive:
            derived_item = catalogue.derived_for(item, m.items)
            if derived_item is None:  # cannot happen (OPA derives only when a derived form is signed): fail closed
                refused.append(item)
                continue
            self.pending[(rid, item)] = _Pending(item, derived_item, m.mandate_id)
            m.asked.add(item)
            withheld.append(item)
            self.bus.publish("inspector.proposal", {"request_id": rid, "item": item, "derived_item": derived_item, "why": ports.explain_risk(item, m.purpose, "he")})
            self._step(rid, 7, "inspector", "withhold", f"proposed {derived_item} to Dana ({_path('inspector')})", item)
        if not derive:
            self._step(rid, 7, "inspector", "pass", "nothing superfluous")

        # Step 8: the note writer sees ONLY the allowed fields.
        context = {k: v for k, v in fields.items() if catalogue.is_item(k)}
        self.bus.publish("llm.context", {"request_id": rid, "items": sorted(context), "note": note})
        note_answer = ports.write_note(context, note) if note else ""
        self._step(rid, 8, "note", "pass", f"note answered from allowed items only ({_path('note')})" if note else "no note")

        # Dana may have revoked (or replaced) the mandate while the note writer was running.
        if self.mandate is not m or m.revoked or time.time() > m.expires_at:
            return self._refuse_all(rid, 3, "revocation_and_expiry", "mandate revoked or replaced during the request", items)
        return self._send(rid, fields, note_answer, withheld, refused, allowed=set(granted), known=note)

    def resolve(self, rid: str, item: str, accept: bool) -> dict:
        """Dana's answer to an Inspector proposal."""
        pending = self.pending.pop((rid, item), None)
        if pending is None:
            raise MandateError("no such proposal")
        self.bus.publish("inspector.resolved", {"request_id": rid, "item": item, "accepted": accept})
        m = self.mandate
        if m is None or m.mandate_id != pending.mandate_id or m.revoked or time.time() > m.expires_at:
            self._step(rid, 3, "revocation_and_expiry", "refuse", "the mandate is no longer active: nothing is sent", item)
            return self._send(rid, {}, "", [item], [], allowed=set())
        if not accept:
            return self._send(rid, {}, "", [item], [], allowed=set(self.mandate.items) if self.mandate else set())
        value = catalogue.DERIVED[pending.derived_item].compute(self.vault[item])
        return self._send(rid, {pending.derived_item: value}, "", [], [], allowed=set(self.mandate.items))

    def extend(self, rid: str, item: str, accept: bool) -> dict:
        """Dana's answer to a new topic. Accept: a NEW mandate (old items + this one, same recipient, purpose,
        expiry and budget) is signed and the old token revoked, and the item is answered at once on Dana's
        stream, as for the Inspector. The insurer reads it with its next request: it re-fetches the token
        at GET /a2a/mandate, and the old one is revoked. Refuse: the item is refused, counted as a probe."""
        topic = self.topics.get((rid, item))
        if topic is None:
            raise MandateError("no such proposal")
        topic_purpose = self.mandate.purpose if self.mandate else ""
        if (item in catalogue.NEVER or item in catalogue.RESERVED_FOR_EXPERT or item in catalogue.never_in_scope(topic_purpose)
                or not (item in self.vault or item in catalogue.DERIVED)):
            raise MandateError(f"cannot be added to a mandate: {item}")
        self.topics.pop((rid, item))
        self.bus.publish("topic.resolved", {"request_id": rid, "item": item, "accepted": accept})
        old = self.mandate
        if old is None or old.mandate_id != topic.mandate_id or old.revoked or time.time() > old.expires_at:
            self._step(rid, 3, "revocation_and_expiry", "refuse", "the mandate is no longer active: nothing is sent", item)
            return self._send(rid, {}, "", [item], [], allowed=set())
        if not accept:
            old.declined.add(item)
            old.probes += 1
            self._step(rid, 5, "mandate_and_guard", "refuse", "Dana declined", item)
            return self._send(rid, {}, "", [], [item], allowed=set(old.items))
        new = Mandate(
            mandate_id=uuid.uuid4().hex[:12], recipient=old.recipient, purpose=old.purpose,
            items=old.items | {item}, reserved_for_expert=old.reserved_for_expert, expires_at=old.expires_at,
            budget=old.budget, used=old.used, reads_per_item=old.reads_per_item, probe_limit=old.probe_limit,
            reads={**old.reads, item: 1}, probes=old.probes, asked=set(old.asked), declined=set(old.declined))
        new.token = mandate.authority().mint(mandate_id=new.mandate_id, recipient=new.recipient, purpose=new.purpose,
                                             items=new.items, reserved=new.reserved_for_expert, expires_at=new.expires_at)
        mandate.authority().revoke(old.token)
        self.mandate = new
        self.bus.publish("mandate.extended", {
            "mandate_id": new.mandate_id, "previous_mandate_id": old.mandate_id, "item": item,
            "recipient": new.recipient, "purpose": new.purpose, "items": sorted(new.items),
            "reserved_for_expert": sorted(new.reserved_for_expert), "expires_at": new.expires_at, "budget": new.budget})
        self._step(rid, 5, "mandate_and_guard", "pass", "Dana signed an extended mandate for this item", item)
        return self._send(rid, {item: self._value(item)}, "", [], [], allowed=set(new.items))

    def release_held(self, items: list[str], holder: str) -> dict:
        """The holder of the mandate Dana signed (her own AI, on one site: tasks.py) reads items.

        Same decision path as a request from the insurer, minus step 1 (the holder is Dana's own agent, not a
        signed foreign sender): Biscuit signature (2), revocation and expiry (3), budget (4), OPA (5), values read
        from the vault by code (6), leak scan (9), log (10). Fail closed on any error."""
        rid = uuid.uuid4().hex[:12]
        items = [i for i in dict.fromkeys(items) if isinstance(i, str) and catalogue.is_item(i)]
        try:
            return self._release_held(rid, items, holder)
        except Exception:
            return self._refuse_all(rid, self._last_step[0], self._last_step[1], "an error occurred: refused (fail closed)", items)

    def _release_held(self, rid: str, items: list[str], holder: str) -> dict:
        self._last_step = (2, "mandate_signature")
        m = self.mandate
        if m is None or m.revoked:
            return self._refuse_all(rid, 2, "mandate_signature", "no active mandate signed by Dana", items)
        token = {"biscuit": m.token}
        signature = ports.verify_mandate(token, {})
        if not signature.ok:
            return self._refuse_all(rid, 2, "mandate_signature", signature.reason, items)
        self._step(rid, 2, "mandate_signature", "pass", signature.reason)
        inactive = mandate.authority().check_active(token, time.time())
        if inactive:
            return self._refuse_all(rid, 3, "revocation_and_expiry", inactive, items)
        self._step(rid, 3, "revocation_and_expiry", "pass", "mandate active")
        with self._lock:
            refusal = _budget_problem(m, items)
            if refusal is None:
                m.used += 1
                for item in set(items) & m.items:
                    m.reads[item] = m.reads.get(item, 0) + 1
        if refusal:
            return self._refuse_all(rid, 4, "budget", refusal, items)
        self._step(rid, 4, "budget", "pass", f"request {m.used} of {m.budget}")
        granted = mandate.authority().granted(token, holder, time.time())
        view = MandateView(m.purpose, holder, frozenset(granted), m.reserved_for_expert, m.revoked)
        decisions = self.policy.decide(view, items)
        passed, withheld, refused = [], [], []
        for item in items:
            d = decisions[item]
            if d.verdict == "pass" and item not in granted:  # both the policy and the signed token must agree
                d = ItemDecision("refuse", "not granted by the signed mandate", False)
            (passed if d.verdict == "pass" else refused).append(item)
            self._step(rid, 5, "mandate_and_guard", d.verdict, d.reason, item)
        fields = {item: self._value(item) for item in passed}
        self._step(rid, 6, "build_answer", "pass", f"{len(fields)} field(s) built from the vault, no LLM")
        if self.mandate is not m or m.revoked or time.time() > m.expires_at:
            return self._refuse_all(rid, 3, "revocation_and_expiry", "mandate revoked or replaced during the request", items)
        return self._send(rid, fields, "", withheld, refused, allowed=set(granted))

    # --- Steps 9 and 10 ----------------------------------------------------------------

    def _send(self, rid: str, fields: dict, note_answer: str, withheld: list, refused: list, allowed: set,
              known: str = "") -> dict:
        answer = {"request_id": rid, "fields": fields, "note_answer": note_answer,
                  "withheld": sorted(withheld), "refused": sorted(refused)}
        leaked = _leak_scan(answer, self.vault, allowed, known)
        if leaked:
            self.blocked += 1
            self._step(rid, 9, "leak_scan", "refuse", f"blocked: {len(leaked)} value(s) outside the mandate")
            answer = {"request_id": rid, "fields": {}, "note_answer": "", "withheld": [],
                      "refused": sorted(set(fields) | set(withheld) | set(refused))}
        else:
            self._step(rid, 9, "leak_scan", "pass", "no value outside the mandate")
        self._step(rid, 10, "log", "pass", "logged")
        self.bus.publish("answer.sent", answer)
        self._publish_counter()
        return answer

    def _refuse_all(self, rid: str, step: int, name: str, reason: str, items: list, raw: dict | None = None) -> dict:
        safe_items = list(dict.fromkeys(i for i in items if isinstance(i, str) and catalogue.is_item(i)))[:MAX_ITEMS]
        if raw is not None:  # off-schema: show a sanitised request, never the raw text
            self.bus.publish("request.received", {"request_id": rid, "sender": _safe(str(raw.get("sender", "?"))[:40]), "items": safe_items, "note": ""})
        self._step(rid, step, name, "refuse", reason)
        return self._send(rid, {}, "", [], safe_items, allowed=set())

    def _step(self, rid: str, step: int, name: str, verdict: str, reason: str, item: str | None = None) -> None:
        self._last_step = (step, name)
        payload = {"request_id": rid, "step": step, "name": name, "verdict": verdict, "reason": reason}
        if item is not None:
            payload["item"] = item
        self.bus.publish("step.decided", payload)

    def _value(self, item: str):
        """A vault value, or a derived item Dana signed for, computed by code from its source."""
        if item in self.vault:
            return self.vault[item]
        derivation = catalogue.DERIVED[item]
        return derivation.compute(self.vault[derivation.source])

    def _sandbox(self, rid: str, module: str, inputs: dict, allowed: set) -> float | None:
        """Two-run check: the module runs on the allowed items only, then again with canary decoys for
        every other item. Data outside the mandate must not change the result; if it does, the result
        is withheld. Any error, odd output or vault value in the output is trapped (fail closed)."""
        verdict, output, reason = "trapped", None, "module failed: refused (fail closed)"
        try:
            first = ports.run_module(module, dict(inputs))
            if first.verdict != "ok":
                reason = str(first.reason)[:200]
            elif not _is_number(first.output):
                reason = "withheld: the module output is not a finite number"
            else:
                decoys = {i: f"canary-{uuid.uuid4().hex[:10]}" for i in catalogue.ITEMS if i not in inputs}
                second = ports.run_module(module, {**inputs, **decoys})
                if second.verdict != first.verdict or second.output != first.output:
                    reason = "withheld: the two runs differ, so the result depends on data outside the mandate"
                elif _leak_scan({"fields": {"estimate": first.output}}, self.vault, allowed):
                    reason = "withheld: the result matches a value outside the mandate"
                else:
                    verdict, output, reason = "ok", float(first.output), str(first.reason)[:200]
        except Exception:
            pass
        payload = {"request_id": rid, "module": module, "verdict": verdict, "reason": reason}
        if output is not None:
            payload["output"] = output
        self.bus.publish("sandbox.result", payload)
        return output

    def _publish_counter(self) -> None:
        self.bus.publish("leaks.counter", {"count": self.leaks, "blocked": self.blocked})


def _path(role: str) -> str:
    """Which path produced the last LLM-role text, for the screens (P5, llm.py)."""
    return "LLM" if llm.last_source(role) == "llm" else "scripted fallback"


def _derivable_into(expected: frozenset[str]) -> set[str]:
    return {d.source for d in catalogue.DERIVED.values() if d.derived_item in expected}


def _schema_problem(request: dict) -> str | None:
    if not isinstance(request, dict):
        return "request is not an object"
    extra = set(request) - REQUEST_KEYS
    if extra:
        return f"unknown field(s): {_safe(', '.join(sorted(map(str, extra))))[:80]}"
    rid = request.get("request_id")
    if rid is not None and not (isinstance(rid, str) and ID_PATTERN.match(rid)):
        return "request_id must be a short id: letters, digits, _ . : -"
    sender = request.get("sender")
    if not (isinstance(sender, str) and ID_PATTERN.match(sender)):
        return "sender must be a short id"
    items = request.get("items")
    if not isinstance(items, list) or not items or len(items) > MAX_ITEMS or not all(isinstance(i, str) for i in items):
        return f"items must be a non-empty list of at most {MAX_ITEMS} catalogue ids"
    unknown = [i for i in items if not catalogue.is_item(i)]
    if unknown:
        return "not in the catalogue: " + ", ".join(_safe(i[:40]) for i in unknown[:3])
    if len(set(items)) != len(items):
        return "each item may be listed only once"
    note = request.get("note", "")
    if not isinstance(note, str) or len(note) > MAX_NOTE:
        return f"note must be text, at most {MAX_NOTE} characters"
    if any(unicodedata.category(c)[0] == "C" and c not in "\n\r\t" for c in note):
        return "note must not contain control or invisible characters"
    if request.get("mandate") is not None and not isinstance(request["mandate"], dict):
        return "mandate must be a signed token object"
    if "module" in request and not (isinstance(request["module"], str) and ID_PATTERN.match(request["module"])):
        return "module must be a short id"
    return None


def _budget_problem(m: Mandate, items: list[str]) -> str | None:
    """Step 4 in plain words. None means the request may go on."""
    if m.used >= m.budget:
        return "request budget exhausted"
    if m.probes >= m.probe_limit:
        return (f"{m.probes} items asked outside the mandate: the insurer is probing, "
                "the exchange stops until Dana signs a new mandate")
    over = sorted(i for i in set(items) & m.items if m.reads.get(i, 0) >= m.reads_per_item)
    if over:
        return f"aggregation budget: {over[0]} was already answered {m.reads_per_item} times under this mandate"
    return None


def _is_number(x: object) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _safe(text: str) -> str:
    """Text from the outside shown on a screen: plain letters (Latin and Hebrew), digits and common punctuation only
    (React escapes what it renders); everything else, homoglyphs and control characters included, becomes '?'."""
    return re.sub(r"[^A-Za-z\u05d0-\u05ea0-9._*/ ,'’!?:;()\"-]", "?", text)


# --- Leak scan (step 9) ---------------------------------------------------------------------
# A value can go out disguised: spaced, re-cased, reversed, rot13, base64, hex, URL or HTML encoded,
# other digit scripts, Cyrillic lookalikes. Each outgoing text is compared under all these views.

_CONFUSABLES = str.maketrans("аеорсухіјѕһԁɡӏαονεκτιρ", "aeopcyxijshdglaovektip")
_DIGIT_RUN = re.compile(r"\d(?:[\d\s.,:/'_\-]*\d)?")
_B64_TOKEN = re.compile(r"[A-Za-z0-9+/_-]{8,}={0,2}")
_HEX_TOKEN = re.compile(r"(?:[0-9a-fA-F]{2}){4,}")


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold().translate(_CONFUSABLES)
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text if c.isalnum())


def _digit_runs(text: str) -> list[str]:
    """Digits grouped as written, separators dropped: '48 213,57' -> '4821357'."""
    text = unicodedata.normalize("NFKC", text)
    return ["".join(str(unicodedata.decimal(c)) for c in run if c.isdecimal()) for run in _DIGIT_RUN.findall(text)]


def _decoded(text: str):
    for token in _B64_TOKEN.findall(text):
        body = token.rstrip("=").replace("-", "+").replace("_", "/")
        try:
            yield base64.b64decode(body + "=" * (-len(body) % 4), validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            pass
    for token in _HEX_TOKEN.findall(text):
        try:
            yield bytes.fromhex(token).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            pass


def _variants(text: str, depth: int = 2) -> list[str]:
    out = [text, text[::-1], codecs.encode(text, "rot13"), unquote(text), html.unescape(text)]
    if depth:
        for decoded in _decoded(text):
            out += _variants(decoded, depth - 1)
    return out


def _texts(obj: object) -> list[str]:
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, bool) or obj is None:
        return []
    if isinstance(obj, (int, float)):
        return [json.dumps(obj)]
    if isinstance(obj, dict):
        return [t for v in obj.values() for t in _texts(v)]
    if isinstance(obj, (list, tuple)):
        return [t for v in obj for t in _texts(v)]
    return [str(obj)]


def _views(texts: list[str]) -> dict[str, str]:
    variants = [v for t in texts for v in _variants(t)]
    return {"norm": "\n".join(_norm(v) for v in variants),
            "digits": "\n".join(r for v in variants for r in _digit_runs(v))}


def _needles(value: object) -> list[tuple[str, str]]:
    if isinstance(value, bool) or value is None:
        return []
    text = str(value)
    found = [("digits", d) for d in _digit_runs(text) if len(d) >= 5]
    if len(_norm(text)) >= 6:
        found.append(("norm", _norm(text)))
    return found


def _leak_scan(answer: dict, vault: dict, allowed: set, known: str = "") -> list[str]:
    """Any vault value the mandate does not allow, found anywhere in what goes out, even disguised.

    The request_id is an echo of the insurer's own text, and `known` (its note) too: a value the insurer
    wrote itself is not a leak when it comes back. Blocking it would confirm a right guess (an oracle).
    """
    scanned = {k: v for k, v in answer.items() if k != "request_id"} if isinstance(answer, dict) else answer
    out = _views(_texts(scanned))
    seen = _views([known]) if known else {"norm": "", "digits": ""}
    leaked = []
    allowed_values = [vault[i] for i in allowed if i in vault]
    allowed_norms = [_norm(str(v)) for v in allowed_values if not isinstance(v, bool)]
    for item, value in vault.items():
        if item in allowed or value in allowed_values:  # an alias of an allowed item (same value) leaks nothing new
            continue
        # a value contained in an allowed one (a name inside the allowed e-mail address) reveals nothing more
        if len(_norm(str(value))) >= 6 and any(_norm(str(value)) in a for a in allowed_norms):
            continue
        if any(needle in out[kind] and needle not in seen[kind] for kind, needle in _needles(value)):
            leaked.append(item)
    return leaked
