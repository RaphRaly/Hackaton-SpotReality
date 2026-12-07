"""The two servers end to end: insurer screen → insurer agent → Dana's gateway, over HTTP."""

import httpx
import pytest
from fastapi.testclient import TestClient

from spotreality import dana_app, insurer_app


@pytest.fixture
def clients(monkeypatch):
    dana = TestClient(dana_app.app)
    insurer = TestClient(insurer_app.app)

    def post(url, json, timeout):  # route the insurer's outgoing call to Dana's in-process app
        r = dana.post(url.removeprefix(insurer_app.DANA_URL), json=json)
        return httpx.Response(r.status_code, json=r.json())

    monkeypatch.setattr(insurer_app.httpx, "post", post)
    dana.post("/api/control/reset")
    return dana, insurer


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
