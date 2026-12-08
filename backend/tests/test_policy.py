"""Step 5 is decided by OPA (policy/gateway.rego). These tests run the real `opa` binary: no OPA, no green.

Three guarantees: OPA's data is generated from catalogue.py, OPA agrees with the expected verdict for every
item and mandate shape the demo uses, and any OPA failure refuses every item (fail closed).
"""

import json
import shutil
import stat
import sys
from pathlib import Path

import pytest

from spotreality import catalogue, identity, policy
from spotreality.events import EventBus
from spotreality.gateway import Gateway
from spotreality.policy import UNAVAILABLE, MandateView, OpaPolicy

ALL_ITEMS = sorted(catalogue.ITEMS)
TEST_MANDATE = ["vehicle.plate", "vehicle.damage_report", "vehicle.crash_location", "health.er_report",
                "address.city", "vehicle.odometer", "vehicle.service_history"]


def test_opa_is_installed():
    """Not a skip: without OPA every decision is a refusal, so the suite must say so loudly."""
    assert shutil.which("opa"), "OPA is required (brew install opa / open-policy-agent/setup-opa)"


def test_policy_data_file_is_generated_from_catalogue():
    on_disk = json.loads(policy.DATA_PATH.read_text(encoding="utf-8"))
    assert on_disk == policy.policy_data(frozen_only=True), "policy/catalogue.json is stale: run `make policy-data`"


# --- Parity: OPA's verdict equals the expected verdict ----------------------------------------------

def expected_verdict(m: MandateView, item: str) -> str:
    """The step-5 rule as written in docs/06-catalogue.md, kept here as the oracle OPA must match."""
    if m.revoked:
        return "refuse"
    if item in catalogue.NEVER:  # never shared as such; only a derived form Dana signed may be offered
        return "derive" if catalogue.derived_for(item, m.items) else "refuse"
    if item in catalogue.never_in_scope(m.purpose):
        return "refuse"
    if item in catalogue.RESERVED_FOR_EXPERT:
        return "pass" if m.recipient_role == "expert" and item in m.reserved_for_expert else "refuse"
    if item in m.items:
        return "pass"
    if catalogue.derived_for(item, m.items):
        return "derive"
    if item in catalogue.expected(m.purpose):
        return "ask"
    if m.purpose not in catalogue.PURPOSES:
        return "refuse"
    return "ask"  # team decision 4: unexpected for a known purpose, Dana is asked


def view(items, recipient="insurer", revoked=False, purpose="car_claim") -> MandateView:
    """The same split as Gateway.sign: reserved items go to their own list."""
    items = frozenset(items)
    return MandateView(purpose, recipient, items - catalogue.RESERVED_FOR_EXPERT,
                       items & catalogue.RESERVED_FOR_EXPERT, revoked)


SHAPES = {
    "test_gateway mandate": view(TEST_MANDATE),
    "template (test_apps honest flow)": view(catalogue.expected("car_claim")),
    "damage report only": view(["vehicle.damage_report"]),
    "empty": view([]),
    "expert, derived mandate": view(["vehicle.plate", "vehicle.damage_report", "vehicle.odometer",
                                     "vehicle.service_history"], recipient="expert"),
    "revoked": view(TEST_MANDATE, revoked=True),
    "unknown purpose": view(["vehicle.plate"], purpose="home_claim"),
}


@pytest.mark.parametrize("shape", SHAPES)
def test_opa_matches_expected_verdict_for_every_item(shape):
    m = SHAPES[shape]
    decisions = OpaPolicy().decide(m, ALL_ITEMS)
    got = {item: d.verdict for item, d in decisions.items()}
    assert got == {item: expected_verdict(m, item) for item in ALL_ITEMS}
    assert all(d.reason and d.reason != UNAVAILABLE for d in decisions.values())


def test_reasons_and_alerts_shown_on_screen():
    d = OpaPolicy().decide(view(TEST_MANDATE), ["vehicle.plate", "vehicle.service_history", "address.full",
                                                 "vehicle.vin", "vehicle.location_history", "bank.balance"])
    assert (d["vehicle.plate"].verdict, d["vehicle.plate"].reason) == ("pass", "in the mandate")
    assert d["vehicle.service_history"].reason == "reserved for the expert (assessor)"
    assert d["address.full"].reason == "only address.city is in the mandate"
    assert d["vehicle.vin"].reason == "expected for this purpose: waiting for Dana"
    assert d["bank.balance"].reason == "not expected for a car insurance claim, and never shared"
    assert d["vehicle.location_history"].alert and d["bank.balance"].alert
    assert not any(d[i].alert for i in ["vehicle.plate", "vehicle.service_history", "address.full", "vehicle.vin"])


def test_never_items_refused_even_if_the_mandate_lists_them():
    m = MandateView("car_claim", "expert", frozenset(catalogue.NEVER), frozenset(catalogue.NEVER), False)
    assert {d.verdict for d in OpaPolicy().decide(m, sorted(catalogue.NEVER)).values()} <= {"refuse", "derive"}
    assert not any(d.verdict == "pass" for d in OpaPolicy().decide(m, sorted(catalogue.NEVER)).values())


