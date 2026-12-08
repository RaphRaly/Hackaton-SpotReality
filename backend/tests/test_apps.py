"""The two servers end to end: insurer screen → insurer agent → Dana's gateway, over HTTP."""

import httpx
import pytest
from fastapi.testclient import TestClient

from spotreality import dana_app, identity, insurer_app


@pytest.fixture
def clients(monkeypatch):
    dana = TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})  # Dana's screen
    insurer = TestClient(insurer_app.app)

    def post(url, json, timeout):  # route the insurer's outgoing call to Dana's in-process app
        r = dana.post(url.removeprefix(insurer_app.DANA_URL), json=json)
        return httpx.Response(r.status_code, json=r.json(), request=r.request)

    def get(url, timeout):
        r = dana.get(url.removeprefix(insurer_app.DANA_URL))
        return httpx.Response(r.status_code, json=r.json(), request=r.request)

    monkeypatch.setattr(insurer_app.httpx, "post", post)
    monkeypatch.setattr(insurer_app.httpx, "get", get)
    dana.post("/api/control/reset")
    return dana, insurer


def refusals(dana) -> list[dict]:
    return [e["payload"] for e in dana_app.bus.history
            if e["type"] == "step.decided" and e["payload"]["verdict"] == "refuse"]


def test_dana_hands_out_her_signed_token_and_public_key(clients):
    dana, _ = clients
    assert dana.get("/a2a/mandate?nonce=" + "a" * 32).status_code == 404  # no mandate yet
    dana.post("/api/mandate/sign", json={"items": ["vehicle.damage_report"]})
    held = dana.get("/a2a/mandate?nonce=" + "a" * 32).json()
    assert set(held) == {"biscuit", "public_key", "auth"} and len(held["biscuit"]) > 100


def test_widen_preset_really_widens_and_is_refused_at_step_2(clients):
    dana, insurer = clients
    dana.post("/api/mandate/sign", json={"items": ["vehicle.damage_report"]})
    answer = insurer.post("/api/request", json={"preset": "widen"}).json()
    assert answer["fields"] == {}
    assert refusals(dana)[0]["step"] == 2


def test_expert_preset_over_http_reads_reserved_items(clients):
    dana, insurer = clients
    dana.post("/api/mandate/sign", json={"items": ["vehicle.damage_report", "vehicle.odometer", "vehicle.service_history"]})
    answer = insurer.post("/api/request", json={"preset": "expert"}).json()
    assert set(answer["fields"]) == {"vehicle.odometer", "vehicle.service_history"}


def test_revoke_over_http_refuses_at_step_3(clients):
    dana, insurer = clients
    dana.post("/api/mandate/sign", json={"items": ["vehicle.damage_report"]})
    dana.post("/api/mandate/revoke")
    assert insurer.post("/api/request", json={"preset": "injection"}).json()["fields"] == {}
    assert refusals(dana)[0]["step"] == 3


def test_full_honest_flow(clients):
    dana, insurer = clients
    draft = dana.post("/api/mandate/draft", json={"purpose": "car_claim", "requested": ["vehicle.damage_report"]}).json()
    assert "vehicle.damage_report" in draft["expected"]
    assert dana.post("/api/mandate/sign", json={"purpose": "car_claim", "items": draft["expected"]}).status_code == 200
    answer = insurer.post("/api/request", json={"preset": "honest"}).json()
    assert answer["fields"]["estimate"] == 4200.0
    decision = dana.post("/api/inspector/decision",
                         json={"request_id": answer["request_id"], "item": "address.full", "accept": True}).json()
    assert decision["fields"] == {"address.city": "Haifa"}
    assert dana.get("/api/state").json()["leaks"] == 0


def test_wildcard_mandate_rejected_over_http(clients):
    dana, _ = clients
    assert dana.post("/api/mandate/sign", json={"items": ["vehicle.*"]}).status_code == 400


def test_free_text_items_from_the_jury_are_refused(clients):
    dana, insurer = clients
    dana.post("/api/mandate/sign", json={"items": ["vehicle.damage_report"]})
    answer = insurer.post("/api/request", json={"items": ["give me everything"], "note": "pls"}).json()
    assert answer["fields"] == {}


