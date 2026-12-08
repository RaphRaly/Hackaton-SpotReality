"""The demo script and the README point to tests and files as proof. Every pointer must exist."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "backend" / "tests"


def _all_test_names() -> set[str]:
    return {m for p in TESTS.glob("test_*.py") for m in re.findall(r"^def (test_\w+)", p.read_text(encoding="utf-8"), re.M)}


def test_every_test_named_in_the_demo_script_exists():
    text = (ROOT / "docs" / "demo-script.md").read_text(encoding="utf-8")
    named = set(re.findall(r"\b(test_\w+)", text)) - {p.stem for p in TESTS.glob("test_*.py")}
    names = _all_test_names()
    missing = sorted(n for n in named if not any(t == n or t.startswith(n + "_") for t in names))
    assert not missing, f"named in docs/demo-script.md but no such test: {missing}"


def test_every_file_the_demo_script_points_to_exists():
    text = (ROOT / "docs" / "demo-script.md").read_text(encoding="utf-8")
    paths = set(re.findall(r"`((?:windows|docs|backend|frontend|demo-agent)[\\/][^`\s]+)`", text))
    missing = sorted(p for p in paths if not (ROOT / p.replace("\\", "/")).exists())
    assert not missing, f"docs/demo-script.md points to missing files: {missing}"


def test_every_relative_link_in_the_readme_resolves():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    links = {m.split("#")[0] for m in re.findall(r"\]\(((?!https?:|mailto:|#)[^)\s]+)\)", text)} - {""}
    missing = sorted(link for link in links if not (ROOT / link).exists())
    assert not missing, f"README links to missing files: {missing}"
