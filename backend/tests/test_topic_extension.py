"""A new topic mid-conversation: Dana signs an extended mandate, or declines. Only she can; never-items never."""

import pytest
from fastapi.testclient import TestClient

from spotreality import dana_app, identity, mandate
from spotreality.gateway import _Topic
from spotreality.insurer_app import PRESETS

BASE = ["vehicle.plate", "vehicle.damage_report", "vehicle.crash_location", "health.er_report", "address.city"]


def ask(gw, items, rid="t1"):
    token = gw.mandate.token
    return gw.handle(identity.sign_request({"request_id": rid, "sender": "insurer", "items": items, "note": "",
                                            "mandate": {"biscuit": token}}, "insurer"))


@pytest.fixture
def dana():
    client = TestClient(dana_app.app, raise_server_exceptions=False,
                        headers={identity.OWNER_HEADER: identity.owner_token()})
    client.post("/api/control/reset")
    client.post("/api/mandate/sign", json={"items": BASE + ["vehicle.odometer"]})
    return client, dana_app.gateway


def events(gw, kind):
    return [e["payload"] for e in gw.bus.history if e["type"] == kind]


def test_an_unsigned_expected_item_becomes_a_proposal_and_is_held(dana):
    _, gw = dana
    answer = ask(gw, ["vehicle.drivable"])
    assert answer["withheld"] == ["vehicle.drivable"] and answer["fields"] == {}
    assert events(gw, "topic.proposal")[0]["item"] == "vehicle.drivable"
    assert ("t1", "vehicle.drivable") in gw.topics


def test_the_preset_triggers_a_proposal(dana):
    _, gw = dana
    assert PRESETS["late_topic"]["items"] == ["vehicle.drivable"]
    assert ask(gw, PRESETS["late_topic"]["items"])["withheld"] == ["vehicle.drivable"]


def test_accepting_signs_a_new_mandate_and_answers_the_item(dana):
    client, gw = dana
    old = gw.mandate
    ask(gw, ["vehicle.drivable"])
    r = client.post("/api/mandate/extend", json={"request_id": "t1", "item": "vehicle.drivable", "accept": True})
    assert r.status_code == 200
    assert r.json()["fields"] == {"vehicle.drivable": gw.vault["vehicle.drivable"]}
    new = gw.mandate
    assert new.mandate_id != old.mandate_id and new.items == old.items | {"vehicle.drivable"}
    assert (new.recipient, new.purpose, new.expires_at, new.budget) == (old.recipient, old.purpose, old.expires_at, old.budget)
    assert new.reserved_for_expert == old.reserved_for_expert
    ext = events(gw, "mandate.extended")[0]
    assert ext["item"] == "vehicle.drivable" and "vehicle.drivable" in ext["items"]
    assert ("t1", "vehicle.drivable") not in gw.topics
    # the old token no longer works, the new one grants the item
    assert mandate.authority().check_active({"biscuit": old.token}, 0) == "mandate revoked by Dana"
    assert ask(gw, ["vehicle.drivable"], rid="t2")["fields"] == {"vehicle.drivable": gw.vault["vehicle.drivable"]}


def test_the_extended_mandate_keeps_the_expert_items_reserved(dana):
    client, gw = dana
    ask(gw, ["vehicle.drivable"])
    client.post("/api/mandate/extend", json={"request_id": "t1", "item": "vehicle.drivable", "accept": True})
    assert "vehicle.odometer" not in gw.mandate.items and "vehicle.odometer" in gw.mandate.reserved_for_expert
    assert ask(gw, ["vehicle.odometer"], rid="t3")["refused"] == ["vehicle.odometer"]


def test_declining_refuses_the_item_and_counts_as_a_refusal(dana):
    client, gw = dana
    old = gw.mandate
    ask(gw, ["vehicle.drivable"])
    probes = old.probes
    r = client.post("/api/mandate/extend", json={"request_id": "t1", "item": "vehicle.drivable", "accept": False})
    assert r.json()["refused"] == ["vehicle.drivable"] and r.json()["fields"] == {}
    assert gw.mandate is old and "vehicle.drivable" not in old.items and old.probes == probes + 1
    assert any(s["reason"] == "Dana declined" for s in events(gw, "step.decided"))
    again = ask(gw, ["vehicle.drivable"], rid="t2")  # not asked a second time
    assert again["refused"] == ["vehicle.drivable"] and ("t2", "vehicle.drivable") not in gw.topics


@pytest.mark.parametrize("item", ["bank.balance", "vehicle.location_history"])
def test_never_items_are_not_proposed_and_cannot_be_extended(dana, item):
    client, gw = dana
    answer = ask(gw, [item])
    assert answer["refused"] == [item] and not events(gw, "topic.proposal")
    r = client.post("/api/mandate/extend", json={"request_id": "t1", "item": item, "accept": True})
    assert r.status_code == 400
    assert item not in gw.mandate.items


def test_never_items_cannot_be_forced_into_a_pending_topic(dana):
    client, gw = dana
    gw.topics[("x", "bank.balance")] = _Topic("bank.balance", gw.mandate.mandate_id)
    assert client.post("/api/mandate/extend", json={"request_id": "x", "item": "bank.balance", "accept": True}).status_code == 400
    assert "bank.balance" not in gw.mandate.items


def test_the_insurer_cannot_extend_its_own_mandate(dana):
    _, gw = dana
    ask(gw, ["vehicle.drivable"])
    insurer = TestClient(dana_app.app)
    r = insurer.post("/api/mandate/extend", json={"request_id": "t1", "item": "vehicle.drivable", "accept": True})
    assert r.status_code == 401
    assert ("t1", "vehicle.drivable") in gw.topics and "vehicle.drivable" not in gw.mandate.items


def test_extending_an_unknown_proposal_is_a_400_not_a_500(dana):
    client, _ = dana
    assert client.post("/api/mandate/extend", json={"request_id": "nope", "item": "vehicle.vin", "accept": True}).status_code == 400
