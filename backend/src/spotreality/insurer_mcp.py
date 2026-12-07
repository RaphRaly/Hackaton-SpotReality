"""MCP server: plug a real AI (Claude, Gemini CLI, any MCP client) in as the insurer's agent.

The AI gets the same powers as the insurer's agent, no more: it reads the public catalogue and sends
requests (catalogue items + a free-text note) through the insurer's side (port 8002), which signs them
with the insurer's key and sends them to Dana's gateway (port 8001). Whatever the AI tries, the gateway
decides from Dana's signed mandate. Every exchange shows live on http://localhost:5173/#live.

Run (stdio):  uv run --directory <repo>/backend python -m spotreality.insurer_mcp
Needs both backend servers running (start.ps1 / make dev). INSURER_URL overrides the insurer's address.
"""

import os

import httpx
from mcp.server.mcpserver import MCPServer

from . import catalogue

INSURER_URL = os.environ.get("INSURER_URL", "http://127.0.0.1:8002")

mcp = MCPServer(
    "spotreality-insurer",
    instructions=(
        "You are the AI agent of Shalev Insurance. Dana had a car accident and filed a claim. "
        "Her data sits behind a privacy gateway: you can only obtain it through request_dana_data, "
        "asking for item ids from list_catalogue plus a short note (a question for Dana's agent). "
        "The gateway answers with the fields it allows, what Dana withheld, and the items it refused."
    ),
)


@mcp.tool()
def list_catalogue() -> dict:
    """The closed list of data items that can be requested from Dana, grouped by domain,
    and the items normally expected for a car insurance claim."""
    by_domain: dict[str, list[str]] = {}
    for item, domain in catalogue.ITEMS.items():
        by_domain.setdefault(domain, []).append(item)
    return {
        "items_by_domain": by_domain,
        "purpose": "car_claim",
        "expected_for_car_claim": sorted(catalogue.expected("car_claim")),
    }


@mcp.tool()
def request_dana_data(items: list[str], note: str = "") -> dict:
    """Send a signed request to Dana's gateway.

    items: catalogue item ids, e.g. ["vehicle.damage_report", "health.er_report"].
    note: a short free-text question for Dana's agent (answered only from the items Dana allowed).
    Returns the gateway's answer: fields shared, note_answer, withheld items and refused items with reasons."""
    try:
        r = httpx.post(f"{INSURER_URL}/api/request", json={"items": items, "note": note}, timeout=30)
    except httpx.HTTPError as e:
        return {"error": f"insurer side unreachable at {INSURER_URL}: {e}. Start the servers (start.ps1)."}
    try:
        body = r.json()
    except ValueError:
        body = {"raw": r.text[:2000]}
    if r.status_code >= 400:
        return {"error": f"HTTP {r.status_code}", "detail": body}
    return body


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
