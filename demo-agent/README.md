# Demo: Dana's own AI, connected to ACE

Claude Code started in this folder is Dana's personal assistant. `.mcp.json` connects it to her ACE gateway
(`ace-agent-mcp`); `.claude/settings.json` pre-approves the `ace` tools and forbids it to read pages or files
on its own, so the only way to Dana's data is through ACE.

1. Start ACE (`windows\LANCER-ACE.bat` on Windows, `make dev` elsewhere) and open http://localhost:5173/dana/#tasks
2. In this folder: `claude` (Windows: `windows\DEMO-IA.bat`)
3. Say: `תזמין לי פיצה משפחתית עם זיתים מהאתר http://localhost:5173/pizza-shop.html`
4. Decide on the Tasks screen. The AI receives only what you signed, for that site only.
