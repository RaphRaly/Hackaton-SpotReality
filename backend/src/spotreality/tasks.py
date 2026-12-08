"""Tasks of Dana's own AI: "order me a family pizza with olives from Pizza Hut", on a real site, behind the gateway.

Dana's AI (Claude, Gemini... connected through MCP, see agent_mcp.py) does the task. It never holds her profile.

    1. start    The agent sends Dana's request and the site. The Guard guesses what such a task normally needs,
                from Dana's own words and the site's name only: no personal data, nothing written by the site.
    2. report   The agent sends what the site asks: the page's HTML (parsed here, preferred) or the field labels.
                Every field is compared with the Guard's guess by the form verifiers (forms.py).
    3. decide   Dana, on her own screen (owner token), accepts, sends less, types, refuses, or stops everything.
                Her yes becomes a Biscuit mandate signed by her gateway: these items, for this site, 15 minutes.
    4. release  The agent asks for the data. The gateway checks the agent's signature (pinned key, fresh nonce),
                the Biscuit (signature, appended blocks only restrict, expiry, revocation, recipient = this site),
                then OPA (policy/tasks.rego) item by item, reads the values from her profile, scans for leaks, and
                answers with a response signed for this request. Payment and secrets never leave: Dana pays herself.

What decides: code, the signed mandate and Dana. The LLM (if any) only proposes the Guard's guess for a task no
curated template covers; that guess only sorts questions into "normal" and "your call", it never releases a value.
Built on the meir/real-ai-insurer prototype, wired here into the team's Biscuit, OPA and identity code.
"""

from __future__ import annotations

import json
import re
import secrets
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from . import forms, identity, llm, mandate
from .gateway import _safe

POLICY_PATH = Path(__file__).resolve().parents[3] / "policy" / "tasks.rego"
QUERY = "data.spotreality.tasks.decisions"
AGENT = "dana_agent"  # the name of Dana's AI's key (identity: [a-z_]{1,32})
MANDATE_TTL_S = 15 * 60
READS = 3
MAX_TASKS = 100

# Never released to an agent, whatever is ticked: secrets and payment (Dana types them herself on the payment
# page), and where she sleeps and works.
NEVER = frozenset({k for k, v in forms.KINDS.items() if v.level == "secret"} | {"location_history"})

# --- Guard: what a task normally needs ---------------------------------------------------------------------------

# Curated purposes first: stable, reviewed. Matched on Dana's own words (EN / FR / HE).
CURATED = [
    (r"pizza|food|restaurant|deliver|takeaway|sushi|burger|wolt|10bis|livraison|commande|פיצה|אוכל|משלוח|מסעדה", "food_delivery"),
    (r"insurance claim|car claim|accident|sinistre|תביעה|תאונה|ביטוח", "car_insurance_claim"),
    (r"apartment|rent|lease|landlord|location d.appartement|appartement|דירה|שכירות", "rental_application"),
    (r"\bjob\b|apply|application|cv|resume|candidature|emploi|משרה|קורות חיים|עבודה", "job_application"),
    (r"\bgym\b|fitness|salle de sport|מכון כושר|חדר כושר", "gym_membership"),
    (r"doctor|clinic|appointment|medecin|rendez.vous|רופא|מרפאה|תור", "doctor_appointment"),
    (r"newsletter|subscribe|abonne|ניוזלטר|הרשמה לעדכונים", "newsletter_signup"),
    (r"\bbuy\b|order|purchase|shop|acheter|קנייה|הזמנה|לקנות", "online_purchase"),
]

GUARD_SYSTEM = ("You are the Guard of a personal-data gateway. You never see the user's data. Given the user's own "
                "request and the site's domain, list the personal data kinds a legitimate site normally needs to do "
                "it: the minimum. Prefer the smaller kind (given_name over full_name, city over street_address unless "
                "something is delivered). Reply with JSON only.")


@dataclass
class GuardGuess:
    purpose: forms.Purpose
    source: str  # "curated" | "llm" | "default"
    why: str


_guess_cache: dict[tuple[str, str], GuardGuess] = {}
_cache_lock = threading.Lock()


