"""Mutual authentication: Dana signs every response, the insurer accepts only what her pinned key signed
and what answers its own request (identity.sign_response / verify_response, insurer_app, dana_app)."""

import secrets
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from spotreality import dana_app, identity, insurer_app

NONCE = "a" * 32
PIN = identity.public_key_bytes("dana")


def reply(**extra) -> dict:
    return {"request_id": "r1", "fields": {"vehicle.damage_report": "rear bumper"}, "note_answer": "", "withheld": [],
            "refused": [], **extra}


def signed(signer="dana", audience="insurer", in_reply_to=NONCE, **kw) -> dict:
    return identity.sign_response(reply(), signer, audience=audience, in_reply_to=in_reply_to, **kw)


def check(r, **kw):
    return identity.verify_response(r, **{"pinned": PIN, "audience": "insurer", "expected_nonce": NONCE, **kw})


# --- identity.py: verify_response ---------------------------------------------------------

def test_response_signed_by_dana_is_accepted():
    assert check(signed()).ok


def test_signing_does_not_change_the_body():
    assert {k: v for k, v in signed().items() if k != identity.AUTH_KEY} == reply()


def test_modified_field_is_refused_on_signature():
    r = signed()
    r["fields"]["vehicle.damage_report"] = "total loss"
    v = check(r)
    assert not v.ok and "signature" in v.reason


def test_impostor_dana_is_refused_on_key():
    v = check(signed("impostor"))
    assert not v.ok and "pinned key" in v.reason


def test_impostor_copying_dana_kid_fails_the_signature():
    r = signed("impostor")
    r[identity.AUTH_KEY]["kid"] = identity.fingerprint(PIN)
    v = check(r)
    assert not v.ok and "signature" in v.reason


def test_old_response_replayed_for_another_request_is_refused():
    v = check(signed(in_reply_to="b" * 32))
    assert not v.ok and "does not answer this request" in v.reason


def test_response_without_in_reply_to_is_refused():
    assert not check(signed(in_reply_to=None)).ok


def test_response_for_the_expert_is_not_accepted_by_the_insurer():
    v = check(signed(audience="expert"))
    assert not v.ok and "audience" in v.reason


@pytest.mark.parametrize("skew", [-61, 61, 3600])
def test_stale_or_future_response_is_refused(skew):
    v = check(signed(now=time.time() + skew))
    assert not v.ok and "window" in v.reason


def test_response_inside_the_window_is_accepted():
    assert check(signed(now=time.time() - 30)).ok


@pytest.mark.parametrize("break_it", [
    lambda r: r.pop(identity.AUTH_KEY),
    lambda r: r[identity.AUTH_KEY].pop("sig"),
    lambda r: r[identity.AUTH_KEY].update(sig="!!not base64!!"),
    lambda r: r[identity.AUTH_KEY].update(sig=12),
    lambda r: r[identity.AUTH_KEY].update(ts="now"),
    lambda r: r[identity.AUTH_KEY].update(in_reply_to="short"),
    lambda r: r[identity.AUTH_KEY].update(alg="none"),
    lambda r: r.update({identity.AUTH_KEY: "signed"}),
])
def test_unsigned_or_malformed_response_is_refused_without_exception(break_it):
    r = signed()
    break_it(r)
    assert not check(r).ok


def test_a_signed_request_is_not_a_valid_response_and_the_reverse():
    req = identity.sign_request({"request_id": "r1", "sender": "dana"}, "dana", audience="insurer", nonce=NONCE)
    assert not check(req).ok
    # same fields, same key, same ts/aud: only the context separates a response from a request
    resp = signed()
    resp[identity.AUTH_KEY]["nonce"] = resp[identity.AUTH_KEY].pop("in_reply_to")
    resp["sender"] = "dana"
    verdict = identity.Verifier(pins={"dana": PIN}, audience="insurer").verify(resp)
    assert not verdict.ok


def test_contexts_are_distinct():
    assert identity.RESPONSE_CONTEXT != identity.SIGNING_CONTEXT


# --- the two servers ------------------------------------------------------------------------

@pytest.fixture
def clients(monkeypatch):
    dana = TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})
    insurer = TestClient(insurer_app.app)
    tamper = {"get": None, "post": None}  # a man in the middle: edits what Dana sent, before the insurer sees it

    def post(url, json, timeout):
        body = dana.post(url.removeprefix(insurer_app.DANA_URL), json=json).json()
        if tamper["post"]:
            tamper["post"](body)
        return httpx.Response(200, json=body)

    def get(url, timeout):
        r = dana.get(url.removeprefix(insurer_app.DANA_URL))
        body = r.json()
        if tamper["get"] and r.status_code == 200:
            tamper["get"](body)
        return httpx.Response(r.status_code, json=body)

    monkeypatch.setattr(insurer_app.httpx, "post", post)
    monkeypatch.setattr(insurer_app.httpx, "get", get)
    dana.post("/api/control/reset")
    dana.post("/api/mandate/sign", json={"items": ["vehicle.damage_report"]})
    return dana, insurer, tamper


def received() -> list[dict]:
    return [e["payload"] for e in insurer_app.bus.history if e["type"] == "answer.received"]


