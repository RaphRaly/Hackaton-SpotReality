# Demo: Dana's own AI, connected to ACE

Claude Code started in this folder is Dana's personal assistant. `.mcp.json` connects it to her ACE gateway
(`ace-agent-mcp`); `.claude/settings.json` pre-approves the `ace` tools and forbids it to read pages or files
on its own, so the only way to Dana's data is through ACE. Its instructions come from the ACE MCP server itself
(`agent_mcp.py`), so they are the same for Claude Code, Claude Desktop or Gemini CLI. There is no CLAUDE.md on
purpose: reading files is denied, so Claude Code could not load it anyway.

1. Start ACE (`windows\LANCER-ACE.bat` on Windows, `make dev` elsewhere) and open http://localhost:5173/dana/#tasks
2. In this folder (Windows: just run `windows\DEMO-IA.bat`):
   `claude --strict-mcp-config --mcp-config .mcp.json --allowedTools mcp__ace --disallowedTools Bash WebFetch WebSearch Read Edit Write Glob Grep`
   Only ACE is loaded (none of your own connectors) and only its tools are allowed, even in a folder
   Claude Code has never trusted.
3. Say: `תזמין לי פיצה משפחתית עם זיתים מהאתר http://localhost:5173/pizza-shop.html`
4. Decide on the Tasks screen. The AI receives only what you signed, for that site only.
