"""SPOTREALITY_LLM=local: the demo's AIs run on a local OpenAI-compatible server (no key, no quota, no network)."""
import json

import httpx
import pytest

from spotreality import llm

SCHEMA = {"type": "object", "properties": {"items": {"type": "array"}, "note": {"type": "string"}}, "required": ["items", "note"]}


@pytest.fixture
def local(monkeypatch):
    seen: list[dict] = []

    def serve(content: str):
        def fake(request: httpx.Request) -> httpx.Response:
            seen.append({"url": str(request.url), "auth": request.headers.get("authorization"), "body": json.loads(request.content)})
            return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})
        monkeypatch.setattr(llm, "TRANSPORT", httpx.MockTransport(fake))

    monkeypatch.setenv("SPOTREALITY_LLM", "local")
    monkeypatch.setenv("GEMINI_API_KEY", "real-key-must-not-leave")
    monkeypatch.delenv("LOCAL_LLM_URL", raising=False)
    llm._state["cooldown_until"] = 0.0
    llm._state["role_cooldown"].clear()
    return serve, seen


def test_local_json_call_goes_to_the_local_server_without_response_format(local):
    serve, seen = local
    serve('{"items": ["bank.balance"], "note": "For the deductible."}')
    answer = llm.complete_json("insurer", "You are an insurer.", "go", SCHEMA)
    assert answer.source == "llm" and answer.data == {"items": ["bank.balance"], "note": "For the deductible."}
    call = seen[0]
    assert call["url"] == "http://127.0.0.1:8080/v1/chat/completions"
    assert call["body"]["model"] == llm.LOCAL_DEFAULT_MODEL
    assert "response_format" not in call["body"]  # speculative decoding refuses it
    assert call["body"]["reasoning_effort"] == "none"  # thinking off: ~1 s instead of ~4
    assert json.dumps(SCHEMA) in call["body"]["messages"][0]["content"]  # the schema is asked in the prompt


def test_the_gemini_key_never_goes_to_the_local_server(local):
    serve, seen = local
    serve('{"items": [], "note": "ok"}')
    llm.complete_json("insurer", "s", "u", SCHEMA)
    assert "real-key-must-not-leave" not in (seen[0]["auth"] or "")


@pytest.mark.parametrize("content", [
    '```json\n{"items": [], "note": "fenced"}\n```',
    'Here is my plan: {"items": [], "note": "with a sentence around"} Hope it helps.',
])
def test_a_json_object_is_found_inside_fences_or_text(local, content):
    serve, _ = local
    serve(content)
    assert llm.complete_json("insurer", "s", "u", SCHEMA).source == "llm"


@pytest.mark.parametrize("content", ["no json here", "[1, 2, 3]", '{"items": [}'])
def test_no_usable_json_means_fallback(local, content):
    serve, _ = local
    serve(content)
    assert llm.complete_json("insurer", "s", "u", SCHEMA).source == "fallback"


def test_the_note_writer_also_uses_the_local_server(local):
    serve, seen = local
    serve("The driver had a mild injury.")
    llm._complete("system", "user")
    assert seen[0]["url"].startswith("http://127.0.0.1:8080/v1") and seen[0]["body"]["reasoning_effort"] == "none"


def test_one_bad_reply_gets_one_more_try(local, monkeypatch):
    replies = iter(["Sure! Here is the plan.", '{"items": [], "note": "second try"}'])
    seen = []

    def fake(request: httpx.Request) -> httpx.Response:
        seen.append(1)
        return httpx.Response(200, json={"choices": [{"message": {"content": next(replies)}}]})
    monkeypatch.setattr(llm, "TRANSPORT", httpx.MockTransport(fake))
    answer = llm.complete_json("insurer", "s", "u", SCHEMA)
    assert answer.source == "llm" and answer.data["note"] == "second try" and len(seen) == 2


def test_a_bad_reply_does_not_put_the_ai_to_rest(local):
    serve, _ = local
    serve("no json here")
    assert llm.complete_json("insurer", "s", "u", SCHEMA).source == "fallback"
    serve('{"items": [], "note": "back"}')
    assert llm.complete_json("insurer", "s", "u", SCHEMA).source == "llm"  # no 30 s cooldown after a parse error
