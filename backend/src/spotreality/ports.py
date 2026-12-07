"""The functions each role delivers to the gateway (P2).

Every function here is a SIMULATION until its owner replaces it. Keep the signatures:
the gateway and the tests depend on them, not on the implementation.
"""

from dataclasses import dataclass

from . import catalogue


# --- P1 · Protocol ---------------------------------------------------------------------

@dataclass(frozen=True)
class Verdict:
    ok: bool
    reason: str


def verify_sender(request: dict) -> Verdict:
    """P1: signed request, Agent Card, fresh nonce. SIMULATED: trusts the `sender` field."""
    if request.get("sender") == "impostor":
        return Verdict(False, "signature does not match the insurer's Agent Card")
    return Verdict(True, "sender signature valid (simulated)")


def verify_mandate(mandate_token: dict, request: dict) -> Verdict:
    """P1: Biscuit (or JWS) signature check. SIMULATED: a token flagged as tampered fails."""
    if mandate_token.get("tampered"):
        return Verdict(False, "mandate signature invalid: it was modified after Dana signed it")
    return Verdict(True, "mandate signature valid (simulated)")


# --- P3 · Sandbox ----------------------------------------------------------------------

@dataclass(frozen=True)
class ModuleResult:
    verdict: str  # "ok" | "trapped"
    output: float | None
    reason: str


def run_module(module: str, inputs: dict) -> ModuleResult:
    """P3: run the insurer's Wasm module in wasmtime: no imports, fuel, bounded memory, bounded integer out.

    `inputs` are the fields the gateway allowed; the module only sees those its manifest declares.
    """
    from . import sandbox  # local import: keeps this edit inside the function body

    outcome = sandbox.run(module, inputs)
    return ModuleResult(outcome.verdict, outcome.output, outcome.reason)


# --- P5 · Guard, Inspector, note writer ------------------------------------------------

def expected(purpose: str) -> frozenset[str]:
    """P5 Guard: the expected list for a purpose. Deterministic: frozen template."""
    return catalogue.expected(purpose)


def explain_risk(item: str) -> str:
    """P5 Inspector: why an item is risky, shown to Dana. The LLM may rephrase it; it never decides."""
    derivation = catalogue.DERIVATIONS.get(item)
    return derivation.why if derivation else ""


def write_note(allowed_fields: dict, note: str) -> str:
    """P5 note writer: answers the note with ONLY the allowed fields as context. SIMULATED (scripted)."""
    if "health.er_report" in allowed_fields and "injur" in note.lower():
        return "The driver had a mild injury and was discharged from the ER the same day."
    if allowed_fields:
        return "I can only answer from the items Dana allowed: " + ", ".join(sorted(allowed_fields)) + "."
    return "I have no information Dana allowed me to share for this question."
