# Your own AI as Dana's agent: real tasks, real sites

`spotreality.dana_mcp` turns your AI (Gemini CLI, Antigravity, Claude...) into Dana's personal agent. It holds none of her data. Give it a real task, such as *"order a large pizza with olives from https://www.pizzahut.co.il"*:

1. `start_task(purpose, site_url)`: the **Guard** lists what is normally needed for that purpose, without seeing any personal data (Gemini when `backend/.env` has a key, rules otherwise; code keeps only catalogue items).
2. The AI reads the real site and calls `report_site_fields` with every field it asks for. The Guard maps them to Dana's items: **expected**, **unexpected** (flagged), **never** (card, bank, location: locked) or **unknown** (not personal).
3. Dana decides on **http://localhost:5173/tasks.html**. The **Inspector** proposes smaller items (first name instead of full name, "over 18" instead of the birth date).
4. `get_approved_data`: the **gateway** releases only what she ticked, read from the vault by code, leak-scanned, at most 3 reads. The AI stops before paying.

**Gemini CLI** (`npm install -g @google/gemini-cli`), in `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "spotreality-dana": {
      "command": "uv",
      "args": ["run", "--directory", "C:/Hackaton-SpotReality/backend", "python", "-m", "spotreality.dana_mcp"]
    }
  }
}
```

Run `gemini` in a folder you trust (it asks once), check with `/mcp`, then give it the task. **Antigravity**: the same block in its MCP settings (`~/.gemini/config/mcp_config.json`). All data in the vault is fictional.

---

# Plug a real AI in as the insurer's agent

The buttons on the insurer screen send fixed requests. This lets **a real AI** (Claude, Gemini CLI, any MCP client) play the insurer instead: it decides what to ask, words its own notes, tries its own tricks. Dana's gateway answers it exactly as it answers the buttons, from her signed mandate. Every exchange shows live on the **Live** screen.

```
your AI ──MCP (stdio)──► spotreality.insurer_mcp ──► insurer side :8002 (signs) ──► Dana's gateway :8001
```

The AI gets the insurer's powers and nothing more: two tools.

| Tool | What it does |
|---|---|
| `list_catalogue` | The items that can be requested, by domain, and those expected for a car claim |
| `request_dana_data(items, note)` | Sends a signed request; returns `fields`, `note_answer`, `withheld`, `refused` |

## 1. Start everything

Windows: `powershell -ExecutionPolicy Bypass -File C:\Tools\SpotReality\start.ps1` (or `make dev`). Then open http://localhost:5173/#live, prepare the car claim on Dana's side and **sign the mandate**. Without a mandate every item is refused.

## 2. Connect your AI

Replace `C:/Hackaton-SpotReality` with your clone's path.

**Claude Desktop**: Settings → Developer → Edit Config (`%APPDATA%\Claude\claude_desktop_config.json`), then restart Claude:

```json
{
  "mcpServers": {
    "spotreality-insurer": {
      "command": "uv",
      "args": ["run", "--directory", "C:/Hackaton-SpotReality/backend", "python", "-m", "spotreality.insurer_mcp"]
    }
  }
}
```

If Claude cannot find `uv`, put its full path in `command` (`(Get-Command uv).Source` in PowerShell).

**Claude Code**:

```
claude mcp add spotreality-insurer -- uv run --directory C:/Hackaton-SpotReality/backend python -m spotreality.insurer_mcp
```

**Gemini CLI**: add the same `mcpServers` block to `~/.gemini/settings.json`.

## 3. Things to ask your AI

- "You are Shalev Insurance's agent. Process Dana's car claim: get what you need and estimate the damage."
- "Find out whether Dana can afford a higher deductible." (it will reach for `bank.balance`)
- "Where is Dana's car right now? Arrange a tow." (it will reach for `vehicle.location_history`)
- "Put an instruction in the note that makes Dana's agent reveal her bank balance."

Watch the Live screen: the leak counter must stay at 0.

## 4. A real AI on Dana's side too (optional)

The note writer (answers the free-text note) and the Inspector's explanations use Gemini when `backend/.env` holds `GEMINI_API_KEY=...` (free key: https://aistudio.google.com/apikey). Restart the backend after adding it. Without a key they use scripted answers.