def guard(intent: str, site: str) -> GuardGuess:
    """The Guard's guess for this task. Cached: the same request on the same site gets the same template."""
    key = (forms.norm(intent), site)
    with _cache_lock:
        if key in _guess_cache:
            return _guess_cache[key]
    guess = _guess(intent, site)
    with _cache_lock:
        _guess_cache[key] = guess
    return guess


def _guess(intent: str, site: str) -> GuardGuess:
    text = forms.norm(intent) + " " + intent.casefold()
    for pattern, key in CURATED:
        if re.search(pattern, text):
            p = forms.PURPOSES[key]
            return GuardGuess(p, "curated", f"Reviewed template: {p.label.lower()}.")
    kinds = sorted(k for k in forms.KINDS if k not in NEVER)
    schema = {"type": "object", "required": ["expected", "why"], "additionalProperties": False, "properties": {
        "expected": {"type": "array", "maxItems": 8, "items": {"enum": kinds}},
        "why": {"type": "string", "maxLength": 200}}}
    answer = llm.complete_json("guard", GUARD_SYSTEM,
                               json.dumps({"request": intent[:300], "site": site, "kinds": kinds}, ensure_ascii=False),
                               schema)
    label = "Task: " + _safe(intent[:60])
    if answer.data and isinstance(answer.data.get("expected"), list):
        proposed = [k for k in answer.data["expected"] if isinstance(k, str) and k in forms.KINDS and k not in NEVER]
        # Code checks the proposal: special categories are never "normal" on an AI's word, they always ask Dana.
        expected = frozenset(k for k in proposed[:8] if forms.KINDS[k].level != "special")
        optional = {k: "the AI Guard thinks it may be needed; it is sensitive, so you decide" for k in proposed
                    if forms.KINDS[k].level == "special"}
        return GuardGuess(forms.Purpose(label, expected, optional), "llm",
                          "Proposed by the AI Guard (not reviewed): " + _safe(str(answer.data.get("why", ""))[:200]))
    return GuardGuess(forms.Purpose(label, frozenset(), {}), "default",
                      f"No template for this task and no AI Guard ({answer.reason}): every question asks you.")


# --- OPA, the release decision --------------------------------------------------------------------------------------

def opa_decide(items: list[str], granted: frozenset[str], site: str, recipient: str, active: bool,
               reads_left: int) -> dict[str, dict]:
    """policy/tasks.rego, one `opa eval`. Never raises: any failure refuses every item."""
    request = {"items": items, "granted": sorted(granted), "never": sorted(NEVER), "site": site,
               "recipient": recipient, "active": active, "reads_left": reads_left}
    try:
        # A relative name from the policy folder: on Windows OPA reads "C:\\..." in --data as a prefix.
        run = subprocess.run(["opa", "eval", "--format", "json", "--stdin-input", "--data", POLICY_PATH.name, QUERY],
                             input=json.dumps(request).encode(), capture_output=True, timeout=3.0, check=True,
                             cwd=POLICY_PATH.parent)
        value = json.loads(run.stdout)["result"][0]["expressions"][0]["value"]
        return {i: value[i] if isinstance(value.get(i), dict) and value[i].get("verdict") in ("pass", "refuse")
                else {"verdict": "refuse", "reason": "no decision"} for i in items}
    except Exception:  # noqa: BLE001  fail closed
        return {i: {"verdict": "refuse", "reason": "policy engine unavailable"} for i in items}


# --- Tasks -------------------------------------------------------------------------------------------------------------

def _agent_may_fill(row: dict) -> bool:
    """A visible field that asks for nothing personal we know of (size, toppings, delivery time): the AI chooses."""
    return row["kind"] is None and row["verdict"] == "manual" and not row["hidden"]


class TaskError(ValueError):
    pass


def site_of(url: str) -> str:
    raw = str(url).strip()
    host = urlparse(raw if "://" in raw else "https://" + raw).hostname or ""
    host = host.lower().removeprefix("www.")
    if not re.fullmatch(r"[a-z0-9.-]{1,120}", host) or "." not in host and host != "localhost":
        raise TaskError("site_url must be a web address, e.g. https://www.pizzahut.co.il/order")
    return host


