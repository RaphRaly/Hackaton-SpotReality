# ACE over MCP

**What it proves.** ACE is a universal gateway: any MCP-capable AI agent (Claude Desktop, Claude Code, Cursor, ...)
can plug in as the insurer's AI and talk to Dana through ACE. The brain is the client's own model; our code is only
a thin tool layer. Dana's gateway still decides what leaves (mandate, never-shareable items, Inspector, leak scan).

**Thin by design.** `backend/src/spotreality/mcp_server.py` holds no key and never reads Dana's vault or `.env`. It
only calls the insurer's adapter over HTTP (`ACE_INSURER_URL`, default `http://127.0.0.1:8002`). The adapter holds the
insurer key, signs each request, and verifies Dana's signed answer (mutual auth). A turn driven over MCP appears on
`#talk` as an insurer turn with the badge "AI חיצוני · <client name>" (`insurer.plan` event with `source: "mcp"`).

## Tools

| Tool | Purpose |
|---|---|
| `ace_catalogue()` | Item ids the insurer may ask for, one-line meaning each. Dana's mandate decides what is released. |
| `ace_ask_dana(items, note)` | One request through ACE. Returns passed values, refused items with the reason, withheld items, Dana's AI answer, signature check, leaks. |
| `ace_status()` | Whether Dana signed a mandate: purpose, granted items, expiry. |

Notes: refusal reasons come from the public catalogue rules (never-shareable, expert-only, not in the mandate): Dana's
detailed gateway log stays on her side. The Dana-side leaks counter is owner-only, so the tool reports the leaks
visible in the answer itself.

## Run

Start Dana and the insurer as usual (`make dana`, `make insurer`), have Dana sign a mandate, then:

    make mcp        # = cd backend && uv run python -m spotreality.mcp_server   (stdio)

## Register it

Claude Code:

    claude mcp add ace -- uv --directory /ABS/PATH/TO/backend run python -m spotreality.mcp_server

Claude Desktop (`claude_desktop_config.json`):

    {
      "mcpServers": {
        "ace": {
          "command": "uv",
          "args": ["--directory", "/ABS/PATH/TO/backend", "run", "python", "-m", "spotreality.mcp_server"],
          "env": { "ACE_INSURER_URL": "http://127.0.0.1:8002" }
        }
      }
    }
