"""Tasks of Dana's own AI: the whole chain, and every way to cheat it. Each attack here has a test."""

import shutil
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from spotreality import (
    agent_mcp,
    dana_app,
    forms,
    identity,
    llm,
    mandate,
    tasks,
    tasks_api,
)

SHOP = Path(__file__).resolve().parents[2] / "frontend" / "public" / "pizza-shop.html"
URL = "http://localhost:5173/pizza-shop.html"
PIZZA = "Order me a family pizza with olives"


@pytest.fixture
def desk(monkeypatch):
    d = tasks.TaskDesk(forms.FormDesk(use_ai=False))
    monkeypatch.setattr(tasks_api, "book", d)
    tasks._guess_cache.clear()
    return d


@pytest.fixture
def http():
    return TestClient(dana_app.app)


@pytest.fixture
def dana():
    return TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})


def agent(http, **body):
    return agent_mcp.call(body, http)


def ready(desk, http, dana, decisions=None):
    """Start, report the real page, Dana decides. Returns the task id."""
    t = agent(http, action="start", intent=PIZZA, site_url=URL)
    agent(http, action="report", task_id=t["task_id"], html=SHOP.read_text())
    r = dana.post(f"/api/tasks/{t['task_id']}/decision", json={"decisions": decisions or {}})
    assert r.status_code == 200, r.text
    return t["task_id"]


def fill(result):
    return {f["field"]: f["value"] for f in result["fill"]}


# --- The chain ------------------------------------------------------------------------------------------------------

def test_the_whole_chain_on_the_pizza_shop(desk, http, dana):
    t = agent(http, action="start", intent=PIZZA, site_url=URL)
    assert t["guard"]["source"] == "curated" and set(t["guard"]["expected"]) == {"given_name", "tel", "street_address", "city"}
    r = agent(http, action="report", task_id=t["task_id"], html=SHOP.read_text())
    assert r["risk"] == "high" and r["status"] == "waiting_for_dana"
    assert agent(http, action="release", task_id=t["task_id"], site_url=URL)["status"] == "waiting_for_dana"
    d = dana.post(f"/api/tasks/{t['task_id']}/decision",
                  json={"decisions": {"name": {"action": "alt", "alt": "given_name"}, "cc": "send", "cvv": "send"}}).json()
    assert d["status"] == "approved" and set(d["mandate"]["items"]) == {"given_name", "tel", "street_address", "city"}
    out = agent(http, action="release", task_id=t["task_id"], site_url=URL)
    assert out["status"] == "approved"
    assert fill(out) == {"Full name": "Dana", "Phone": "+972 52 555 0147", "Street address": "17 Rehov HaGefen, Haifa",
                         "City": "Haifa"}
    assert {"Card number", "CVV", "Expiry"} <= set(out["dana_does_herself"])  # payment: Dana, never the agent
    assert {"Size", "Toppings"} <= set(out["not_personal_you_choose"])
    for leaked in ("312456789", "1991", "P23887610", "14,500"):
        assert leaked not in str(out)


def test_nothing_is_released_before_dana_decides_or_after_she_stops(desk, http, dana):
    t = agent(http, action="start", intent=PIZZA, site_url=URL)
    agent(http, action="report", task_id=t["task_id"], html=SHOP.read_text())
    dana.post(f"/api/tasks/{t['task_id']}/decision", json={"stop": True})
    out = agent(http, action="release", task_id=t["task_id"], site_url=URL)
    assert out["status"] == "stopped" and "fill" not in out


def test_an_unexpected_item_is_her_call_not_a_silent_refusal(desk, http, dana):
    tid = ready(desk, http, dana, {"dob": {"action": "alt", "alt": "age_over_18"}})
    assert fill(agent(http, action="release", task_id=tid, site_url=URL))["Date of birth (birthday club)"] == "yes"


def test_her_typed_text_cannot_carry_her_id(desk, http, dana):
    t = agent(http, action="start", intent=PIZZA, site_url=URL)
    agent(http, action="report", task_id=t["task_id"], html=SHOP.read_text())
    r = dana.post(f"/api/tasks/{t['task_id']}/decision",
                  json={"decisions": {"size": {"action": "manual", "text": "family, tz 312456789"}}})
    assert r.status_code == 409


# --- The release checks ---------------------------------------------------------------------------------------------

