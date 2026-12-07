"""Shared test setup: no test ever reaches the real Gemini API.

Every test starts with no key, no backend/.env, a clean LLM state, and an HTTP transport that
records any call instead of sending it. A test that wants the LLM path installs its own mock.
"""

import httpx
import pytest

from spotreality import llm


@pytest.fixture(autouse=True)
def offline_llm(monkeypatch, tmp_path):
    for var in ("GEMINI_API_KEY", "GEMINI_MODEL", "GEMINI_BASE_URL", "SPOTREALITY_LLM", "LLM_TIMEOUT_S"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(llm, "ENV_FILE", tmp_path / "no.env")
    unexpected: list[httpx.Request] = []

    def refuse(request: httpx.Request) -> httpx.Response:
        unexpected.append(request)
        return httpx.Response(599)

    monkeypatch.setattr(llm, "TRANSPORT", httpx.MockTransport(refuse))
    llm.reset()
    yield
    llm.reset()
    assert not unexpected, "a test reached the LLM transport without installing a mock"
