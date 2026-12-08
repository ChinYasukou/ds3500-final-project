"""Attribution shared by the three views of the committed data snapshot."""

import json
from pathlib import Path

MANIFEST = json.loads((Path(__file__).resolve().parents[1] / "data/manifest.json").read_text(encoding="utf-8"))


def source_caption(season: str) -> str:
    return (
        f"{season} completed regular season · Snapshot retrieved {MANIFEST['retrieved_date']} · "
        "Data from [BoxScore Lab](https://boxscorelab.com/downloads/) and NBA Stats."
    )
