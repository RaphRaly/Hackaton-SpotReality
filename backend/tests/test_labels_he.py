"""Every catalogue item has a Hebrew label in the screens (frontend/src/live/labels.ts)."""

import re
from pathlib import Path

from spotreality import catalogue

LABELS = Path(__file__).resolve().parents[2] / "frontend/src/live/labels.ts"


def test_every_catalogue_item_has_a_hebrew_label():
    text = LABELS.read_text(encoding="utf-8")
    block = text.split("ITEM_LABEL_HE", 1)[1].split("};", 1)[0]
    have = set(re.findall(r'"([a-z_]+\.[a-z_0-9]+)":', block))
    assert not set(catalogue.ITEMS) - have
