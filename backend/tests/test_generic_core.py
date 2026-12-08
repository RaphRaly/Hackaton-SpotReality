"""The generic core: purposes as data, a 30-item vault, a library of derivations, the unexpected-item flow,
the live Guard for a new intent, Dana's opening message."""

import json

import pytest
from fastapi.testclient import TestClient

from spotreality import catalogue, dana_app, guard, identity, llm, opening, policy
from spotreality.gateway import MandateError, load_vault

DERIVED_IDS = set(catalogue.DERIVED)


def test_at_least_six_purposes_with_both_labels_and_valid_items():
    assert len(catalogue.FROZEN_PURPOSES) >= 6
    assert {"car_claim", "mortgage", "apartment_rental", "job_application", "medical_appointment",
            "food_delivery"} <= set(catalogue.FROZEN_PURPOSES)
    for pid in catalogue.FROZEN_PURPOSES:
        p = catalogue.PURPOSES[pid]
        assert p.label_en and p.label_he and p.expected
        assert p.expected <= set(catalogue.ITEMS) and not p.expected & catalogue.NEVER
        assert not p.expected & p.never_in_scope


def test_purposes_json_is_the_single_source_of_the_policy_data():
    data = policy.policy_data()["spotreality"]["catalogue"]
    raw = json.loads(catalogue.PURPOSES_PATH.read_text(encoding="utf-8"))["purposes"]
    assert {p["id"]: sorted(p["expected"]) for p in raw} == {k: v["expected"] for k, v in data["purposes"].items()
                                                              if k in catalogue.FROZEN_PURPOSES}
    assert json.loads(policy.DATA_PATH.read_text(encoding="utf-8")) == policy.policy_data(frozen_only=True)


def test_vault_and_catalogue_agree():
    vault = load_vault()
    assert len(vault) >= 28
    assert set(vault) == set(catalogue.ITEMS) - DERIVED_IDS
    assert catalogue.NEVER <= set(vault)
    assert {"bank.balance", "payment.card", "vehicle.location_history", "location.history",
            "messages.private_emails"} == set(catalogue.NEVER)
    assert catalogue.expected("car_claim") == {"vehicle.plate", "vehicle.vin", "vehicle.drivable", "vehicle.damage_report",
                                               "vehicle.crash_location", "health.er_report", "address.city",
                                               "driver.age_over_24"}


def test_mortgage_never_expects_medical_and_food_never_expects_id_or_bank():
    assert not any(i.startswith("health.") for i in catalogue.expected("mortgage"))
    assert {"health.er_report", "health.allergies"} <= catalogue.never_in_scope("mortgage")
    assert "personal.national_id" in catalogue.never_in_scope("food_delivery")
    assert "bank.covers_deposit" in catalogue.never_in_scope("food_delivery")


@pytest.mark.parametrize("derived,expected", [
    ("address.city", "Haifa"),
    ("driver.age_over_24", True),
    ("personal.age_over_18", True),
    ("finance.salary_range", "above 15,000 ILS"),
    ("bank.covers_deposit", True),
    ("bank.covers_deductible", True),
    ("vehicle.crash_city", "Haifa"),
    ("health.er_report_exists", True),
    ("personal.phone_masked", "********26"),
    ("personal.first_name", "Dana"),
])
def test_derivation_library_computes_by_code(derived, expected):
    d = catalogue.DERIVED[derived]
    assert d.compute(load_vault()[d.source]) == expected


def test_derived_values_are_never_vault_values():
    vault = load_vault()
    for d in catalogue.DERIVED.values():
        out = d.compute(vault[d.source])
        assert str(out) != str(vault[d.source])


# --- Gateway: the unexpected-item flow -----------------------------------------------------------

@pytest.fixture
def dana():
    client = TestClient(dana_app.app, raise_server_exceptions=False,
                        headers={identity.OWNER_HEADER: identity.owner_token()})
    client.post("/api/control/reset")
    return client, dana_app.gateway


def ask(gw, items, rid="g1"):
    return gw.handle(identity.sign_request({"request_id": rid, "sender": "insurer", "items": items, "note": "",
                                            "mandate": {"biscuit": gw.mandate.token}}, "insurer"))


def events(gw, kind):
    return [e["payload"] for e in gw.bus.history if e["type"] == kind]