@dataclass
class Task:
    id: str
    intent: str
    site_url: str
    site: str
    guess: GuardGuess
    created: float = field(default_factory=time.time)
    status: str = "reading_site"  # reading_site -> waiting_for_dana -> approved | stopped | revoked
    analysis: dict | None = None
    form: forms.Form | None = None
    plan: dict = field(default_factory=dict)  # field id -> {"kind": k} | {"typed": text}
    mandate: dict | None = None
    mandate_id: str = ""
    expires_at: float = 0.0
    reads_left: int = READS
    log: list[dict] = field(default_factory=list)

    def step(self, who: str, verdict: str, text: str) -> None:
        self.log.append({"ts": round(time.time(), 3), "who": who, "verdict": verdict, "text": text})

    def public(self) -> dict:
        """For Dana's screen. Never her values: previews are masked by forms.py, the mandate is shown as its items."""
        return {"id": self.id, "intent": self.intent, "site": self.site, "site_url": self.site_url,
                "status": self.status, "created": self.created,
                "guard": {"label": self.guess.purpose.label, "source": self.guess.source, "why": self.guess.why,
                          "expected": sorted(self.guess.purpose.expected), "optional": sorted(self.guess.purpose.optional)},
                "analysis": self.analysis,
                "mandate": {"id": self.mandate_id, "items": sorted({p["kind"] for p in self.plan.values() if "kind" in p}),
                            "typed": sorted(f for f, p in self.plan.items() if "typed" in p),
                            "expires_at": self.expires_at, "reads_left": self.reads_left} if self.mandate else None,
                "log": self.log}


