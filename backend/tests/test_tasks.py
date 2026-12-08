"""Dana's own AI does a real task: start -> fields -> Dana signs a Biscuit mandate -> release, on the one engine."""

import pytest
from fastapi.testclient import TestClient

from spotreality import catalogue, dana_app, identity, llm, mandate, tasks
from spotreality.gateway import Gateway, load_vault

SITE = "https://www.pizzahut.co.il/checkout"
FIELDS = ["Full name", "Mobile phone", "Street address", "Email", "ID number", "Card number", "Pizza size"]


@pytest.fixture
def world():
    tasks.book.reset()
    client = TestClient(dana_app.app, headers={identity.OWNER_HEADER: identity.owner_token()})
    yield client
    tasks.book.reset()


def start(client, purpose="order a large family pizza with olives for delivery"):
    r = client.post("/agent/tasks", json={"purpose": purpose, "site_url": SITE})
    assert r.status_code == 200, r.text
    return r.json()


def report(client, tid, fields=FIELDS):
    r = client.post(f"/agent/tasks/{tid}/fields", json={"fields": fields})
    assert r.status_code == 200, r.text
    return {f["field"]: f for f in r.json()["fields"]}


def approve(client, tid, items, accept=True):
    r = client.post(f"/api/tasks/{tid}/decision", json={"accept": accept, "approve": items})
    assert r.status_code == 200, r.text
    return r.json()


def read(client, tid):
    return client.get(f"/agent/tasks/{tid}/data").json()


def test_full_flow_releases_only_what_dana_ticked_and_binds_the_domain(world):
    t = start(world)
    assert t["domain"] == "www.pizzahut.co.il" and t["status"] == "guard_ready"
    assert set(t["expected"]) == set(catalogue.expected("food_delivery"))  # one catalogue: the frozen template
    fields = report(world, t["task_id"])
    assert fields["Street address"]["verdict"] == "expected"
    assert fields["Mobile phone"]["verdict"] == "expected"
    assert fields["Full name"]["verdict"] == "expected" and fields["Full name"]["inspector"]["derived"] == "personal.first_name"
    assert fields["Email"]["verdict"] == "unexpected"  # not expected for a food order: Dana must decide
    assert fields["ID number"]["verdict"] == "never"  # the catalogue never shares an ID for a food order
    assert fields["Card number"]["verdict"] == "never"
    assert fields["Pizza size"]["verdict"] == "unknown"
    assert read(world, t["task_id"])["status"] == "awaiting_dana"  # nothing before Dana signs
    # the agent has no way to approve: the decision route is Dana's, owner token only
    assert TestClient(dana_app.app).post(f"/api/tasks/{t['task_id']}/decision", json={"approve": ["personal.email"]}).status_code == 401

    approve(world, t["task_id"], ["personal.first_name", "personal.phone", "address.full"])
    out = read(world, t["task_id"])
    vault = load_vault()
    assert out["status"] == "approved" and out["use_only_on"] == "www.pizzahut.co.il"
    assert out["data"] == {"personal.first_name": "Dana", "personal.phone": vault["personal.phone"],
                           "address.full": vault["address.full"]}
    blob = str(out)
    for secret in (vault["personal.national_id"], vault["payment.card"], vault["personal.email"], "Levinson"):
        assert secret not in blob


def test_never_items_cannot_be_ticked_and_are_never_released(world):
    t = start(world)
    report(world, t["task_id"])
    approve(world, t["task_id"], ["payment.card", "personal.national_id", "bank.balance", "personal.phone"])
    out = read(world, t["task_id"])
    assert set(out["data"]) == {"personal.phone"}
    vault = load_vault()
    assert vault["payment.card"] not in str(out) and vault["personal.national_id"] not in str(out)


def test_an_unexpected_item_is_released_only_if_dana_ticks_it(world):
    t = start(world)
    report(world, t["task_id"])
    approve(world, t["task_id"], ["personal.phone"])
    assert "personal.email" not in read(world, t["task_id"])["data"]
    t2 = start(world)
    report(world, t2["task_id"])
    approve(world, t2["task_id"], ["personal.phone", "personal.email"])
    assert read(world, t2["task_id"])["data"]["personal.email"] == load_vault()["personal.email"]


def test_an_item_the_site_did_not_ask_for_cannot_be_ticked(world):
    t = start(world)
    report(world, t["task_id"], ["Mobile phone"])
    approve(world, t["task_id"], ["personal.phone", "personal.email", "address.full"])
    assert set(read(world, t["task_id"])["data"]) == {"personal.phone"}


def test_dana_refusing_releases_nothing(world):
    t = start(world)
    report(world, t["task_id"])
    approve(world, t["task_id"], [], accept=False)
    assert read(world, t["task_id"])["status"] == "refused"