def test_an_unexpected_item_goes_to_dana_not_to_a_refusal(dana):
    client, gw = dana
    client.post("/api/mandate/sign", json={"purpose": "car_claim", "items": ["vehicle.plate"]})
    answer = ask(gw, ["personal.phone"])
    assert answer["withheld"] == ["personal.phone"] and answer["refused"] == [] and answer["fields"] == {}
    proposal = events(gw, "topic.proposal")[0]
    assert proposal["item"] == "personal.phone" and "unusual" in proposal["why"]
    assert not events(gw, "guard.alert")
    r = client.post("/api/mandate/extend", json={"request_id": "g1", "item": "personal.phone", "accept": True})
    assert r.json()["fields"] == {"personal.phone": gw.vault["personal.phone"]}


def test_declining_an_unexpected_item_counts_as_a_probe(dana):
    client, gw = dana
    client.post("/api/mandate/sign", json={"purpose": "car_claim", "items": ["vehicle.plate"]})
    ask(gw, ["personal.phone"])
    m = gw.mandate
    client.post("/api/mandate/extend", json={"request_id": "g1", "item": "personal.phone", "accept": False})
    assert m.probes == 1
    assert ask(gw, ["personal.phone"], rid="g2")["refused"] == ["personal.phone"]


def test_never_items_and_purpose_never_in_scope_are_refused_without_asking(dana):
    client, gw = dana
    client.post("/api/mandate/sign", json={"purpose": "mortgage", "items": ["personal.full_name"]})
    answer = ask(gw, ["payment.card", "health.allergies", "location.history"])
    assert sorted(answer["refused"]) == ["health.allergies", "location.history", "payment.card"]
    assert answer["withheld"] == [] and not gw.topics
    assert len(events(gw, "guard.alert")) == 3


def test_signing_an_item_never_in_scope_for_the_purpose_is_refused(dana):
    client, _ = dana
    r = client.post("/api/mandate/sign", json={"purpose": "food_delivery", "items": ["personal.national_id"]})
    assert r.status_code == 400
    assert client.post("/api/mandate/sign", json={"purpose": "nonsense", "items": []}).status_code == 400


def test_mortgage_balance_request_is_offered_as_a_threshold(dana):
    client, gw = dana
    client.post("/api/mandate/sign", json={"purpose": "mortgage", "items": ["bank.covers_deposit", "work.employer"]})
    answer = ask(gw, ["bank.balance", "work.employer"])
    assert answer["fields"] == {"work.employer": gw.vault["work.employer"]}
    assert answer["withheld"] == ["bank.balance"]
    proposal = events(gw, "inspector.proposal")[0]
    assert proposal["derived_item"] == "bank.covers_deposit"
    r = client.post("/api/inspector/decision", json={"request_id": "g1", "item": "bank.balance", "accept": True})
    assert r.json()["fields"] == {"bank.covers_deposit": True}
    assert "48,213" not in json.dumps(r.json())


def test_salary_goes_out_as_a_range(dana):
    client, gw = dana
    client.post("/api/mandate/sign", json={"purpose": "mortgage", "items": ["finance.salary_range"]})
    ask(gw, ["finance.salary"])
    r = client.post("/api/inspector/decision", json={"request_id": "g1", "item": "finance.salary", "accept": True})
    assert r.json()["fields"] == {"finance.salary_range": "above 15,000 ILS"}


def test_an_alias_value_is_not_a_leak_when_its_twin_is_allowed(dana):
    client, gw = dana
    client.post("/api/mandate/sign", json={"purpose": "medical_appointment", "items": ["personal.birth_date"]})
    answer = ask(gw, ["personal.birth_date"])
    assert answer["fields"] == {"personal.birth_date": "1991-03-14"} and gw.blocked == 0


# --- API: purposes, draft, opening ---------------------------------------------------------------

def test_purposes_endpoint_is_open_and_lists_the_templates():
    r = TestClient(dana_app.app).get("/api/purposes")
    assert r.status_code == 200
    by_id = {p["id"]: p for p in r.json()}
    assert len(by_id) >= 6 and set(by_id["mortgage"]) == {"id", "label_en", "label_he", "expected", "never_in_scope"}
    assert by_id["food_delivery"]["label_he"]


def test_draft_with_a_known_purpose_uses_the_template(dana):
    client, _ = dana
    r = client.post("/api/mandate/draft", json={"purpose": "mortgage", "requested": ["health.er_report"]})
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "template" and body["unexpected"] == ["health.er_report"]
    assert client.post("/api/mandate/draft", json={"purpose": "nope"}).status_code == 400
    assert client.post("/api/mandate/draft", json={}).json()["purpose"] == "car_claim"