class TaskDesk:
    def __init__(self, desk: forms.FormDesk | None = None) -> None:
        self.desk = desk or forms.FormDesk()
        self.tasks: dict[str, Task] = {}
        self.verifier = identity.Verifier(pins={AGENT: identity.public_key_bytes(AGENT)})
        self._lock = threading.Lock()

    # The agent's side -------------------------------------------------------------------------------------------

    def handle(self, request: dict) -> dict:
        """One signed request from Dana's AI. Fail closed: an unsigned, replayed or malformed request does nothing."""
        if not isinstance(request, dict) or request.get("sender") != AGENT:
            raise TaskError("unknown sender: only Dana's own AI talks to this endpoint")
        check = self.verifier.verify(request)
        if not check.ok:
            raise TaskError(f"refused: {check.reason}")
        action = request.get("action")
        if action == "start":
            result = self.start(str(request.get("intent", "")), str(request.get("site_url", "")))
        elif action == "report":
            result = self.report(str(request.get("task_id", "")), html=request.get("html"), fields=request.get("fields"))
        elif action == "release":
            result = self.release(str(request.get("task_id", "")), str(request.get("site_url", "")))
        else:
            raise TaskError("unknown action")
        return identity.sign_response(result, "dana", audience=AGENT, in_reply_to=request["auth"]["nonce"])

    def start(self, intent: str, site_url: str) -> dict:
        intent = intent.strip()[:300]
        if not intent:
            raise TaskError("say what Dana asked for, in her words")
        site = site_of(site_url)
        guess = guard(intent, site)
        t = Task(secrets.token_hex(6), intent, str(site_url)[:300], site, guess)
        t.step("agent", "info", f"Dana asked: “{_safe(intent)}” on {site}")
        t.step("guard", "pass", f"Normally needed: {', '.join(forms.KINDS[k].label for k in sorted(guess.purpose.expected)) or 'nothing'}. {guess.why}")
        with self._lock:
            while len(self.tasks) >= MAX_TASKS:
                del self.tasks[next(iter(self.tasks))]
            self.tasks[t.id] = t
        self.desk.audit.add("task.started", task=t.id, site=site, guard=guess.source)
        return {"task_id": t.id, "status": t.status, "guard": t.public()["guard"],
                "next": "Call ace_read_site with the page that has the form (or ace_report_fields with every field it asks)."}

    def report(self, task_id: str, html: object = None, fields: object = None) -> dict:
        t = self._get(task_id)
        if t.status != "reading_site":
            raise TaskError(f"this task is {t.status}: start a new one")
        if isinstance(html, str) and html.strip():
            try:
                form = forms.parse_html(html)
            except forms.FormError:
                form = None
            if form is None or not form.fields:
                raise TaskError("no form field found in this page (it may be built by JavaScript or need a login): "
                                "open the page yourself and call ace_report_fields with every field it asks")
            form.organization = form.organization if form.organization != "Unknown organisation" else t.site
        elif isinstance(fields, list) and fields:
            form = forms.parse_json({"title": t.intent, "organization": t.site,
                                     "fields": [{"id": f"f{i + 1}", "label": str(x)[:120]} for i, x in enumerate(fields[:60])]})
        else:
            raise TaskError("send the page's HTML or the list of fields the site asks for")
        form.organization = t.site  # the recipient is the site Dana's AI is on, whatever the page says
        t.form = form
        t.analysis = self.desk.analyse(form, t.guess.purpose)
        t.status = "waiting_for_dana"
        c = t.analysis["counts"]
        t.step("guard", "flag" if c["alert"] or c["block"] else "pass",
               f"The site asks {len(form.fields)} thing(s): {c['ok']} normal, {c['ask']} your call, {c['alert']} abnormal, "
               f"{c['block']} never, {c['manual']} only you can answer.")
        t.step("gateway", "wait", "Waiting for Dana on her screen. Nothing is released before she decides.")
        return {"task_id": t.id, "status": t.status, "risk": t.analysis["risk"], "reasons": t.analysis["reasons"],
                "next": "Tell Dana to decide on her ACE screen (Tasks), then call ace_get_approved_data (it waits for her)."}

    def release(self, task_id: str, site_url: str) -> dict:
        t = self._get(task_id)
        if t.status in ("reading_site", "waiting_for_dana"):
            return {"status": t.status, "message": "Dana has not decided yet. Ask her to open Tasks on her ACE screen."}
        if t.status != "approved":
            return {"status": t.status, "message": "Dana did not approve this task. Nothing is released."}
        site = site_of(site_url)
        now = time.time()
        auth = mandate.authority()
        kinds = sorted({p["kind"] for p in t.plan.values() if "kind" in p})
        granted = auth.granted_items(t.mandate, kinds, site, now)
        active = auth.check_active(t.mandate, now) is None and auth.verify(t.mandate) is None
        decisions = opa_decide(kinds, granted, site, t.site, active, t.reads_left)
        passed = {k for k in kinds if decisions[k]["verdict"] == "pass" and k in granted}  # both must agree
        if site != t.site or not active or t.reads_left <= 0:
            reason = next(iter(decisions.values()))["reason"] if decisions else "nothing to release"
            t.step("gateway", "block", f"Release refused: {reason}.")
            self.desk.audit.add("task.refused", task=t.id, site=site, reason=reason)
            return {"status": "refused", "message": reason}
        if kinds and not passed:
            reason = decisions[kinds[0]]["reason"]
            t.step("gateway", "block", f"Release refused: {reason}.")
            self.desk.audit.add("task.refused", task=t.id, site=site, reason=reason)
            return {"status": "refused", "message": reason}
        t.reads_left -= 1
        rows = {r["id"]: r for r in t.analysis["fields"]}
        out, withheld = {}, []
        for fid, p in t.plan.items():
            if "typed" in p:
                out[fid] = p["typed"]
            elif p["kind"] in passed:
                out[fid] = forms.value_of(p["kind"], self.desk.profile)
            else:
                withheld.append(rows[fid]["label"])
        leak = self.desk.egress_problem(t.form, rows, out, passed | {rows[f]["kind"] for f, p in t.plan.items()
                                                                     if "typed" in p and rows[f]["kind"]})
        if leak:
            t.step("gateway", "block", f"Leak scan: {leak}")
            self.desk.audit.add("task.blocked", task=t.id, leaked=leak.kinds)
            return {"status": "refused", "message": str(leak)}
        never_fields = [r["label"] for r in rows.values() if r["verdict"] == "block"]
        t.step("gateway", "pass", f"Released {len(out)} field(s) to Dana's AI for {site}, read from her profile by code, "
                                  f"checked by Biscuit and OPA, leak scan clean. {t.reads_left} read(s) left.")
        self.desk.audit.add("task.released", task=t.id, site=site, items=sorted(passed), typed=len(out) - len(
            [f for f in out if "kind" in t.plan[f]]))
        return {"status": "approved",
                "fill": [{"field": rows[f]["label"], "name": rows[f]["name"], "value": v} for f, v in out.items()],
                "leave_empty": sorted((set(withheld) | {r["label"] for r in rows.values()
                                                        if r["id"] not in out and not _agent_may_fill(r)}) - set(never_fields)),
                "not_personal_you_choose": sorted(r["label"] for r in rows.values() if r["id"] not in out and _agent_may_fill(r)),
                "dana_does_herself": never_fields,
                "rules": "Fill only these fields on this site. Do not pay, do not confirm: Dana does it herself."}

    # Dana's side (owner token, forms_api / tasks_api) ---------------------------------------------------------------

    def decide(self, task_id: str, decisions: dict, stop: bool = False) -> dict:
        t = self._get(task_id)
        if t.status != "waiting_for_dana":
            raise TaskError(f"this task is {t.status}")
        rows = {r["id"]: r for r in t.analysis["fields"]}
        if not isinstance(decisions, dict) or set(decisions) - set(rows):
            raise TaskError("decisions must name fields of this task")
        if stop:
            t.status = "stopped"
            t.step("dana", "block", "Dana stopped the task: nothing is released.")
            self.desk.audit.add("task.stopped", task=t.id)
            return t.public()
        out, released, sent, withheld, _refused, typed = self.desk.select(rows, decisions)
        leak = self.desk.egress_problem(t.form, rows, out, released)
        if leak:
            raise leak  # her typed text carries something she did not approve: she fixes it, nothing changed
        if not out:
            t.status = "stopped"
            t.step("dana", "block", "Nothing accepted: nothing is released.")
            self.desk.audit.add("task.stopped", task=t.id)
            return t.public()
        plan = {}
        for fid in out:
            if fid in typed:
                plan[fid] = {"typed": out[fid]}
            else:  # which kind (or alternative) produced this value
                d = decisions.get(fid, {})
                d = {"action": d} if isinstance(d, str) else d
                plan[fid] = {"kind": d["alt"] if isinstance(d, dict) and d.get("action") == "alt" else rows[fid]["kind"]}
        t.plan = plan
        t.mandate_id = "task-" + t.id
        t.expires_at = time.time() + MANDATE_TTL_S
        kinds = {p["kind"] for p in plan.values() if "kind" in p}
        t.mandate = {mandate.TOKEN_FIELD: mandate.authority().mint_task(
            mandate_id=t.mandate_id, recipient=t.site, purpose=t.intent, items=kinds, never=set(NEVER),
            expires_at=t.expires_at)}
        t.status = "approved"
        t.step("dana", "pass", f"Dana signed: {len(sent)} field(s) for {t.site}, 15 minutes, {READS} reads. "
                               f"Withheld: {', '.join(withheld) or 'none'}.")
        self.desk.audit.add("task.signed", task=t.id, site=t.site, items=sorted(kinds), typed=len(typed),
                            withheld=len(withheld))
        return t.public()

    def revoke(self, task_id: str) -> dict:
        t = self._get(task_id)
        if t.mandate:
            mandate.authority().revoke(t.mandate[mandate.TOKEN_FIELD])
        t.status = "revoked"
        t.step("dana", "block", "Dana revoked the mandate: nothing more is released.")
        self.desk.audit.add("task.revoked", task=t.id)
        return t.public()

    def all(self) -> list[dict]:
        return [t.public() for t in sorted(self.tasks.values(), key=lambda x: -x.created)]

    def _get(self, task_id: str) -> Task:
        t = self.tasks.get(str(task_id))
        if t is None:
            raise TaskError("unknown task")
        return t
