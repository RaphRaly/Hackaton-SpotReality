# Tasks: Dana's own AI does real things, behind ACE

Dana connects her own AI to ACE and asks it, in her words: *"תזמין לי פיצה משפחתית עם זיתים"*. Her AI does
the task on a real site. It never holds her details. The chain:

```
Dana's AI (Claude / Gemini, MCP: ace-agent-mcp)          Dana's gateway (port 8001)                 Dana (#tasks)
  start_task("order a family pizza…", site)   ──signed──▶  Guard: what such a task normally needs
  read_site(page)                              ──signed──▶  reads the HTML itself, every field (hidden too),
                                                            4 verifiers compare with the Guard's guess  ──▶  decides per field,
                                                                                                             or stops everything
                                                            her yes = Biscuit mandate: these items,     ◀──  signs
                                                            this site only, 15 min, 3 reads
  get_approved_data(site)                      ──signed──▶  agent signature → Biscuit (signature, blocks,
                                               ◀─signed───  expiry, revocation, recipient) → OPA per item
                                                            → values from her profile by code → leak scan
  fills only these fields; never pays
```

Code: `backend/src/spotreality/tasks.py` (flow), `agent_mcp.py` (MCP server for Dana's AI), `tasks_api.py` (HTTP),
`mandate.py` (`mint_task`, `granted_items`), `policy/tasks.rego` (+ tests). Screen: `frontend/src/pages/Tasks.tsx`.
Tests: `backend/tests/test_tasks.py`. Builds on the `meir/real-ai-insurer` prototype, wired into Raphael's engine.

## Connect your AI

**Claude Code (tested with a real AI, Windows and Linux).** Start ACE, then run Claude Code in `demo-agent/`:

```
cd demo-agent
claude --strict-mcp-config --mcp-config .mcp.json --allowedTools mcp__ace --disallowedTools Bash WebFetch WebSearch Read Edit Write Glob Grep
```

On Windows: `windows\LANCER-ACE.bat`, then `windows\DEMO-IA.bat`. Only ACE is loaded (none of your own connectors),
only its tools are allowed, and the AI cannot read pages or files by itself: Dana's data reaches it through ACE
only. The first time, Claude Code asks whether you trust `demo-agent`: answer yes. Then say:

> תזמין לי פיצה משפחתית עם זיתים מהאתר http://localhost:5173/pizza-shop.html

(a fictional demo shop that asks too much on purpose) and decide on `http://localhost:5173/dana/#tasks`.
`ace_get_approved_data` waits up to 50 s for your decision; if you take longer, the AI says so, and you tell it
when you are done. Non-interactive check: `windows\IA-PIZZA.bat` (trace in `windows\ia-pizza.jsonl`).

**Claude Desktop or Gemini CLI** (`claude_desktop_config.json`, `~/.gemini/settings.json`), absolute path to `backend`
(not tested with these two clients yet; the MCP server is the same one, tested over real stdio):

```json
{"mcpServers": {"ace": {"command": "uv", "args": ["run", "--directory", "<repo>/backend", "ace-agent-mcp"],
                        "env": {"DANA_URL": "http://127.0.0.1:8001", "PYTHONUTF8": "1"}}}}
```

No AI at hand: `cd backend && uv run python -m spotreality.agent_mcp demo "order me a family pizza with olives" http://localhost:5173/pizza-shop.html`.
The agent's part is scripted; everything else is the real chain.

**Tested with a real AI** (Claude Code 2.1, on Windows 11, through `demo-agent`): Dana approves (she receives
the first name, phone, street, city; card, ID, salary, passport stay out; the answer is in Hebrew), Dana stops
(nothing released, nothing filled), Dana does not answer in time (the AI waits, invents nothing, asks her).
Protocol tests: `backend/tests/test_agent_mcp_stdio.py` drives the real MCP server over stdio.

## The team's list of problems, checked one by one

| Problem raised | Status | Where |
|---|---|---|
| No personal agent: the outside party starts, nobody acts for Dana | **Fixed.** Dana's AI starts the task through MCP (`ace-agent-mcp`), the opposite direction of `ace-mcp` | `agent_mcp.py`, `tasks.py` |
| The Guard is one fixed list, car claims only | **Fixed.** A guess for any request: 8 reviewed templates matched on Dana's words (EN/FR/HE); otherwise an AI proposal constrained to the catalogue and checked by code (no secrets, no payment, special categories always ask); otherwise every question asks Dana. Cached per request and site | `tasks.guard` |
| The Inspector is two fixed rules | **Wider:** 8 "send less" alternatives (over 18, birth year, city, first name, salary range, "can pay: yes", "has children", "fit to train"), computed by code. They stay rules on purpose: no LLM writes a value | `forms.ALTERNATIVES` |
| The outside party is only a simulated insurer | **Fixed.** Any web page (the gateway reads its HTML), a field list, or a PDF form | `forms.parse_*`, `tasks.report` |
| An unexpected item is refused without asking Dana | **Fixed in both flows.** Tasks and forms: flagged, Dana decides. Insurer gateway: OPA now answers `ask` with an alert, Dana gets a proposal and can sign an extended mandate. Never-items (bank balance, location history, payment, secrets) stay refused without asking | `policy/gateway.rego`, `gateway.py` |
| Extended catalogue: name, phone, email, ID, payment always blocked | **Done.** 46 kinds; card number, expiry and CVV are never released to an agent and can't go in a mandate | `forms.KINDS`, `tasks.NEVER` |
| Keep Biscuit, OPA, mutual auth, sandbox | **Kept and reused.** The task mandate is a Biscuit from the same root key; OPA decides each release; the agent signs every request (pinned key, fresh nonce, replay refused) and only accepts answers signed by Dana's gateway for that request. The Wasm sandbox is unchanged | `mandate.py`, `policy/tasks.rego`, `identity.py` |

## How the 5 challenge requirements map

| Requirement | Here |
|---|---|
| Mutual authentication | Dana's AI ↔ gateway: Ed25519 signed requests and responses, pinned keys, nonce. Gateway ↔ an organisation's agent: the existing Agent Cards |
| Scoped permissions | A Biscuit mandate per task: items one by one, recipient = the site, expiry, 3 reads, revocable from the screen |
| Filter irrelevant requests live | The Guard's guess + 4 verifiers on every field; Dana decides; code enforces |
| Prompt injection | The AI that reads the site never holds the profile; the gateway reads the page as data (injected instructions lock the field); values leave only through the gateway, where there is no LLM |
| Sandbox | The insurer's Wasm pricing module, unchanged |

## Attacks covered by tests

Another site asking for the released data · a revoked, expired or widened mandate · a mandate signed by another key ·
OPA down (everything refused) · read budget used up · an unsigned, replayed or foreign-key request · an answer not
signed by Dana's gateway (the agent drops it) · Dana's ID typed into a free-text answer · payment or secrets in a
mandate · an AI Guard proposing card numbers or health data · hidden fields and injected instructions on the page.

## Limits

- On a real site the AI still types the values itself (with a browser tool): ACE decides **what** it gets, not where it types. The per-site mandate and the "fill only these" rules limit the damage, not a malicious agent's behaviour once it holds the approved values.
- Pages behind a login or built by JavaScript: the AI reports the field labels instead of the HTML (less reliable than the gateway reading the page).
- The agent's key and the gateway's key sit in the same local folder in the demo; in real life the agent's key lives with the agent.
- In the demo the AI has no browser: it gives Dana the approved values to type. With a browser tool it would type them itself, under the same rules.
- Task events are not on the stage's SSE stream yet (schema change first, in its own pull request).
