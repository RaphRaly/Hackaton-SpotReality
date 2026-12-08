"""Dana's controls (/api/*) answer only to Dana: the owner token, which the insurer's agent never holds."""

import sys

import pytest
from fastapi.testclient import TestClient

from spotreality import dana_app, identity, llm

CONTROLS = [
    ("get", "/api/events"), ("get", "/api/state"),
    ("post", "/api/mandate/draft"), ("post", "/api/mandate/sign"), ("post", "/api/mandate/revoke"),
    ("post", "/api/inspector/decision"), ("post", "/api/control/reset"),
]


@pytest.mark.parametrize("method,path", CONTROLS)
@pytest.mark.parametrize("token", [None, "", "guess", "x" * 43])
def test_controls_refuse_a_caller_without_the_owner_token(method, path, token):
    client = TestClient(dana_app.app)
    headers = {} if token is None else {identity.OWNER_HEADER: token}
    r = getattr(client, method)(path, headers=headers, **({"json": {}} if method == "post" else {}))
    assert r.status_code == 401


def test_the_agent_channel_and_health_stay_open():
    client = TestClient(dana_app.app)
    assert client.get("/api/health").status_code == 200
    assert client.get("/.well-known/agent-card.json").status_code == 200
    assert client.post("/a2a/request", json={}).status_code != 401


def test_dana_with_her_token_reaches_her_controls():
    client = TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})
    assert client.post("/api/control/reset").status_code == 200
    assert client.get("/api/state").status_code == 200


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX file modes and shell-script fakes: Linux/macOS only")
def test_owner_token_is_stable_long_and_never_in_git():
    t = identity.owner_token()
    assert t == identity.owner_token() and len(t) >= 40
    path = identity.keys_dir() / "owner.token"
    assert path.stat().st_mode & 0o077 == 0
    assert (identity.keys_dir() / ".gitignore").read_text(encoding="utf-8").strip() == "*"


def test_warm_up_prefills_the_inspector_cache(monkeypatch):
    llm.reset()
    calls = []
    monkeypatch.setattr(llm, "_complete", lambda system, user: (calls.append(user) or ("The city is enough for this claim.", None)))
    llm.warm_up()
    assert len(calls) == len(llm.catalogue.DERIVATIONS)
    llm.explain_risk("address.full")
    assert len(calls) == len(llm.catalogue.DERIVATIONS)  # served from the cache: instant on stage
    assert llm.last_source("inspector") == "llm"


def test_warm_up_failure_does_not_lock_the_llm_out(monkeypatch):
    llm.reset()
    def fail(system, user):
        llm._state["cooldown_until"] = 10**12
        return None, "LLM call failed: ReadTimeout"
    monkeypatch.setattr(llm, "_complete", fail)
    llm.warm_up()
    assert llm._state["cooldown_until"] == 0.0  # a cold start must not cost the first real request


def test_default_timeout_leaves_room_for_a_real_call():
    assert llm.DEFAULT_TIMEOUT_S >= 6


def test_vault_endpoint_is_owner_only_and_lists_every_memory_item():
    from spotreality import catalogue
    assert TestClient(dana_app.app).get("/api/vault").status_code == 401
    assert TestClient(dana_app.app).get("/api/vault", headers={identity.OWNER_HEADER: "guess"}).status_code == 401
    assert "/api/vault" not in dana_app.OPEN_PATHS
    client = TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})
    data = client.get("/api/vault").json()
    own = {k: v for k, v in data.items() if "derived_from" not in v}
    assert set(own) == {k for k in dana_app.gateway.vault if not k.startswith("_")}
    assert all(set(v) >= {"label_en", "domain", "value", "never"} for v in data.values())
    assert {k for k, v in own.items() if v["never"]} == set(catalogue.NEVER) & set(own)
    assert own["personal.full_name"]["value"] == dana_app.gateway.vault["personal.full_name"]
    assert data["personal.first_name"]["derived_from"] == "personal.full_name"
