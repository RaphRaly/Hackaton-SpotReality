# SpotReality: one command per need. Python 3.12 via uv, Node 24, OPA.
.PHONY: mcp install dev stage dana insurer dana-stage insurer-stage screens test test-backend test-policy policy-data build-screens

install:
	cd backend && uv sync
	cd frontend && npm ci

# Both agents + the screens. Phones: http://<laptop-ip>:5173/dana and /insurer
dev:
	$(MAKE) -j3 dana insurer screens

dana:
	cd backend && SPOTREALITY_WARMUP=0 uv run uvicorn spotreality.dana_app:app --host 127.0.0.1 --port 8001 --reload

insurer:
	cd backend && uv run uvicorn spotreality.insurer_app:app --host 127.0.0.1 --port 8002 --reload

# On stage: no auto-reload, Dana warms the LLM up once (a few Gemini calls).
stage:
	$(MAKE) -j3 dana-stage insurer-stage screens

dana-stage:
	cd backend && uv run uvicorn spotreality.dana_app:app --host 127.0.0.1 --port 8001

insurer-stage:
	cd backend && uv run uvicorn spotreality.insurer_app:app --host 127.0.0.1 --port 8002

# ACE as an MCP server on stdio (for Claude Code / Claude Desktop / Cursor). See docs/mcp.md
mcp:
	cd backend && uv run python -m spotreality.mcp_server

screens:
	cd frontend && npm run dev

test: test-backend test-policy build-screens

test-backend:
	cd backend && uv run pytest -q

test-policy:
	opa test policy/ -v

# OPA's copy of the catalogue (policy/catalogue.json), regenerated from catalogue.py. A test catches drift.
policy-data:
	cd backend && uv run python -m spotreality.policy

build-screens:
	cd frontend && npm run build