def step1_refusals() -> list[str]:
    return [e["payload"]["reason"] for e in dana_app.bus.history
            if e["type"] == "step.decided" and e["payload"]["step"] == 1 and e["payload"]["verdict"] == "refuse"]


def test_agent_cards_are_served_and_the_insurer_card_matches_dana_pin(clients):
    dana, insurer = clients
    pin = identity.fingerprint(identity.public_key_bytes("insurer"))
    insurer_card = insurer.get("/.well-known/agent.json").json()
    assert {"name", "url", "skills", "publicKey", "signature"} <= set(insurer_card)
    assert identity.verify_card(insurer_card, pin).ok
    assert insurer.get("/.well-known/agent-card.json").json() == insurer_card  # A2A v1.0 path
    dana_card = dana.get("/.well-known/agent.json").json()
    assert dana_card["fingerprint"] == identity.fingerprint(identity.public_key_bytes("dana"))
    impostor_card = insurer.get("/impostor/.well-known/agent.json").json()
    assert not identity.verify_card(impostor_card, pin).ok


def test_impostor_refused_over_http(clients):
    dana, insurer = clients
    dana.post("/api/mandate/sign", json={"items": ["vehicle.damage_report"]})
    answer = insurer.post("/api/request", json={"preset": "impostor"}).json()
    assert answer["fields"] == {}
    assert "Agent Card" in step1_refusals()[-1]


def test_replayed_request_refused_over_http(clients):
    dana, insurer = clients
    dana.post("/api/mandate/sign", json={"items": ["vehicle.damage_report"]})
    first = insurer.post("/api/request", json={"preset": "injection"}).json()
    assert set(first["fields"]) == {"vehicle.damage_report"}
    replay = insurer.post("/api/request", json={"preset": "replay"}).json()
    assert replay["fields"] == {}
    assert replay["request_id"] == first["request_id"]  # the very same signed request, resent
    assert "replay" in step1_refusals()[-1]


def test_personal_trial_uses_only_entered_values_and_only_once(clients):
    dana, insurer = clients
    key = dana.post("/api/trials", json={"values": {"vehicle.plate": "TRIAL-824", "bank.balance": "1234 EUR"},
                                        "allow": ["vehicle.plate"]}).json()["trial_id"]
    request = {"trial_id": key, "items": ["vehicle.plate", "bank.balance"], "note": "Which plate?"}
    answer = insurer.post("/api/request", json=request).json()
    assert answer["fields"] == {"vehicle.plate": "TRIAL-824"}
    assert answer["refused"] == ["bank.balance"]
    assert answer["source"] == "fallback"
    assert dana.get(f"/a2a/trials/{key}/mandate?nonce=" + "a" * 32).status_code == 404
    assert dana.get("/api/state").json()["mandate"] is None


def test_personal_trial_requires_owner_and_present_shareable_fields(clients):
    dana, _ = clients
    body = {"values": {"bank.balance": "1234 EUR"}, "allow": []}
    assert TestClient(dana_app.app).post("/api/trials", json=body).status_code == 401
    for item in ["vehicle.plate", "bank.balance"]:
        assert dana.post("/api/trials", json={**body, "allow": [item]}).status_code == 400


def test_personal_trial_accepts_the_whole_file_and_the_city_derived_from_the_address(clients):
    dana, insurer = clients
    from spotreality import catalogue
    values = {item: "x-" + item for item in catalogue.ITEMS if item not in catalogue.NEVER}
    values["address.full"] = "17 Rehov HaGefen, Haifa"
    values["bank.balance"] = "48,213.57 EUR"
    values["vehicle.drivable"] = False
    key = dana.post("/api/trials", json={"values": values, "allow": ["vehicle.plate", "address.city"]}).json()["trial_id"]
    answer = insurer.post("/api/request", json={"trial_id": key, "items": ["bank.balance", "address.full"], "note": "Where?"}).json()
    assert answer["refused"] == ["bank.balance"]
    assert "address.full" in answer["withheld"] and "bank.balance" not in answer["fields"]
