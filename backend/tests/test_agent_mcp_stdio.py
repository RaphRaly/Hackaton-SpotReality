"""Dana's own AI, end to end, over the real MCP protocol (stdio), exactly as Claude Desktop, Claude Code or
Gemini CLI would drive it. Only the AI's choices are scripted; the MCP server process, Dana's HTTP server,
the signatures, Biscuit, OPA and the leak scan are all real. Needs the `opa` binary (skipped otherwise)."""

from __future__ import annotations

import asyncio
import functools
import http.server
import json
import os
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from spotreality import dana_app, tasks_api

pytestmark = pytest.mark.skipif(shutil.which("opa") is None, reason="needs the opa binary")
mcp = pytest.importorskip("mcp")
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PUBLIC = Path(__file__).resolve().parents[2] / "frontend" / "public"
BACKEND = Path(__file__).resolve().parents[1]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def servers():
    dana_port, shop_port = _free_port(), _free_port()
    server = uvicorn.Server(uvicorn.Config(dana_app.app, host="127.0.0.1", port=dana_port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(PUBLIC))
    handler.log_message = lambda *a: None
    shop = http.server.ThreadingHTTPServer(("127.0.0.1", shop_port), handler)
    threading.Thread(target=shop.serve_forever, daemon=True).start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{dana_port}", f"http://127.0.0.1:{shop_port}/pizza-shop.html"
    server.should_exit = True
    shop.shutdown()


def _params(dana_url: str) -> StdioServerParameters:
    env = {**os.environ, "DANA_URL": dana_url, "PYTHONUTF8": "1"}
    return StdioServerParameters(command=sys.executable, args=["-m", "spotreality.agent_mcp"], env=env, cwd=str(BACKEND))


def _data(result) -> dict:
    assert not result.isError, result.content
    return json.loads(result.content[0].text)


def _dana_decides(task_id: str, after: float, **kw) -> threading.Thread:
    """Dana, on her screen, a few seconds later: the defaults (normal fields sent, the rest withheld)."""
    def act():
        time.sleep(after)
        tasks_api.book.decide(task_id, {}, **kw)
    t = threading.Thread(target=act)
    t.start()
    return t


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, timeout=120))


def test_tools_are_listed_with_their_instructions(servers):
    dana_url, _ = servers

    async def go():
        async with stdio_client(_params(dana_url)) as (r, w), ClientSession(r, w) as s:
            init = await s.initialize()
            names = {t.name for t in (await s.list_tools()).tools}
            return init, names
    init, names = run(go())
    assert names == {"ace_list_personal_kinds", "ace_start_task", "ace_read_site", "ace_report_fields",
                     "ace_get_approved_data"}
    assert "Never invent personal details" in (init.instructions or "")


def test_pizza_in_hebrew_end_to_end_over_mcp(servers):
    dana_url, shop = servers

    async def go():
        async with stdio_client(_params(dana_url)) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            t = _data(await s.call_tool("ace_start_task", {"request": "תזמין לי פיצה משפחתית עם זיתים", "site_url": shop}))
            rep = _data(await s.call_tool("ace_read_site", {"task_id": t["task_id"], "page_url": shop}))
            early = _data(await s.call_tool("ace_get_approved_data", {"task_id": t["task_id"], "site_url": shop,
                                                                     "wait_seconds": 0}))
            dana = _dana_decides(t["task_id"], after=2)
            got = _data(await s.call_tool("ace_get_approved_data", {"task_id": t["task_id"], "site_url": shop}))
            dana.join()
            other = _data(await s.call_tool("ace_get_approved_data", {"task_id": t["task_id"],
                                                                     "site_url": "https://evil.example/pay"}))
            return t, rep, early, got, other
    t, rep, early, got, other = run(go())
    assert t["guard"]["source"] == "curated"
    assert rep["status"] == "waiting_for_dana" and rep["risk"] in ("high", "medium")
    assert early["status"] == "waiting_for_dana"
    assert got["status"] == "approved", got
    sent = {f["field"].lower(): f["value"] for f in got["fill"]}
    text = json.dumps(got, ensure_ascii=False)
    for secret in ("4580", "passport", "salary"):  # card digits, hidden fields: never in what the AI receives
        assert secret not in json.dumps(sent).lower()
    assert any("card" in x.lower() for x in got["dana_does_herself"] + got["leave_empty"]), text
    assert other["status"] == "refused"  # same mandate, another site: Biscuit and OPA refuse


def test_dana_stops_and_nothing_is_released(servers):
    dana_url, shop = servers

    async def go():
        async with stdio_client(_params(dana_url)) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            t = _data(await s.call_tool("ace_start_task", {"request": "order a family pizza", "site_url": shop}))
            await s.call_tool("ace_report_fields", {"task_id": t["task_id"], "fields": ["Name", "Phone", "Card number"]})
            _dana_decides(t["task_id"], after=1, stop=True).join()
            return _data(await s.call_tool("ace_get_approved_data", {"task_id": t["task_id"], "site_url": shop}))
    out = run(go())
    assert out["status"] == "stopped" and "fill" not in out


def test_gateway_down_gives_a_clear_error_not_a_crash():
    async def go():
        async with stdio_client(_params(f"http://127.0.0.1:{_free_port()}")) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            return _data(await s.call_tool("ace_start_task", {"request": "pizza", "site_url": "https://x.example"}))
    out = run(go())
    assert "unreachable" in out["error"]