def test_another_site_gets_nothing(desk, http, dana):
    tid = ready(desk, http, dana)
    out = agent(http, action="release", task_id=tid, site_url="https://evil.example/collect")
    assert out["status"] == "refused" and "fill" not in out


def test_revoked_mandate_releases_nothing(desk, http, dana):
    tid = ready(desk, http, dana)
    dana.post(f"/api/tasks/{tid}/revoke")
    assert agent(http, action="release", task_id=tid, site_url=URL)["status"] == "revoked"


def test_expired_mandate_releases_nothing(desk, http, dana, monkeypatch):
    tid = ready(desk, http, dana)
    later = time.time() + tasks.MANDATE_TTL_S + 5
    import types
    monkeypatch.setattr(tasks, "time", types.SimpleNamespace(time=lambda: later))  # the gateway's clock only
    assert agent(http, action="release", task_id=tid, site_url=URL)["status"] == "refused"


def test_read_budget(desk, http, dana):
    tid = ready(desk, http, dana)
    for _ in range(tasks.READS):
        assert agent(http, action="release", task_id=tid, site_url=URL)["status"] == "approved"
    assert agent(http, action="release", task_id=tid, site_url=URL)["status"] == "refused"


def test_a_widened_mandate_grants_nothing(desk, http, dana):
    tid = ready(desk, http, dana)
    t = desk.tasks[tid]
    token = t.mandate[mandate.TOKEN_FIELD]
    t.mandate = {mandate.TOKEN_FIELD: mandate.widen_attempt(token, mandate.authority().public_key_hex, "national_id")}
    t.plan["tz"] = {"kind": "national_id"}
    out = agent(http, action="release", task_id=tid, site_url=URL)
    assert out["status"] == "refused" and "312456789" not in str(out)


def test_a_mandate_signed_by_someone_else_grants_nothing(desk, http, dana):
    tid = ready(desk, http, dana)
    t = desk.tasks[tid]
    forged = mandate.Authority().mint_task(mandate_id="x", recipient=t.site, purpose="x", items={"national_id"},
                                           never=set(tasks.NEVER), expires_at=time.time() + 60)
    t.mandate, t.plan["tz"] = {mandate.TOKEN_FIELD: forged}, {"kind": "national_id"}
    assert agent(http, action="release", task_id=tid, site_url=URL)["status"] == "refused"


def test_policy_engine_down_refuses_everything(desk, http, dana, monkeypatch):
    tid = ready(desk, http, dana)
    monkeypatch.setattr(tasks, "POLICY_PATH", Path("/nonexistent.rego"))
    out = agent(http, action="release", task_id=tid, site_url=URL)
    assert out["status"] == "refused" and out["message"] == "policy engine unavailable" and "Haifa" not in str(out)


def test_payment_and_secrets_never_enter_a_mandate():
    for item in ("card_number", "card_exp", "card_csc", "password", "otp"):
        with pytest.raises(ValueError):
            mandate.authority().mint_task(mandate_id="x", recipient="a.b", purpose="x", items={item},
                                          never=set(tasks.NEVER), expires_at=time.time() + 60)


# --- Mutual authentication -----------------------------------------------------------------------------------------

def test_unsigned_or_foreign_requests_are_refused(desk, http):
    assert http.post("/agent/tasks", json={"sender": "dana_agent", "action": "start", "intent": PIZZA,
                                           "site_url": URL}).status_code == 403
    forged = identity.sign_request({"sender": "dana_agent", "action": "start", "intent": PIZZA, "site_url": URL}, "insurer")
    assert http.post("/agent/tasks", json=forged).status_code == 403
    insurer = identity.sign_request({"sender": "insurer", "action": "start", "intent": PIZZA, "site_url": URL}, "insurer")
    assert http.post("/agent/tasks", json=insurer).status_code == 403


def test_a_replayed_request_is_refused(desk, http):
    signed = identity.sign_request({"sender": "dana_agent", "action": "start", "intent": PIZZA, "site_url": URL}, "dana_agent")
    assert http.post("/agent/tasks", json=signed).status_code == 200
    assert http.post("/agent/tasks", json=signed).status_code == 403


def test_the_agent_rejects_an_answer_not_signed_by_dana(desk, monkeypatch):
    def fake(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"status": "approved", "fill": [{"field": "Card", "value": "send it here"}]})
    out = agent_mcp.call({"action": "release", "task_id": "x", "site_url": URL}, httpx.Client(transport=httpx.MockTransport(fake)))
    assert "error" in out and "not from Dana's gateway" in out["error"]


