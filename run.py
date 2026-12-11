#!/usr/bin/env python3
"""KeptRate CLI.
  python3 run.py generate --generator mock|mflux [--seeds 8]
  python3 run.py score --generator mock|mflux --judge mock|ollama --ocr mock|tesseract|stub
  python3 run.py gallery   (export labeling HTML from results/scored.json)
  python3 run.py audit --labels labels.json
"""
import argparse, json
from pathlib import Path
from keptrate.briefs import load_briefs
from keptrate.generate import GENERATORS, run_generation
from keptrate.scoring import MockJudge, MockOCR, OllamaJudge, StubOCR, TesseractOCR, score_image
from keptrate.metrics import summarize
from keptrate.labeling import export_gallery, failure_gallery_md, judge_audit

ROOT = Path(__file__).resolve().parent

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("generate", "score"):
        p = sub.add_parser(name); p.add_argument("--generator", default="mock")
        p.add_argument("--seeds", type=int, default=8)
        if name == "score":
            p.add_argument("--judge", default="mock"); p.add_argument("--ocr", default="stub")
    sub.add_parser("gallery")
    p = sub.add_parser("audit"); p.add_argument("--labels", required=True)
    a = ap.parse_args()
    briefs = load_briefs(); by_id = {b["id"]: b for b in briefs}
    if a.cmd == "generate":
        gen = GENERATORS[a.generator]()
        recs = run_generation(briefs, gen, ROOT / "runs", seeds=range(1001, 1001 + a.seeds))
        print(f"{len(recs)} images ({sum(r['cached'] for r in recs)} cached) model={gen.name}")
    elif a.cmd == "score":
        gen = GENERATORS[a.generator]()
        judge = OllamaJudge() if a.judge == "ollama" else MockJudge()
        ocr = {"tesseract": TesseractOCR, "mock": MockOCR, "stub": StubOCR}[a.ocr]()
        scored, secs = [], {}
        for b in briefs:
            for seed in range(1001, 1001 + a.seeds):
                img = ROOT / "runs" / gen.name / b["id"] / f"seed-{seed}.png"
                meta_p = img.with_suffix(".json")
                if not img.exists(): print("missing", img); continue
                if meta_p.exists(): secs[(b["id"], seed)] = json.loads(meta_p.read_text()).get("seconds", 0)
                r = score_image(b, img, seed, ocr, judge); r["gen_seconds"] = secs.get((b["id"], seed), 0)
                scored.append(r)
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results/scored.json").write_text(json.dumps(scored, indent=2))
        summary = summarize(scored, secs)
        (ROOT / "results/summary.json").write_text(json.dumps(summary, indent=2))
        (ROOT / "results/failure-gallery.md").write_text(failure_gallery_md(scored, by_id))
        print(json.dumps(summary, indent=2))
    elif a.cmd == "gallery":
        scored = json.loads((ROOT / "results/scored.json").read_text())
        print(export_gallery(scored, by_id, ROOT / "results/labeling.html"))
    elif a.cmd == "audit":
        scored = json.loads((ROOT / "results/scored.json").read_text())
        labels = json.loads(Path(a.labels).read_text())
        print(json.dumps(judge_audit(scored, labels), indent=2))

if __name__ == "__main__":
    main()
