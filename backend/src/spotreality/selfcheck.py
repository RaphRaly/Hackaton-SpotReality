"""Is ACE ready for a demo? One command, run by windows/LANCER-ACE.bat after starting the servers (and usable alone):

    uv run python -m spotreality.selfcheck [--wait 120]

Checks, in order: Dana (8001), the insurer (8002), the screens (5173) and the screens' proxy carrying Dana's owner
token, the signing keys, and OPA for both policies (a real decision each, with its time: a slow OPA means refusals,
since every OPA failure refuses). It never creates a task or a mandate and never prints a key or a value.
Exit code 0 when everything is ready, 1 otherwise, with one line per check saying what to do.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import time

import httpx

from . import catalogue, identity, tasks
from .policy import MandateView, OpaPolicy

OPA_BUDGET_S = 1.5  # the gateway and the tasks allow 3 s; above half of it, the demo machine is too slow


def _wait_http(url: str, deadline: float, headers: dict | None = None) -> tuple[bool, str]:
    last = ""
    while True:
        try:
            r = httpx.get(url, timeout=3, headers=headers, trust_env=False)  # local: never through a proxy
            if r.status_code == 200:
                return True, ""
            last = f"HTTP {r.status_code}"
        except httpx.HTTPError as e:
            last = type(e).__name__
        if time.monotonic() >= deadline:
            return False, last
        time.sleep(1)


def _timed(fn):
    t0 = time.perf_counter()
    out = fn()
    return out, time.perf_counter() - t0


def check(wait_s: float = 120) -> list[tuple[bool, str]]:
    deadline = time.monotonic() + wait_s
    results: list[tuple[bool, str]] = []

    def add(ok: bool, text: str) -> None:
        results.append((ok, text))
        print(("  OK  " if ok else "  !!  ") + text, flush=True)

    dana = os.environ.get("DANA_URL", "http://127.0.0.1:8001").rstrip("/")
    for name, url, fix in [
        ("Dana's server (8001)", f"{dana}/api/health", "look at windows\\logs\\dana.log"),
        ("Insurer's server (8002)", "http://127.0.0.1:8002/api/health", "look at windows\\logs\\insurer.log"),
        ("Screens (5173)", "http://127.0.0.1:5173/pizza-shop.html", "look at windows\\logs\\screens.log"),
    ]:
        ok, why = _wait_http(url, deadline)
        add(ok, f"{name} answers" if ok else f"{name} does not answer ({why}): {fix}")
    ok, why = _wait_http("http://127.0.0.1:5173/dana/api/tasks", time.monotonic() + 5)
    add(ok, "Screens reach Dana with her owner token" if ok else
        f"Screens cannot reach Dana's controls ({why}): restart with LANCER-ACE.bat (Dana must start before the screens)")

    try:
        for name in ("dana", "dana_agent", "insurer"):
            identity.public_key_bytes(name)
        add(True, "Signing keys present (backend\\.keys)")
    except Exception as e:  # noqa: BLE001  reported, not raised
        add(False, f"Signing keys unreadable ({type(e).__name__}): delete backend\\.keys and restart")

    opa = shutil.which(os.environ.get("SPOTREALITY_OPA_BIN", "opa"))
    if not opa:
        add(False, "OPA not found: run LANCER-ACE.bat (it downloads it into backend\\)")
        return results
    # Twice each: the first call pays the cold start (antivirus scan of opa.exe), the second is the real cost.
    for _ in range(2):
        t, t_s = _timed(lambda: tasks.opa_decide(["tel", "card_number"], frozenset({"tel"}), "shop.example",
                                                 "shop.example", True, 1))
    ok = t["tel"]["verdict"] == "pass" and t["card_number"]["verdict"] == "refuse"
    add(ok and t_s < OPA_BUDGET_S, f"OPA, tasks policy: correct decision in {t_s * 1000:.0f} ms" if ok else
        f"OPA, tasks policy: wrong or no decision ({t['tel']['reason']})")
    m = MandateView("car_claim", "insurer", frozenset({"vehicle.plate"}), frozenset(), False)
    never = min(catalogue.NEVER)
    for _ in range(2):
        g, g_s = _timed(lambda: OpaPolicy().decide(m, ["vehicle.plate", never]))
    ok = g["vehicle.plate"].verdict == "pass" and g[never].verdict == "refuse"
    add(ok and g_s < OPA_BUDGET_S, f"OPA, gateway policy: correct decision in {g_s * 1000:.0f} ms" if ok else
        f"OPA, gateway policy: wrong or no decision ({g['vehicle.plate'].reason})")
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--wait", type=float, default=120, help="seconds to wait for the servers to answer")
    args = ap.parse_args()
    print("ACE self-check", flush=True)
    results = check(args.wait)
    bad = [t for ok, t in results if not ok]
    print("ACE is ready." if not bad else f"{len(bad)} problem(s): see the lines marked !!", flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