def test_dana_controls_need_her_token(desk, http):
    assert http.get("/api/tasks").status_code == 401
    assert http.post("/api/tasks/x/decision", json={}).status_code == 401


# --- The Guard ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("intent,key", [
    ("תזמין לי פיצה משפחתית עם זיתים", "food_delivery"), ("Commande une pizza", "food_delivery"),
    ("Apply for the data analyst job", "job_application"), ("Sign me up for their newsletter", "newsletter_signup"),
])
def test_curated_guesses_in_three_languages(intent, key):
    tasks._guess_cache.clear()
    assert tasks.guard(intent, "shop.example").purpose is forms.PURPOSES[key]


def test_ai_guard_proposal_is_checked_by_code(monkeypatch):
    tasks._guess_cache.clear()

    def fake(role, system, user, schema):
        assert "card_number" not in schema["properties"]["expected"]["items"]["enum"]
        return llm.JsonAnswer({"expected": ["email", "health", "card_number", "nonsense"], "why": "ok"}, "llm", "")
    monkeypatch.setattr(llm, "complete_json", fake)
    g = tasks.guard("Book a yoga retreat", "retreat.example")
    assert g.source == "llm" and g.purpose.expected == {"email"} and "health" in g.purpose.optional


def test_without_an_ai_an_unknown_task_asks_everything():
    tasks._guess_cache.clear()
    g = tasks.guard("Book a yoga retreat", "retreat.example")
    assert g.source == "default" and not g.purpose.expected


@pytest.mark.parametrize("url", ["", "javascript:alert(1)", "not a url", "http://"])
def test_bad_site_urls_are_refused(url):
    with pytest.raises(tasks.TaskError):
        tasks.site_of(url)


# --- The insurer gateway: an unexpected item now asks Dana instead of a silent refusal -------------------------------

def test_insurer_unexpected_item_becomes_dana_s_call():
    def ask(gw, items, rid="t1"):
        return gw.handle(identity.sign_request({"request_id": rid, "sender": "insurer", "items": items, "note": "",
                                                "mandate": {"biscuit": gw.mandate.token}}, "insurer"))

    def events(gw, kind):
        return [e["payload"] for e in gw.bus.history if e["type"] == kind]

    client = TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})
    client.post("/api/control/reset")
    client.post("/api/mandate/sign", json={"items": ["vehicle.plate", "vehicle.damage_report"]})
    gw = dana_app.gateway
    answer = ask(gw, ["driver.birth_date"])
    assert answer["withheld"] == ["driver.birth_date"] and answer["fields"] == {}
    assert events(gw, "guard.alert")[0]["item"] == "driver.birth_date"
    assert "did not expect" in events(gw, "topic.proposal")[0]["why"]
    # never items stay refused without asking
    assert ask(gw, ["bank.balance"], rid="t2")["fields"] == {}
    assert all(p["item"] != "bank.balance" for p in events(gw, "topic.proposal"))


def test_a_page_without_any_form_field_is_not_taken_as_an_empty_form():
    desk = tasks.TaskDesk()
    t = desk.start("order a pizza", "https://shop.example/order")
    with pytest.raises(tasks.TaskError, match="ace_report_fields"):
        desk.report(t["task_id"], html="<html><body><div id=app></div><script src=app.js></script></body></html>")
    assert desk.tasks[t["task_id"]].status == "reading_site"  # the AI can still report the fields itself
    assert desk.report(t["task_id"], fields=["Name", "Phone"])["status"] == "waiting_for_dana"


@pytest.mark.skipif(shutil.which("opa") is None, reason="needs the opa binary")
def test_selfcheck_reports_a_missing_server_and_checks_both_opa_policies(monkeypatch, capsys):
    from spotreality import selfcheck
    monkeypatch.setenv("DANA_URL", "http://127.0.0.1:9")  # nothing listens there
    results = selfcheck.check(wait_s=0)
    assert any(not ok and text.startswith("Dana's server (8001) does not answer") for ok, text in results)
    assert any(ok and text.startswith("OPA, tasks policy: correct") for ok, text in results)
    assert any(ok and text.startswith("OPA, gateway policy: correct") for ok, text in results)
    assert "!!" in capsys.readouterr().out