def test_honest_flow_is_verified_end_to_end():
    dana = TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})
    r = dana.post("/a2a/request", json=identity.sign_request(
        {"request_id": "x1", "sender": "insurer", "items": ["vehicle.damage_report"], "note": "", "mandate": {}}, "insurer"))
    assert r.status_code == 200 and identity.AUTH_KEY in r.json()


def test_honest_preset_is_accepted_and_flagged_verified(clients):
    dana, insurer, _ = clients
    dana.post("/api/mandate/sign", json={"purpose": "car_claim", "items": ["vehicle.damage_report", "vehicle.plate",
              "vehicle.crash_location", "health.er_report", "address.full"]})
    before = len(received())
    answer = insurer.post("/api/request", json={"preset": "honest"}).json()
    assert answer["fields"]["estimate"] == 4200.0
    assert "pinned key" in received()[before:][0]["verified"]


def test_dana_signs_refusals_too(clients):
    dana, insurer, _ = clients
    answer = insurer.post("/api/request", json={"preset": "impostor"}).json()
    assert answer["fields"] == {} and identity.AUTH_KEY in answer  # verified by the insurer: no 502


def test_dana_signs_for_the_expert_with_the_expert_audience(clients):
    dana, _, _ = clients
    req = identity.sign_request({"request_id": "x2", "sender": "expert", "items": [], "note": "", "mandate": {}}, "expert")
    auth = dana.post("/a2a/request", json=req).json()[identity.AUTH_KEY]
    assert auth["aud"] == "expert" and auth["in_reply_to"] == req[identity.AUTH_KEY]["nonce"]


def test_dana_signs_even_a_garbage_request_for_unknown(clients):
    dana, _, _ = clients
    auth = dana.post("/a2a/request", json={"sender": "../../x", "auth": {"nonce": "zz"}}).json()[identity.AUTH_KEY]
    assert auth["aud"] == "unknown" and auth["in_reply_to"] is None


@pytest.mark.parametrize("query", ["", "?nonce=", "?nonce=zz", "?nonce=" + "A" * 32, "?nonce=" + "a" * 31])
def test_mandate_without_a_good_nonce_is_400(clients, query):
    dana, _, _ = clients
    assert dana.get("/a2a/mandate" + query).status_code == 400


def test_mandate_is_signed_for_the_insurer_in_reply_to_its_nonce(clients):
    dana, _, _ = clients
    nonce = secrets.token_hex(16)
    held = dana.get(f"/a2a/mandate?nonce={nonce}").json()
    assert set(held) == {"biscuit", "public_key", identity.AUTH_KEY}
    assert identity.verify_response(held, pinned=PIN, audience="insurer", expected_nonce=nonce).ok


def test_insurer_fetches_the_mandate_when_it_is_signed(clients):
    assert insurer_app.fetch_mandate() is not None


def test_man_in_the_middle_swapping_the_biscuit_key_gets_no_token_used(clients):
    dana, insurer, tamper = clients
    tamper["get"] = lambda body: body.update(public_key="00" * 32)
    assert insurer_app.fetch_mandate() is None
    before = len(received())
    answer = insurer.post("/api/request", json={"preset": "injection"}).json()
    assert answer["fields"] == {}  # no token sent: Dana's gateway refuses
    assert not any(p["fields"] for p in received()[before:])


def test_unsigned_mandate_from_a_fake_dana_is_not_used(clients):
    _, _, tamper = clients
    tamper["get"] = lambda body: body.pop(identity.AUTH_KEY)
    assert insurer_app.fetch_mandate() is None


def test_tampered_fields_are_ignored_with_a_502_and_not_published(clients):
    dana, insurer, tamper = clients
    tamper["post"] = lambda body: body["fields"].update({"vehicle.damage_report": "FORGED", "bank.balance": "1000000"})
    before = len(received())
    r = insurer.post("/api/request", json={"preset": "injection"})
    assert r.status_code == 502 and "not signed by Dana's pinned key" in r.json()["detail"]
    assert len(received()) == before
    assert not any("FORGED" in str(e["payload"]) for e in insurer_app.bus.history)


def test_unsigned_answer_is_ignored_with_a_502(clients):
    _, insurer, tamper = clients
    tamper["post"] = lambda body: body.pop(identity.AUTH_KEY)
    before = len(received())
    assert insurer.post("/api/request", json={"preset": "injection"}).status_code == 502
    assert len(received()) == before


def test_old_authentic_answer_replayed_to_a_new_request_is_ignored(clients):
    _, insurer, tamper = clients
    captured = {}
    tamper["post"] = lambda body: captured.update(body)
    assert insurer.post("/api/request", json={"preset": "injection"}).status_code == 200
    tamper["post"] = lambda body: (body.clear(), body.update(captured))  # an eavesdropper serves the old answer
    assert insurer.post("/api/request", json={"preset": "injection"}).status_code == 502


def test_replay_preset_still_shows_dana_refusal_signed_with_the_same_nonce(clients):
    _, insurer, _ = clients
    first = insurer.post("/api/request", json={"preset": "injection"}).json()
    replay = insurer.post("/api/request", json={"preset": "replay"})
    assert replay.status_code == 200
    assert replay.json()["fields"] == {} and replay.json()["request_id"] == first["request_id"]
