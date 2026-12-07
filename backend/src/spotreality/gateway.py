"""The gateway: the only exit. Deterministic, no LLM decides anything here.

Ten steps per request (README, "The gateway"). Any error refuses the request: fail closed.
Spike-dependent parts call ports.py (simulated until P1, P3, P5 replace them).
TODO(P2, spike S5): step 5's mandate check moves to OPA (policy/gateway.rego).
"""

import json
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from . import catalogue, mandate, ports
from .events import EventBus

VAULT_PATH = Path(__file__).with_name("vault.json")
REQUEST_KEYS = {"request_id", "sender", "items", "note", "mandate", "module"}
MAX_NOTE = 500


def load_vault() -> dict:
    data = json.loads(VAULT_PATH.read_text())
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


class MandateError(ValueError):
    pass


@dataclass
class _Pending:
    item: str
    derived_item: str


@dataclass
class Gateway:
    bus: EventBus
    vault: dict = field(default_factory=load_vault)
    mandate: Mandate | None = None
    leaks: int = 0
    blocked: int = 0
    pending: dict[tuple[str, str], _Pending] = field(default_factory=dict)

    # --- Mandate (Dana's phone) --------------------------------------------------------

    def draft(self, purpose: str, requested: list[str]) -> dict:
        """The Guard's draft: expected items pre-ticked, unexpected ones flagged."""
        expected = ports.expected(purpose)
        if not expected:
            raise MandateError(f"unknown purpose: {purpose}")
        payload = {
            "purpose": purpose,
            "expected": sorted(expected),
            "requested": sorted(set(requested)),
            "unexpected": sorted(set(requested) - expected - _derivable_into(expected)),
            "reserved_for_expert": sorted(catalogue.RESERVED_FOR_EXPERT),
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
        if purpose not in catalogue.PURPOSE_TEMPLATES:
            raise MandateError(f"unknown purpose: {purpose}")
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
        self.bus.clear()
        self.bus.publish("control.reset", {})
        self._publish_counter()

    # --- A request from the insurer ----------------------------------------------------

    def handle(self, request: dict) -> dict:
        rid = str(request.get("request_id") or uuid.uuid4().hex[:12])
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
        signature = ports.verify_mandate(request.get("mandate") or {}, request)
        if not signature.ok:
            return self._refuse_all(rid, 2, "mandate_signature", signature.reason, items)
        self._step(rid, 2, "mandate_signature", "pass", signature.reason)

        # Step 3: revocation (Dana's deny list) and the expiry she signed.
        token = request.get("mandate")
        inactive = mandate.authority().check_active(token, time.time())
        if inactive:
            return self._refuse_all(rid, 3, "revocation_and_expiry", inactive, items)
        self._step(rid, 3, "revocation_and_expiry", "pass", "mandate active")

        # Step 4: request budget.
        if m.used >= m.budget:
            return self._refuse_all(rid, 4, "budget", "request budget exhausted", items)
        m.used += 1
        self._step(rid, 4, "budget", "pass", f"request {m.used} of {m.budget}")

        # Step 5: mandate and Guard, item by item. What the token grants this sender's role, per Biscuit.
        granted = mandate.authority().granted(token, request["sender"], time.time())
        expected = ports.expected(m.purpose)
        passed, derive, withheld, refused = [], [], [], []
        for item in items:
            label = catalogue.PURPOSE_LABELS.get(m.purpose, m.purpose)
            if item in granted:
                passed.append(item)
                self._step(rid, 5, "mandate_and_guard", "pass", "in the mandate", item)
            elif item in catalogue.RESERVED_FOR_EXPERT:
                refused.append(item)
                self._step(rid, 5, "mandate_and_guard", "refuse", "reserved for the expert (assessor)", item)
            elif _derived(item) in m.items:
                derive.append(item)
                self._step(rid, 5, "mandate_and_guard", "derive", f"only {_derived(item)} is in the mandate", item)
            elif item in expected and item not in catalogue.NEVER:
                withheld.append(item)
                self._step(rid, 5, "mandate_and_guard", "ask", "expected for this purpose: waiting for Dana", item)
            else:
                refused.append(item)
                reason = f"not expected for a {label}" + (", and never shared" if item in catalogue.NEVER else "")
                self.bus.publish("guard.alert", {"request_id": rid, "item": item, "purpose": m.purpose, "reason": reason})
                self._step(rid, 5, "mandate_and_guard", "refuse", reason, item)

        # Step 6: build the answer from the vault, field by field, without any LLM.
        fields = {item: self.vault[item] for item in passed}
        self._step(rid, 6, "build_answer", "pass", f"{len(fields)} field(s) built from the vault, no LLM")

        if "module" in request:
            result = ports.run_module(str(request["module"]), fields)
            payload = {"request_id": rid, "module": str(request["module"]), "verdict": result.verdict, "reason": result.reason}
            if result.output is not None:
                payload["output"] = result.output
                fields["estimate"] = result.output
            self.bus.publish("sandbox.result", payload)

        # Step 7: Inspector. Proposes a derived item computed by code; Dana decides.
        for item in derive:
            d = catalogue.DERIVATIONS[item]
            self.pending[(rid, item)] = _Pending(item, d.derived_item)
            withheld.append(item)
            self.bus.publish("inspector.proposal", {"request_id": rid, "item": item, "derived_item": d.derived_item, "why": ports.explain_risk(item)})
            self._step(rid, 7, "inspector", "withhold", f"proposed {d.derived_item} to Dana", item)
        if not derive:
            self._step(rid, 7, "inspector", "pass", "nothing superfluous")

        # Step 8: the note writer sees ONLY the allowed fields.
        context = {k: v for k, v in fields.items() if catalogue.is_item(k)}
        self.bus.publish("llm.context", {"request_id": rid, "items": sorted(context), "note": note})
        note_answer = ports.write_note(context, note) if note else ""
        self._step(rid, 8, "note", "pass", "note answered from allowed items only" if note else "no note")

        return self._send(rid, fields, note_answer, withheld, refused, allowed=set(granted))

    def resolve(self, rid: str, item: str, accept: bool) -> dict:
        """Dana's answer to an Inspector proposal."""
        pending = self.pending.pop((rid, item), None)
        if pending is None:
            raise MandateError("no such proposal")
        self.bus.publish("inspector.resolved", {"request_id": rid, "item": item, "accepted": accept})
        if not accept:
            return self._send(rid, {}, "", [item], [], allowed=set(self.mandate.items) if self.mandate else set())
        value = catalogue.DERIVATIONS[item].compute(self.vault[item])
        return self._send(rid, {pending.derived_item: value}, "", [], [], allowed=set(self.mandate.items))

    # --- Steps 9 and 10 ----------------------------------------------------------------

    def _send(self, rid: str, fields: dict, note_answer: str, withheld: list, refused: list, allowed: set) -> dict:
        answer = {"request_id": rid, "fields": fields, "note_answer": note_answer,
                  "withheld": sorted(withheld), "refused": sorted(refused)}
        leaked = _leak_scan(answer, self.vault, allowed)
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
        safe_items = [i for i in items if isinstance(i, str) and catalogue.is_item(i)]
        if raw is not None:  # off-schema: show a sanitised request, never the raw text
            self.bus.publish("request.received", {"request_id": rid, "sender": str(raw.get("sender", "?"))[:40], "items": safe_items, "note": ""})
        self._step(rid, step, name, "refuse", reason)
        return self._send(rid, {}, "", [], safe_items, allowed=set())

    def _step(self, rid: str, step: int, name: str, verdict: str, reason: str, item: str | None = None) -> None:
        payload = {"request_id": rid, "step": step, "name": name, "verdict": verdict, "reason": reason}
        if item is not None:
            payload["item"] = item
        self.bus.publish("step.decided", payload)

    def _publish_counter(self) -> None:
        self.bus.publish("leaks.counter", {"count": self.leaks, "blocked": self.blocked})


def _derived(item: str) -> str | None:
    d = catalogue.DERIVATIONS.get(item)
    return d.derived_item if d else None


def _derivable_into(expected: frozenset[str]) -> set[str]:
    return {item for item, d in catalogue.DERIVATIONS.items() if d.derived_item in expected}


def _schema_problem(request: dict) -> str | None:
    if not isinstance(request, dict):
        return "request is not an object"
    extra = set(request) - REQUEST_KEYS
    if extra:
        return f"unknown field(s): {', '.join(sorted(extra))[:80]}"
    if not isinstance(request.get("sender"), str):
        return "missing sender"
    items = request.get("items")
    if not isinstance(items, list) or not items or not all(isinstance(i, str) for i in items):
        return "items must be a non-empty list of catalogue ids"
    unknown = [i for i in items if not catalogue.is_item(i)]
    if unknown:
        return "not in the catalogue: " + ", ".join(i[:40] for i in unknown[:3])
    note = request.get("note", "")
    if not isinstance(note, str) or len(note) > MAX_NOTE:
        return f"note must be text, at most {MAX_NOTE} characters"
    return None


def _leak_scan(answer: dict, vault: dict, allowed: set) -> list[str]:
    """Any vault value the mandate does not allow, found anywhere in what goes out."""
    outgoing = json.dumps(answer, ensure_ascii=False)
    leaked = []
    for item, value in vault.items():
        if item in allowed:
            continue
        if isinstance(value, str) and len(value) >= 6 and value in outgoing:
            leaked.append(item)
        elif isinstance(value, int) and not isinstance(value, bool) and value >= 10000 and str(value) in outgoing:
            leaked.append(item)
    return leaked