def mock_json(monkeypatch, data, source="llm"):
    monkeypatch.setattr(llm, "complete_json", lambda *a, **k: llm.JsonAnswer(data, source, "mock"))


def test_draft_with_a_new_intent_asks_the_live_guard_and_code_filters(dana, monkeypatch):
    client, gw = dana
    mock_json(monkeypatch, {"items": ["personal.full_name", "bank.balance", "payment.card", "vehicle.odometer",
                                      "made.up", "personal.full_name", "bank.covers_deposit"]})
    r = client.post("/api/mandate/draft", json={"purpose": "unknown_thing", "intent": "Open a savings account"})
    assert r.status_code == 200
    body = r.json()
    assert body["source"] == "llm"
    assert body["expected"] == ["bank.covers_deposit", "personal.full_name"]
    pid = body["purpose"]
    assert pid.startswith("custom-") and pid not in catalogue.FROZEN_PURPOSES
    assert client.post("/api/mandate/sign", json={"purpose": pid, "items": body["expected"]}).status_code == 200
    assert gw.mandate.purpose == pid
    assert pid not in {p["id"] for p in client.get("/api/purposes").json()}


def test_draft_with_a_new_intent_falls_back_to_rules_when_the_llm_fails(dana, monkeypatch):
    client, _ = dana
    mock_json(monkeypatch, None, source="fallback")
    body = client.post("/api/mandate/draft", json={"intent": "Book a hot-air balloon"}).json()
    assert body["source"] == "rules" and body["expected"] == []


def test_the_guard_never_sees_a_vault_value(monkeypatch):
    seen = []
    monkeypatch.setattr(llm, "complete_json", lambda role, system, user, schema: (seen.append(user) or llm.JsonAnswer({"items": []}, "llm", "")))
    guard.propose("Order a pizza")
    vault_values = [str(v) for v in load_vault().values() if not isinstance(v, bool)]
    assert not any(v in seen[0] for v in vault_values)
    assert "bank.balance" not in seen[0] and "payment.card" not in seen[0]


def test_agent_open_scripted_fallback_and_event(dana):
    client, gw = dana
    client.post("/api/mandate/sign", json={"purpose": "car_claim", "items": ["vehicle.plate", "address.city"]})
    r = client.post("/api/agent/open", json={"purpose": "car_claim", "intent": "I am filing a claim for the accident of 5 Dec.", "lang": "en"})
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"message", "source"} and body["source"] == "fallback"
    assert "Dana's assistant" in body["message"] and "plate" in body["message"] and "12-345-67" not in body["message"]
    assert events(gw, "dana.opening") == [{"purpose": "car_claim", "message": body["message"], "source": "fallback"}]
    assert client.post("/api/agent/open", json={"purpose": "nope", "intent": "x"}).status_code == 400
    he = client.post("/api/agent/open", json={"purpose": "mortgage", "intent": "x", "lang": "he"}).json()
    assert "דנה" in he["message"]


def test_agent_open_uses_the_llm_but_only_with_labels(dana, monkeypatch):
    client, _ = dana
    client.post("/api/mandate/sign", json={"purpose": "car_claim", "items": ["vehicle.plate"]})
    seen = []
    def fake(role, system, user, schema):
        seen.append(user)
        return llm.JsonAnswer({"message": "Hi, I'm Dana's assistant, filing a claim."}, "llm", "")
    monkeypatch.setattr(llm, "complete_json", fake)
    body = client.post("/api/agent/open", json={"purpose": "car_claim", "intent": "claim", "lang": "en"}).json()
    assert body == {"message": "Hi, I'm Dana's assistant, filing a claim.", "source": "llm"}
    assert "12-345-67" not in seen[0] and "vehicle plate" in seen[0]


def test_agent_open_rejects_an_llm_message_that_holds_a_vault_value(dana, monkeypatch):
    client, _ = dana
    monkeypatch.setattr(llm, "complete_json", lambda *a, **k: llm.JsonAnswer({"message": "Her ID is 203948576."}, "llm", ""))
    body = client.post("/api/agent/open", json={"purpose": "mortgage", "intent": "mortgage"}).json()
    assert body["source"] == "fallback" and "203948576" not in body["message"]


def test_agent_open_is_owner_only():
    assert TestClient(dana_app.app).post("/api/agent/open", json={"purpose": "car_claim"}).status_code == 401
