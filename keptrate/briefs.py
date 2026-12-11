import json
from pathlib import Path

def load_briefs(path=None):
    p = Path(path) if path else Path(__file__).resolve().parent.parent / "briefs" / "briefs.jsonl"
    briefs = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    for b in briefs:
        assert b["id"] and b["prompt"] and b["gates"], b
        for g in b["gates"]:
            assert g["basis"] and g["core_or_edge"] in ("core", "edge"), (b["id"], g)
    return briefs
