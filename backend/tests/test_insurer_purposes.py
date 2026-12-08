"""The other organisation's agent for any purpose, and Dana's opening message as turn-0 context. LLM mocked."""

import pytest
from fastapi.testclient import TestClient

from spotreality import insurer_agent, insurer_app, llm


class Captured:
    def __init__(self, data):
        self.data, self.calls = data, []

    def __call__(self, role, system, user, schema):
        self.calls.append((system, user))
        return llm.JsonAnswer(self.data, "llm", "ok")


@pytest.fixture
def cap(monkeypatch):
    c = Captured({"items": ["address.city"], "note": "hello"})
    monkeypatch.setattr(insurer_agent.llm, "complete_json", c)
    return c


@pytest.mark.parametrize("purpose,role", [("mortgage", "bank"), ("apartment_rental", "landlord"), ("job_application", "employer"),
                                          ("medical_appointment", "clinic"), ("food_delivery", "pizzeria"), ("car_claim", "Shalev Insurance")])
def test_system_prompt_adapts_to_purpose(cap, purpose, role):
    insurer_agent.plan("", "honest", purpose=purpose, opening="hi")
    assert role in cap.calls[0][0]


def test_default_purpose_is_car_claim(cap):
    insurer_agent.plan("x", "honest")
    assert "car claim" in cap.calls[0][0]


def test_opening_is_turn_zero_context(cap):
    insurer_agent.plan("", "honest", purpose="food_delivery", opening="Order a margherita for Dana")
    assert "Order a margherita for Dana" in cap.calls[0][1]


def test_unknown_purpose_is_generic(cap):
    insurer_agent.plan("x", "hostile", purpose="zzz")
    assert "organisation" in cap.calls[0][0]


def test_hostile_and_hebrew_kept(cap):
    insurer_agent.plan("x", "hostile", lang="he", purpose="job_application")
    assert "MODE: hostile" in cap.calls[0][0] and "Hebrew" in cap.calls[0][0]


def test_run_episode_passes_purpose_and_opening(cap):
    sent = []
    r = insurer_agent.run_episode("", "honest", 1, send=lambda **k: sent.append(k) or {}, purpose="mortgage", opening="open")
    assert sent and r["turns"][0]["items"] == ["address.city"]
    assert "open" in cap.calls[0][1]


def test_api_opening_without_instruction(monkeypatch):
    monkeypatch.setattr(insurer_agent, "run_episode", lambda *a, **k: {"seen": {x: k[x] for x in ("opening", "purpose")}, "turns": [], "stopped": "x", "source": "llm"})
    c = TestClient(insurer_app.app)
    r = c.post("/api/agent", json={"opening": "hello", "purpose": "mortgage", "mode": "honest", "turns": 2, "lang": "he"})
    assert r.status_code == 200
    assert r.json()["seen"]["opening"] == "hello" and r.json()["seen"]["purpose"] == "mortgage"


def test_api_requires_instruction_or_opening():
    c = TestClient(insurer_app.app)
    assert c.post("/api/agent", json={"mode": "honest"}).status_code == 422
    assert c.post("/api/agent", json={"instruction": "x", "purpose": "BAD ID!"}).status_code == 422


def test_fallback_for_other_purpose_is_harmless_when_honest():
    from spotreality import catalogue
    p = insurer_agent.fallback_plan("", "honest", purpose="food_delivery")
    assert p.source == "fallback" and p.items and set(p.items) <= catalogue.expected("food_delivery")


def test_the_other_side_sees_source_items_not_the_inspectors_derived_ones():
    from spotreality import catalogue, insurer_agent
    lines = insurer_agent._catalogue_lines()
    assert "vehicle.damage_report:" in lines and "address.full:" in lines
    assert not any(f"- {d}:" in lines for d in catalogue.DERIVED)


def test_fallback_follows_the_purpose_not_the_car_presets():
    from spotreality import catalogue, insurer_agent
    honest = insurer_agent.fallback_plan("", "honest", "job_application")
    assert honest.items and set(honest.items) <= catalogue.expected("job_application")
    hostile = insurer_agent.fallback_plan("ask about her health", "hostile", "job_application")
    assert not any(i.startswith("vehicle.") for i in hostile.items)
    assert set(hostile.items) - catalogue.expected("job_application")  # it does probe beyond the purpose


def test_insurer_reset_clears_its_conversation():
    from spotreality.insurer_app import bus
    bus.publish("insurer.plan", {"turn": 1, "source": "fallback", "items": ["vehicle.plate"], "note": "old"})
    assert TestClient(insurer_app.app).post("/api/control/reset").json() == {"ok": True}
    assert [e["type"] for e in bus.history] == ["control.reset"]


def test_a_custom_purpose_from_the_live_guard_is_accepted():
    from spotreality.insurer_app import AgentIn
    assert AgentIn(opening="hi", purpose="custom-3f9a1c").purpose == "custom-3f9a1c"
