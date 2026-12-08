"""The MCP face of ACE: thin tools over the insurer's adapter. No network, no LLM."""

import inspect

import httpx
import pytest
from fastapi.testclient import TestClient

from spotreality import dana_app, identity, insurer_app, mcp_server


@pytest.fixture
def world(monkeypatch):
    dana = TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})
    insurer = TestClient(insurer_app.app)  # an httpx.Client: the tools call it as they would call the real adapter

    def post(url, json, timeout):
        r = dana.post(url.removeprefix(insurer_app.DANA_URL), json=json)
        return httpx.Response(r.status_code, json=r.json(), request=r.request)

    def get(url, timeout):
        r = dana.get(url.removeprefix(insurer_app.DANA_URL))
        return httpx.Response(r.status_code, json=r.json(), request=r.request)

    monkeypatch.setattr(insurer_app.httpx, "post", post)
    monkeypatch.setattr(insurer_app.httpx, "get", get)
    dana.post("/api/control/reset")
    return dana, insurer


def test_catalogue_lists_every_item_and_reminds_the_mandate_decides():
    text = mcp_server.catalogue_text()
    assert "vehicle.damage_report" in text and "bank.balance" in text and "NEVER" in text
    assert "mandate" in text


def test_no_mandate_gives_a_clear_sentence(world):
    _, insurer = world
    assert "not signed a mandate" in mcp_server.status_text(insurer)
    out = mcp_server.ask_text(["vehicle.plate"], "", http=insurer)
    assert "Traceback" not in out and "Passed: nothing" in out and "mandate" in out


def test_status_after_signing(world):
    dana, insurer = world
    dana.post("/api/mandate/sign", json={"purpose": "car_claim", "items": ["vehicle.plate", "vehicle.damage_report"]})
    out = mcp_server.status_text(insurer)
    assert "car_claim" in out and "vehicle.plate" in out and "vehicle.damage_report" in out


def test_allowed_item_passes_and_never_item_is_refused_with_reason(world):
    dana, insurer = world
    dana.post("/api/mandate/sign", json={"purpose": "car_claim", "items": ["vehicle.plate", "vehicle.damage_report"]})
    ok = mcp_server.ask_text(["vehicle.plate", "vehicle.damage_report"], "", "Claude", insurer)
    assert "Dana's signature: VERIFIED" in ok and "vehicle.plate" in ok.split("Refused:")[0]
    bad = mcp_server.ask_text(["bank.balance"], "We need the balance", "Claude", insurer)
    assert "bank.balance (never shareable" in bad and "Leaks: 0" in bad and "VERIFIED" in bad
    assert dana.get("/api/state").json()["leaks"] == 0


def test_mcp_turn_is_published_as_insurer_plan_with_the_client(world):
    _, insurer = world
    mcp_server.ask_text(["vehicle.plate"], "hello", "Claude", insurer)
    plans = [e["payload"] for e in insurer_app.bus.history if e["type"] == "insurer.plan"]
    assert plans[-1]["source"] == "mcp" and plans[-1]["client"] == "Claude" and plans[-1]["note"] == "hello"


def test_unknown_item_is_not_sent(world):
    _, insurer = world
    assert "Unknown item ids: x.y" in mcp_server.ask_text(["x.y"], "", http=insurer)


def test_servers_down_is_a_sentence_not_a_stack_trace():
    def boom(request):
        raise httpx.ConnectError("down")

    down = httpx.Client(transport=httpx.MockTransport(boom))
    assert "not reachable" in mcp_server.ask_text(["vehicle.plate"], "", http=down)
    assert "not reachable" in mcp_server.status_text(down)


def test_the_mcp_server_never_touches_the_vault_or_keys():
    src = inspect.getsource(mcp_server)
    for forbidden in ("identity", "vault", "gateway", "mandate", "dana_app", "insurer_app"):
        assert f"from . import {forbidden}" not in src and f"import {forbidden}" not in src, forbidden
    assert "from . import catalogue" in src and "vault.json" not in src and "open(" not in src