def test_the_approval_is_a_verifiable_biscuit_bound_to_the_domain(world):
    t = start(world)
    report(world, t["task_id"])
    approve(world, t["task_id"], ["personal.phone", "address.full"])
    task = tasks.book.tasks[t["task_id"]]
    m = task.gw.mandate
    token = {"biscuit": m.token}
    auth = mandate.authority()
    assert auth.verify(token) is None and auth.check_active(token, __import__("time").time()) is None
    source = mandate.authority_source(m.token, auth.public_key_hex)
    assert 'recipient("www.pizzahut.co.il")' in source and 'purpose("food_delivery")' in source
    assert 'right("personal.phone")' in source and "personal.email" not in source and "payment.card" not in source
    assert m.budget == tasks.MAX_READS and m.recipient == "www.pizzahut.co.il"
    # a forged token (signed by another key) is refused
    forged = mandate.Authority().mint(mandate_id="x", recipient="www.pizzahut.co.il", purpose="food_delivery",
                                      items={"personal.email"}, reserved=set(), expires_at=9e9)
    assert auth.verify({"biscuit": forged}) is not None


def test_a_revoked_mandate_releases_nothing(world):
    t = start(world)
    report(world, t["task_id"])
    approve(world, t["task_id"], ["personal.phone"])
    mandate.authority().revoke(tasks.book.tasks[t["task_id"]].gw.mandate.token)
    assert read(world, t["task_id"])["status"] == "refused"


def test_the_fourth_read_is_refused(world):
    t = start(world)
    report(world, t["task_id"])
    approve(world, t["task_id"], ["personal.phone"])
    for _ in range(3):
        assert read(world, t["task_id"])["status"] == "approved"
    out = read(world, t["task_id"])
    assert out["status"] == "exhausted" and "data" not in out


def test_the_leak_scan_blocks_a_planted_value(world, monkeypatch):
    t = start(world)
    report(world, t["task_id"])
    approve(world, t["task_id"], ["address.full"])
    planted = load_vault()["personal.national_id"]
    monkeypatch.setattr(Gateway, "_value", lambda self, item: f"17 HaGefen, ID {planted}")
    out = read(world, t["task_id"])
    assert out["status"] == "blocked" and planted not in str(out)
    assert tasks.book.leaks == 1


def test_a_new_kind_of_task_goes_to_the_live_guard_and_code_filters(world, monkeypatch):
    monkeypatch.setattr(llm, "complete_json", lambda role, *a, **k: llm.JsonAnswer(
        {"items": ["personal.email", "payment.card", "bank.balance", "not.an.item"]}, "llm", "mock"))
    t = start(world, "subscribe to the weekly climbing newsletter")
    assert t["purpose_id"].startswith("custom-") and t["expected"] == ["personal.email"]
    fields = report(world, t["task_id"], ["E-mail", "Credit card"])
    assert fields["E-mail"]["verdict"] == "expected" and fields["Credit card"]["verdict"] == "never"
    approve(world, t["task_id"], ["personal.email", "payment.card"])
    assert set(read(world, t["task_id"])["data"]) == {"personal.email"}


def test_the_llm_mapping_is_checked_by_code(world, monkeypatch):
    def fake(role, system, user, schema):
        if "map form fields" in system.lower() or "MAP" in system.upper():
            return llm.JsonAnswer({"mapping": [{"field": "Sauce", "item": "personal.phone"},
                                                {"field": "Zip", "item": "made.up"}]}, "llm", "mock")
        return llm.JsonAnswer(None, "fallback", "")
    monkeypatch.setattr(llm, "complete_json", fake)
    t = start(world)
    fields = report(world, t["task_id"], ["Sauce", "Zip"])
    assert fields["Sauce"]["item"] == "personal.phone" and fields["Zip"]["item"] is None


def test_bad_inputs_are_refused(world):
    assert world.post("/agent/tasks", json={"purpose": "order pizza", "site_url": "not a url"}).status_code == 400
    assert world.post("/agent/tasks", json={"purpose": " ", "site_url": SITE}).status_code == 400
    assert world.get("/agent/tasks/nope/data").status_code == 400


def test_the_insurer_mandate_is_untouched_by_a_task(world):
    world.post("/api/mandate/sign", json={"purpose": "car_claim", "items": ["vehicle.plate"]})
    before = dana_app.gateway.mandate.mandate_id
    t = start(world)
    report(world, t["task_id"])
    approve(world, t["task_id"], ["personal.phone"])
    assert dana_app.gateway.mandate.mandate_id == before and not dana_app.gateway.mandate.revoked
