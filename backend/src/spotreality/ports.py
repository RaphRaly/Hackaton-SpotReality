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
    """P1: signed request against the pinned Agent Card, audience, fresh timestamp, single-use nonce. REAL."""
    from . import identity  # local import: the change stays inside this function body
    try:
        check = identity.verify(request)
    except Exception:
        return Verdict(False, "sender identity could not be checked")
    return Verdict(check.ok, check.reason)


def verify_mandate(mandate_token: dict, request: dict) -> Verdict:
    """P1: Biscuit check (spotreality/mandate.py): Dana's Ed25519 signature, and appended blocks only restrict."""
    from . import mandate  # imported here so this function stays the only change in ports.py
    problem = mandate.authority().verify(mandate_token)
    if problem:
        return Verdict(False, problem)
    return Verdict(True, "mandate signed by Dana (Biscuit, Ed25519); any attenuation only restricts")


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


def explain_risk(item: str, purpose: str = "car_claim", lang: str = "en") -> str:
    """P5 Inspector: why an item is risky, shown to Dana. The LLM may rephrase it; it never decides.

    The LLM sees the item name and purpose only, never a vault value; scripted text on any doubt (llm.py).
    """
    from . import llm

    return llm.explain_risk(item, purpose, lang).text


def write_note(allowed_fields: dict, note: str) -> str:
    """P5 note writer: answers the note with ONLY the allowed fields as context.

    Gemini when a key is set and its answer passes the post-check; the scripted answer otherwise (llm.py).
    """
    from . import llm

    return llm.write_note(allowed_fields, note).text
