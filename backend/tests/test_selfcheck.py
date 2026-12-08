"""windows/LANCER-ACE.bat ends with spotreality.selfcheck: it must say what is wrong, and check OPA for real."""

import shutil

import pytest

from spotreality import selfcheck


@pytest.mark.skipif(shutil.which("opa") is None, reason="needs the opa binary")
def test_selfcheck_reports_a_missing_server_and_checks_opa(monkeypatch, capsys):
    monkeypatch.setenv("DANA_URL", "http://127.0.0.1:9")  # nothing listens there
    results = selfcheck.check(wait_s=0)
    assert any(not ok and text.startswith("Dana's server (8001) does not answer") for ok, text in results)
    assert any(ok and text.startswith("OPA, gateway policy: correct") for ok, text in results)
    assert "!!" in capsys.readouterr().out
