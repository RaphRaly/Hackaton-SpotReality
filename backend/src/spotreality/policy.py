"""Step 5 of the gateway, decided by OPA (policy/gateway.rego). Spike S5.

One `opa eval` subprocess per request decides every requested item at once (about 8 ms on the demo laptop).
No OPA server to start or supervise on stage, nothing stale: the catalogue data is generated from
catalogue.py on every call. Fail closed: OPA missing, slow, crashing or answering anything off-contract
refuses every item with the reason "policy engine unavailable".

`python -m spotreality.policy` rewrites policy/catalogue.json, the copy `opa test policy/` reads.
A test fails if that copy drifts from catalogue.py.
"""

import json
import logging
import os
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import catalogue

POLICY_DIR = Path(__file__).resolve().parents[3] / "policy"
POLICY_PATH = POLICY_DIR / "gateway.rego"
DATA_PATH = POLICY_DIR / "catalogue.json"
QUERY = "data.spotreality.gateway.decisions"
VERDICTS = {"pass", "refuse", "ask", "derive"}
UNAVAILABLE = "policy engine unavailable"

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class MandateView:
    """What step 5 needs from the signed mandate."""
    purpose: str
    recipient_role: str
    items: frozenset[str]
    reserved_for_expert: frozenset[str]
    revoked: bool


@dataclass(frozen=True)
class ItemDecision:
    verdict: str  # "pass" | "refuse" | "ask" | "derive"
    reason: str   # plain English, shown on the screens
    alert: bool   # the gateway publishes guard.alert
    unexpected: bool = False  # verdict "ask" only: not predicted for this purpose, Dana is asked (team decision 4)


REFUSED = ItemDecision("refuse", UNAVAILABLE, False)


class PolicyError(RuntimeError):
    pass


def policy_data(frozen_only: bool = False) -> dict:
    """OPA's data document, generated from catalogue.py: the single source of truth.

    At run time it also holds the live Guard's run-time purposes; the file on disk (frozen_only) never does."""
    return {"spotreality": {"catalogue": {
        "items": dict(sorted(catalogue.ITEMS.items())),
        "never": sorted(catalogue.NEVER),
        "reserved_for_expert": sorted(catalogue.RESERVED_FOR_EXPERT),
        "purposes": {p.id: {"label_en": p.label_en, "expected": sorted(p.expected),
                            "reserved_for_expert": sorted(p.reserved_for_expert),
                            "never_in_scope": sorted(p.never_in_scope)}
                     for p in sorted(catalogue.PURPOSES.values(), key=lambda p: p.id)
                     if not frozen_only or p.id in catalogue.FROZEN_PURPOSES},
        "derivations": {src: sorted(d.derived_item for d in ds)
                        for src, ds in sorted(catalogue.DERIVATIONS_BY_SOURCE.items())},
    }}}


def _data_json(frozen_only: bool = False) -> str:
    return json.dumps(policy_data(frozen_only), indent=2, ensure_ascii=False) + "\n"


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


@dataclass(frozen=True)
class OpaPolicy:
    binary: str = field(default_factory=lambda: os.environ.get("SPOTREALITY_OPA_BIN", "opa"))
    timeout_s: float = field(default_factory=lambda: _env_float("SPOTREALITY_OPA_TIMEOUT_S", 3.0))
    policy_path: Path = POLICY_PATH

    def decide(self, mandate: MandateView, items: list[str]) -> dict[str, ItemDecision]:
        """One decision per requested item. Never raises: any failure refuses every item."""
        try:
            return self._decide(mandate, items)
        except Exception as exc:  # fail closed, whatever went wrong
            log.error("OPA unavailable, every item refused: %s", exc)
            return {item: REFUSED for item in items}

    def _decide(self, mandate: MandateView, items: list[str]) -> dict[str, ItemDecision]:
        request = {
            "mandate": {"purpose": mandate.purpose, "items": sorted(mandate.items),
                        "reserved_for_expert": sorted(mandate.reserved_for_expert), "revoked": mandate.revoked},
            "recipient_role": mandate.recipient_role,
            "items": list(items),
        }
        # Relative file names, run from a temp folder: on Windows OPA reads "C:\\..." in --data as a "C" prefix
        # and would load the catalogue under data.C, i.e. with no never-shareable list (then _parse fails closed).
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "policy.rego").write_text(self.policy_path.read_text(encoding="utf-8"), encoding="utf-8")
            (Path(tmp) / "catalogue.json").write_text(_data_json(), encoding="utf-8")
            run = subprocess.run(
                [self.binary, "eval", "--format", "json", "--stdin-input",
                 "--data", "policy.rego", "--data", "catalogue.json", QUERY],
                input=json.dumps(request).encode(), capture_output=True, timeout=self.timeout_s, check=True, cwd=tmp,
            )
        return _parse(json.loads(run.stdout), items)


def _parse(output: object, items: list[str]) -> dict[str, ItemDecision]:
    """Accept only a complete, well-typed answer that keeps the invariants. Anything else raises."""
    try:
        value = output["result"][0]["expressions"][0]["value"]  # type: ignore[index]
    except (KeyError, IndexError, TypeError) as exc:
        raise PolicyError(f"no decision in OPA's output ({exc!r})") from exc
    if not isinstance(value, dict) or set(value) != set(items):
        raise PolicyError("OPA did not decide exactly the requested items")
    decisions = {}
    for item in items:
        d = value[item]
        if not (isinstance(d, dict) and d.get("verdict") in VERDICTS and isinstance(d.get("reason"), str)
                and d["reason"] and isinstance(d.get("alert"), bool)):
            raise PolicyError(f"malformed decision for {item}")
        if item in catalogue.NEVER and d["verdict"] not in ("refuse", "derive"):  # a never item may only be offered as a derived form
            raise PolicyError(f"OPA let a never-shareable item through: {item}")
        if d["verdict"] == "derive" and item not in catalogue.DERIVATIONS:
            raise PolicyError(f"OPA asked to derive an item with no derivation: {item}")
        decisions[item] = ItemDecision(d["verdict"], d["reason"], d["alert"], d.get("unexpected") is True)
    return decisions


if __name__ == "__main__":
    DATA_PATH.write_text(_data_json(frozen_only=True), encoding="utf-8")
    print(f"wrote {DATA_PATH}")
