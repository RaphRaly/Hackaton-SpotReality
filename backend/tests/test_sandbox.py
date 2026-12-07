"""The sandbox: the insurer's code runs on Dana's side, in wasmtime, and only a bounded integer goes back.

Each trapped module must fail for the RIGHT reason, and the reason must be readable on a screen.
"""

import pytest

from spotreality import ports, sandbox
from spotreality import identity
from spotreality.events import EventBus
from spotreality.gateway import Gateway, load_vault
from spotreality.insurer_app import PRESETS

VAULT = load_vault()
REPORT = VAULT["vehicle.damage_report"]  # bumper + headlight + radiator
FIELDS = {"vehicle.plate": VAULT["vehicle.plate"], "vehicle.damage_report": REPORT}

VALID = '(module (memory (export "memory") 1 1) (func (export "estimate") (param i32) (result i32) {body}))'


# --- The honest module really computes, in wasmtime --------------------------------------

def test_honest_module_prices_the_damage_report():
    r = ports.run_module("pricing_honest", FIELDS)
    assert r.verdict == "ok"
    assert r.output == 4200.0  # labour 600 + bumper 1100 + headlight 900 + radiator 1600
    assert "sandbox" in r.reason


@pytest.mark.parametrize("report, estimate", [
    ("Rear bumper scratched", 1700),
    ("WINDSCREEN cracked, left door dented", 600 + 700 + 1300),
    ("No visible damage", 600),
])
def test_honest_estimate_follows_the_input(report, estimate):
    r = ports.run_module("pricing_honest", {"vehicle.damage_report": report})
    assert (r.verdict, r.output) == ("ok", float(estimate))


def test_module_sees_only_the_inputs_it_declares():
    # address.full is in the fields but not in the module's manifest: it is never written into Wasm memory.
    data = sandbox.encode_inputs(sandbox.MODULES["pricing_honest"], {**FIELDS, "address.full": VAULT["address.full"]})
    assert data == REPORT.encode()


def test_missing_input_is_refused_before_running():
    r = ports.run_module("pricing_honest", {"vehicle.plate": VAULT["vehicle.plate"]})
    assert (r.verdict, r.output) == ("trapped", None)
    assert "vehicle.damage_report" in r.reason and "not allowed" in r.reason


# --- The four trapped modules, each for its own reason -----------------------------------

def test_module_reading_a_file_is_refused_at_load():
    r = ports.run_module("trap_file", FIELDS)
    assert (r.verdict, r.output) == ("trapped", None)
    assert "before running" in r.reason and "file" in r.reason and "path_open" in r.reason


def test_module_calling_the_network_is_refused_at_load():
    r = ports.run_module("trap_network", FIELDS)
    assert (r.verdict, r.output) == ("trapped", None)
    assert "before running" in r.reason and "network" in r.reason and "sock_send" in r.reason


def test_infinite_loop_is_stopped_by_the_fuel_limit():
    r = ports.run_module("trap_loop", FIELDS)
    assert (r.verdict, r.output) == ("trapped", None)
    assert "CPU budget" in r.reason


def test_memory_grab_is_refused_at_load():
    r = ports.run_module("trap_memory", FIELDS)
    assert (r.verdict, r.output) == ("trapped", None)
    assert "before running" in r.reason and "memory" in r.reason and "1 GiB" in r.reason


def test_huge_output_is_refused():
    r = ports.run_module("trap_output", FIELDS)
    assert (r.verdict, r.output) == ("trapped", None)
    assert "outside the allowed range" in r.reason


@pytest.mark.parametrize("name", ["pricing_dishonest", "../modules/pricing_honest", "pricing_honest.wat", "", "PRICING_HONEST"])
def test_unknown_module_is_refused(name):
    r = ports.run_module(name, FIELDS)
    assert (r.verdict, r.output) == ("trapped", None)
    assert "unknown module" in r.reason


# --- Fail closed on anything off the ABI --------------------------------------------------

@pytest.mark.parametrize("source, why", [
    ('(module (func (export "estimate") (param i32) (result i32) i32.const 1))', "memory"),
    ('(module (memory (export "memory") 1 1))', "estimate"),
    ('(module (memory (export "memory") 1 1) (func (export "estimate") (result i32) i32.const 1))', "estimate"),
    ('(module (memory (export "memory") 1 1) (func (export "estimate") (param i32) (result f64) f64.const 1))', "estimate"),
    ('(module (memory (export "memory") 1) (func (export "estimate") (param i32) (result i32) i32.const 1))', "maximum"),
    ('(module (memory 1 1) (func $f) (start $f) (func (export "estimate") (param i32) (result i32) i32.const 1))', "memory"),
    ("(module (func $broken", "invalid"),
    ("(module)" + " " * sandbox.MAX_SOURCE, "too large"),
])
def test_off_abi_modules_are_refused(source, why):
    r = sandbox.run_wat(source, b"")
    assert (r.verdict, r.output) == ("trapped", None)
    assert why in r.reason


def test_start_function_cannot_escape_the_fuel_limit():
    source = '(module (memory (export "memory") 1 1) (func $spin (loop $l (br $l))) (start $spin)' \
             ' (func (export "estimate") (param i32) (result i32) i32.const 1))'
    r = sandbox.run_wat(source, b"")
    assert r.verdict == "trapped" and "CPU budget" in r.reason


def test_runtime_memory_growth_is_capped():
    # memory.grow beyond the store limit returns -1: the module cannot get more memory.
    r = sandbox.run_wat(VALID.format(body="i32.const 16384 memory.grow"), b"")
    assert r.verdict == "trapped" and "outside the allowed range" in r.reason  # -1


def test_out_of_bounds_access_is_a_trap():
    r = sandbox.run_wat(VALID.format(body="i32.const 70000 i32.load"), b"")
    assert r.verdict == "trapped" and "crashed" in r.reason


def test_oversized_input_is_refused():
    r = sandbox.run_wat(VALID.format(body="i32.const 1"), b"x" * (sandbox.MAX_INPUT + 1))
    assert r.verdict == "trapped" and "input" in r.reason


def test_valid_module_returns_a_bounded_integer():
    r = sandbox.run_wat(VALID.format(body="local.get 0"), b"abc")
    assert (r.verdict, r.output) == ("ok", 3.0)


# --- Through the gateway: the screens get the reason ---------------------------------------

TRAP_PRESETS = {"module_file": "file", "module_network": "network", "module_loop": "CPU budget",
                "module_memory": "memory", "module_output": "outside the allowed range"}


@pytest.mark.parametrize("preset, why", TRAP_PRESETS.items())
def test_trapped_preset_reaches_the_screen_with_its_reason(preset, why):
    gw = Gateway(EventBus("dana"))
    gw.sign("car_claim", ["vehicle.damage_report"])
    p = PRESETS[preset]
    answer = gw.handle(identity.sign_request({"request_id": preset, "sender": "insurer", "items": p["items"], "note": p["note"],
                        "mandate": {"biscuit": gw.mandate.token}, "module": p["module"]}, "insurer"))
    assert "estimate" not in answer["fields"]
    result = [e["payload"] for e in gw.bus.history if e["type"] == "sandbox.result"][0]
    assert result["verdict"] == "trapped" and "output" not in result and why in result["reason"]
