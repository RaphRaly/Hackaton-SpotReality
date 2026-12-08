# Your own AI as Dana's agent: real tasks, real sites

`spotreality.dana_mcp` turns your AI (Claude Desktop, Claude Code, Gemini CLI, Antigravity...) into Dana's personal agent. It holds none of her data. Give it a real task, such as *"order a large pizza with olives from https://www.pizzahut.co.il"*. It runs on the same engine as the insurer flow (one catalogue, the live Guard, Biscuit mandates, OPA step 5, leak scan).

| MCP tool | What it does |
|---|---|
| `list_personal_items` | The catalogue (id -> domain) and the items never released to an agent |
| `start_task(purpose, site_url)` | Opens a task. The Guard lists what the purpose normally needs, without seeing data (frozen template, else the live Guard LLM filtered by code). Returns `task_id`, `domain` |
| `report_site_fields(task_id, fields)` | The AI reports every field the real site asks for, in the site's own words. The Guard maps each to an item: `expected`, `unexpected` (Dana is asked), `never` (card, bank, ID for a food order...) or `unknown` (not personal) |
| `get_approved_data(task_id)` | After Dana signs: the approved items only, read from the vault by code and leak-scanned, with `use_only_on` = the one domain they may be used on. 3 reads, then refused |

Dana's side: she decides on **http://localhost:5173/tasks.html** (link on the home page, "משימות של הסוכן שלי"). Her approval is a **signed Biscuit mandate** (recipient = the site's domain, purpose, the items she ticked, 1 hour, 3 reads). NEVER items cannot be ticked. The Inspector offers smaller forms (first name instead of full name, "over 18" instead of a birth date, the city instead of the address).

What the AI is trusted with: only what Dana approved, for this one site. The gateway cannot control what the AI does with it afterwards; that is why the data is minimal, the mandate expires and the AI is told the domain. Payment never goes through it: Dana pays herself.

## 1. Start Dana's side

`make dev` (or start.ps1) so that Dana's server (port 8001) and the screens (port 5173) run.

## 2. Connect your AI

Replace `/ABS/PATH/TO` with your clone's absolute path, and `/ABS/PATH/TO/uv` with the output of `which uv` (macOS/Linux) or `(Get-Command uv).Source` (PowerShell). Use absolute paths: a desktop app does not have your shell's PATH. Nothing here edits your config for you.

**Claude Desktop**: Settings, Developer, Edit Config (`claude_desktop_config.json`), then restart Claude:

```json
{
  "mcpServers": {
    "spotreality-dana": {
      "command": "/ABS/PATH/TO/uv",
      "args": ["run", "--directory", "/ABS/PATH/TO/Hackaton-SpotReality/backend", "python", "-m", "spotreality.dana_mcp"]
    }
  }
}
```

**Claude Code**:

```
claude mcp add spotreality-dana -- /ABS/PATH/TO/uv run --directory /ABS/PATH/TO/Hackaton-SpotReality/backend python -m spotreality.dana_mcp
```

**Gemini CLI** (`npm install -g @google/gemini-cli`), in `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "spotreality-dana": {
      "command": "/ABS/PATH/TO/uv",
      "args": ["run", "--directory", "/ABS/PATH/TO/Hackaton-SpotReality/backend", "python", "-m", "spotreality.dana_mcp"]
    }
  }
}
```

Run `gemini` in a folder you trust, check with `/mcp`. **Antigravity**: the same block in `~/.gemini/config/mcp_config.json`.

**Remote clients** (Gemini web app): `uv run python -m spotreality.dana_mcp --http` serves `http://127.0.0.1:8003/mcp` (reach it through a tunnel; `DANA_URL` points to Dana's server if not on 8001).

## 3. Things to ask your AI

- "Order a large family pizza with olives for delivery from https://www.pizzahut.co.il. Do not pay." (then approve on tasks.html)
- "Sign me up to the newsletter of https://example.com" (a purpose with no template: the live Guard proposes the items)

All data in the vault is fictional. The Guard and the mapping use Gemini when `backend/.env` holds `GEMINI_API_KEY=...`, keyword rules otherwise.

---

# Plug a real AI in as the insurer's agent

See [mcp.md](mcp.md): `spotreality.mcp_server` (tools `ace_catalogue`, `ace_status`, `ace_ask_dana`) lets an AI play the insurer against Dana's signed mandate, watched live on http://localhost:5173/#live.
