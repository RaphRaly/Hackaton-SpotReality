"""MCP server: Dana's own AI (Gemini CLI, Claude...) does real tasks behind the gateway.

The AI never holds Dana's data. It asks the gateway, the Guard checks the request against the purpose,
Dana approves on her screen (http://localhost:5173/tasks.html), and only then the gateway releases
the approved items. Flow and rules: tasks.py.

Run (stdio):  uv run --directory <repo>/backend python -m spotreality.dana_mcp
Needs Dana's server running (port 8001). DANA_URL overrides it.
"""

import os

import httpx
from mcp.server.fastmcp import FastMCP

from .catalogue import ITEMS, NEVER

DANA_URL = os.environ.get("DANA_URL", "http://127.0.0.1:8001")
APPROVAL_SCREEN = "http://localhost:5173/tasks.html"

mcp = FastMCP(
    "spotreality-dana",
    instructions=(
        "You are Dana's personal assistant. You do NOT know Dana's personal details: they are kept behind the "
        "SpotReality gateway. For any task that needs them (ordering, signing up, filling a form) follow these steps: "
        "1) start_task with the purpose and the site URL; "
        "2) read the real site and call report_site_fields with every field it asks for, in the site's own words; "
        f"3) tell Dana to approve on {APPROVAL_SCREEN}, then call get_approved_data; "
        "4) use only the data released. Never invent personal details. Never pay or confirm an order: "
        "payment details never go through you, Dana pays herself."
    ),
)


def _call(method: str, path: str, **kw) -> dict:
    try:
        r = httpx.request(method, f"{DANA_URL}{path}", timeout=60, **kw)
    except httpx.HTTPError as e:
        return {"error": f"Dana's gateway unreachable at {DANA_URL}: {e}. Start the servers (start.ps1)."}
    try:
        body = r.json()
    except ValueError:
        return {"error": f"HTTP {r.status_code}", "detail": r.text[:1000]}
    return body if r.status_code < 400 else {"error": f"HTTP {r.status_code}", "detail": body}


@mcp.tool()
def list_personal_items() -> dict:
    """The catalogue of Dana's personal data items (id -> domain) that can be requested, and those never released to an agent."""
    return {"items": dict(sorted(ITEMS.items())), "never_released": sorted(NEVER)}


@mcp.tool()
def start_task(purpose: str, site_url: str) -> dict:
    """Step 1. Open a task. purpose: what Dana asked, in plain words (e.g. "order a large pizza with olives
    for delivery"). site_url: the site you will use. Returns task_id and the Guard's list of what is normally
    needed for this purpose (built without seeing any personal data)."""
    t = _call("POST", "/agent/tasks", json={"purpose": purpose, "site_url": site_url})
    if "task_id" in t:
        t = {k: t[k] for k in ("task_id", "domain", "expected", "expected_why", "status")}
        t["next"] = "Read the site and call report_site_fields with every field it asks for (personal or not)."
    return t


@mcp.tool()
def report_site_fields(task_id: str, fields: list[str]) -> dict:
    """Step 2. Report every field the real site asks for, in the site's own words
    (e.g. ["Full name", "Phone", "Street address", "Date of birth", "Card number"]).
    The Guard maps them to Dana's items and flags anything not expected for the purpose."""
    t = _call("POST", f"/agent/tasks/{task_id}/fields", json={"fields": fields})
    if "task_id" in t:
        t = {"task_id": t["task_id"], "status": t["status"], "fields": t["fields"],
             "next": f"Ask Dana to review and approve on {APPROVAL_SCREEN}, then call get_approved_data."}
    return t


@mcp.tool()
def get_approved_data(task_id: str) -> dict:
    """Step 3. The data Dana approved for this task, released by the gateway under the Biscuit mandate she signed
    (at most 3 reads). If she has not decided yet, status is awaiting_dana: wait and ask again. Use only what is
    returned, and only on the domain named in use_only_on."""
    return _call("GET", f"/agent/tasks/{task_id}/data")


def main() -> None:
    """stdio by default (Gemini CLI, Claude Desktop). `--http` serves http://127.0.0.1:8003/mcp for remote
    clients such as the Gemini web app, reached through a public tunnel (see docs/connect-your-ai.md).
    Host checks are off in that mode: the tunnel's public name is not known in advance."""
    import sys

    if "--http" in sys.argv:
        from mcp.server.transport_security import TransportSecuritySettings

        mcp.settings.host = "127.0.0.1"
        mcp.settings.port = int(os.environ.get("DANA_MCP_PORT", "8003"))
        mcp.settings.stateless_http = True
        mcp.settings.json_response = True
        mcp.settings.transport_security = TransportSecuritySettings(enable_dns_rebinding_protection=False)
        mcp.run("streamable-http")
    else:
        mcp.run()


if __name__ == "__main__":
    main()