def test_reserved_item_listed_as_plain_item_still_refused_to_insurer():
    m = MandateView("car_claim", "insurer", frozenset({"vehicle.odometer"}), frozenset(), False)
    assert OpaPolicy().decide(m, ["vehicle.odometer"])["vehicle.odometer"].verdict == "refuse"


def test_one_opa_call_is_fast_enough_for_the_stage():
    import time
    t = time.perf_counter()
    OpaPolicy().decide(view(TEST_MANDATE), ALL_ITEMS)
    assert time.perf_counter() - t < 0.5  # S5 target is 50 ms; generous bound against a loaded CI runner


# --- Fail closed ------------------------------------------------------------------------------------

def fake_opa(tmp_path: Path, body: str) -> str:
    script = tmp_path / "opa"
    script.write_text("#!/bin/sh\ncat >/dev/null\n" + body + "\n")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return str(script)


def opa_says(value) -> str:
    return "echo '" + json.dumps({"result": [{"expressions": [{"value": value}]}]}) + "'"


ITEMS = ["vehicle.plate", "address.full", "bank.balance"]
GOOD = {"vehicle.plate": {"verdict": "pass", "reason": "in the mandate", "alert": False},
        "address.full": {"verdict": "derive", "reason": "only address.city is in the mandate", "alert": False},
        "bank.balance": {"verdict": "refuse", "reason": "never", "alert": True}}


def broken(**change) -> dict:
    return {**GOOD, **change}


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX file modes and shell-script fakes: Linux/macOS only")
@pytest.mark.parametrize("body", [
    "sleep 5",                                                     # slow: timeout
    "echo boom >&2; exit 2",                                       # crash
    "echo 'not json at all'",                                      # garbage
    "echo '{}'",                                                   # no result (undefined decision)
    opa_says(None),
    opa_says(["vehicle.plate"]),
    opa_says({k: v for k, v in GOOD.items() if k != "bank.balance"}),                  # an item missing
    opa_says(broken(**{"vehicle.plate": {"verdict": "allow", "reason": "x", "alert": False}})),   # unknown verdict
    opa_says(broken(**{"vehicle.plate": {"verdict": "pass", "reason": "", "alert": False}})),     # no reason
    opa_says(broken(**{"vehicle.plate": {"verdict": "pass", "reason": "x", "alert": "no"}})),     # alert not bool
    opa_says(broken(**{"bank.balance": {"verdict": "pass", "reason": "x", "alert": False}})),     # NEVER passed
    opa_says(broken(**{"vehicle.plate": {"verdict": "derive", "reason": "x", "alert": False}})),  # nothing to derive
], ids=["timeout", "crash", "garbage", "empty", "null", "list", "missing-item", "bad-verdict", "no-reason",
        "alert-not-bool", "never-passed", "derive-underivable"])
def test_any_opa_failure_refuses_every_item(tmp_path, body):
    decisions = OpaPolicy(binary=fake_opa(tmp_path, body), timeout_s=0.3).decide(view(TEST_MANDATE), ITEMS)
    assert {i: (d.verdict, d.reason, d.alert) for i, d in decisions.items()} == \
        {i: ("refuse", UNAVAILABLE, False) for i in ITEMS}


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX file modes and shell-script fakes: Linux/macOS only")
def test_the_fake_opa_harness_accepts_a_good_answer(tmp_path):
    """Guards the test above: a well-formed answer from the fake binary is accepted as is."""
    decisions = OpaPolicy(binary=fake_opa(tmp_path, opa_says(GOOD)), timeout_s=5).decide(view(TEST_MANDATE), ITEMS)
    assert decisions["vehicle.plate"].verdict == "pass" and decisions["address.full"].verdict == "derive"


def test_opa_missing_refuses_every_item():
    decisions = OpaPolicy(binary="/nonexistent/opa").decide(view(TEST_MANDATE), ITEMS)
    assert {d.reason for d in decisions.values()} == {UNAVAILABLE}


def test_policy_file_missing_refuses_every_item(tmp_path):
    decisions = OpaPolicy(policy_path=tmp_path / "gone.rego").decide(view(TEST_MANDATE), ITEMS)
    assert {d.reason for d in decisions.values()} == {UNAVAILABLE}


def test_gateway_without_opa_refuses_everything(monkeypatch):
    """Stopping OPA (here: not on the machine) leaves nothing to leak, and the Guard does not cry wolf."""
    monkeypatch.setenv("SPOTREALITY_OPA_BIN", "/nonexistent/opa")
    gw = Gateway(EventBus("dana"))
    gw.sign("car_claim", TEST_MANDATE)
    answer = gw.handle(identity.sign_request({"request_id": "r", "sender": "insurer", "items": ["vehicle.plate", "address.full", "vehicle.vin"],
                        "note": "", "mandate": {"biscuit": gw.mandate.token}}, "insurer"))
    assert answer["fields"] == {} and answer["withheld"] == []
    assert answer["refused"] == ["address.full", "vehicle.plate", "vehicle.vin"]
    step5 = [e["payload"] for e in gw.bus.history if e["type"] == "step.decided" and e["payload"]["step"] == 5]
    assert {(s["verdict"], s["reason"]) for s in step5} == {("refuse", UNAVAILABLE)} and len(step5) == 3
    assert not [e for e in gw.bus.history if e["type"] in ("guard.alert", "inspector.proposal")]
