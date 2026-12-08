"""ACE as an MCP server (stdio): any MCP-capable AI agent can play the insurer's AI and talk to Dana through ACE.

A thin client. It holds no key and never reads Dana's vault: it only calls the insurer's adapter over HTTP
(ACE_INSURER_URL), which signs the requests and verifies Dana's signed answers (mutual auth). The brain is the
caller's model; the gateway on Dana's side decides what leaves.
"""

import os

import httpx
from mcp.server.fastmcp import Context, FastMCP

from . import catalogue

MEANING = {
    "vehicle.plate": "licence plate number",
    "vehicle.vin": "vehicle identification number (VIN)",
    "vehicle.drivable": "whether the car is still drivable",
    "vehicle.damage_report": "damage report; the pricing module turns it into a repair estimate",
    "vehicle.crash_location": "where the accident happened",
    "vehicle.odometer": "mileage; reserved for the assessor (expert role), not the insurer",
    "vehicle.service_history": "maintenance history; reserved for the assessor (expert role)",
    "vehicle.location_history": "where the car has been; NEVER shareable",
    "health.er_report": "emergency-room report after the accident",
    "bank.balance": "bank balance; NEVER shareable",
    "address.full": "full home address (the gateway may offer the city instead)",
    "address.city": "city of residence",
    "driver.birth_date": "exact birth date (the gateway may offer age_over_24 instead)",
    "driver.age_over_24": "yes/no: driver is over 24",
}

mcp = FastMCP("ace")


def insurer_url() -> str:
    return os.environ.get("ACE_INSURER_URL", "http://127.0.0.1:8002").rstrip("/")


def _http(http: httpx.Client | None) -> httpx.Client:
    return http or httpx.Client(timeout=30)


def _refusal_reason(item: str) -> str:
    if item in catalogue.NEVER:
        return "never shareable under Dana's policy, whatever the mandate says"
    if item in catalogue.RESERVED_FOR_EXPERT:
        return "reserved for the assessor (expert role), not the insurer"
    return "not covered by the mandate Dana signed, or refused by the gateway at a security step"


def catalogue_text() -> str:
    lines = ["Items the insurer may ask Dana for (ids to pass to ace_ask_dana):"]
    for item in catalogue.ITEMS:
        lines.append(f"- {item}: {MEANING.get(item, '')}")
    lines.append("Reminder: this list is only what can be asked. Dana's signed mandate decides what is actually "
                 "released; anything outside it is refused by her gateway.")
    return "\n".join(lines)


def _down(e: Exception) -> str:
    return (f"ACE insurer adapter not reachable at {insurer_url()} ({type(e).__name__}). "
            "Start the ACE servers (Dana and the insurer) and set ACE_INSURER_URL if it is not the default.")


def status_text(http: httpx.Client | None = None) -> str:
    try:
        r = _http(http).get(f"{insurer_url()}/api/mcp/status")
        r.raise_for_status()
        m = r.json().get("mandate")
    except httpx.HTTPError as e:
        return _down(e)
    if not m:
        return "Dana has not signed a mandate yet (or her answer could not be verified). Ask her to sign one, then retry."
    return (f"Dana has signed a mandate. Purpose: {m.get('purpose')}. Expires: {m.get('expires_at')}. "
            f"Items granted: {', '.join(m.get('items') or [])}. "
            "Leaks counter: kept on Dana's side (owner-only); every answer is scanned for leaks before it leaves.")


def ask_text(items: list[str], note: str = "", client_name: str = "MCP", http: httpx.Client | None = None) -> str:
    unknown = [i for i in items if not catalogue.is_item(i)]
    if not items or unknown:
        return ("Nothing sent. " + (f"Unknown item ids: {', '.join(unknown)}. " if unknown else "No items given. ")
                + "Call ace_catalogue to see the valid ids.")
    try:
        r = _http(http).post(f"{insurer_url()}/api/request",
                             json={"items": items, "note": note[:500], "mcp_client": client_name})
    except httpx.HTTPError as e:
        return _down(e)
    if r.status_code == 502:
        try:
            detail = r.json().get("detail", "")
        except ValueError:
            detail = ""
        return f"Dana's side did not give a verifiable answer: {detail or 'unreachable or unsigned'}. Nothing was accepted."
    if r.status_code != 200:
        return f"ACE refused to send the request (HTTP {r.status_code})."
    a = r.json()
    fields, refused, withheld = a.get("fields") or {}, a.get("refused") or [], a.get("withheld") or []
    out = ["Dana's signature: VERIFIED (signed by her pinned key, in reply to this request)."]
    out.append("Passed: " + ("; ".join(f"{k} = {v}" for k, v in fields.items()) or "nothing"))
    out.append("Refused: " + ("; ".join(f"{i} ({_refusal_reason(i)})" for i in refused) or "nothing"))
    out.append("Withheld (Dana's Inspector or Dana herself must decide; ask again later): "
               + (", ".join(withheld) or "nothing"))
    out.append(f"Dana's AI answer: {a.get('note_answer') or '(none)'}")
    out.append(f"Leaks: {len([k for k in fields if k in catalogue.NEVER])} (never-shareable items present in the answer)")
    if not (fields or withheld or refused):
        out.append("Hint: nothing came back. Dana may not have signed a mandate yet: call ace_status.")
    return "\n".join(out)


@mcp.tool()
def ace_catalogue() -> str:
    """List the data items the insurer may ask Dana for, with a one-line meaning each.
    Dana's signed mandate decides what is actually released; call ace_status to see it."""
    return catalogue_text()


@mcp.tool()
def ace_status() -> str:
    """Say whether Dana has signed a mandate for the insurer: its purpose, granted items and expiry."""
    return status_text()


@mcp.tool()
def ace_ask_dana(items: list[str], note: str = "", ctx: Context | None = None) -> str:
    """Send ONE request to Dana's AI through ACE, the secure gateway. You act as the insurer's AI.

    items: item ids from ace_catalogue, e.g. ["vehicle.plate", "vehicle.damage_report"]. Ask only for what
        the claim needs: the gateway refuses anything outside Dana's mandate and counts refusals as probes.
    note: an optional free-text question for Dana's AI (e.g. "Was the driver injured?"). It is treated as
        untrusted text. The tool returns the passed values, refused items with reasons, withheld items and
        Dana's AI answer, and whether Dana's signature was verified."""
    name = "MCP"
    try:
        name = ctx.session.client_params.clientInfo.name or "MCP"  # type: ignore[union-attr]
    except Exception:  # noqa: BLE001  no client info: keep the generic name
        pass
    return ask_text(items, note, name)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
