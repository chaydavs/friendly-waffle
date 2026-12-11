"""Human labeling: HTML gallery export (label 96, download JSON) + CLI.
Judge audit: confusion + kappa overall and per gate."""
import html, json
from collections import defaultdict
from pathlib import Path
from .metrics import confusion_and_kappa

def export_gallery(scored, briefs_by_id, out_path):
    cards = []
    for i, r in enumerate(scored):
        b = briefs_by_id[r["brief_id"]]
        gates = "".join(
            f'<label><input type="checkbox" data-i="{i}" data-gate="{g["gate_id"]}"> '
            f'{html.escape(g["gate_id"])} ({g["core_or_edge"]})</label><br>' for g in r["gates"])
        cards.append(f"""<div class="card"><h3>{r['brief_id']} seed {r['seed']}</h3>
<p>{html.escape(b['prompt'])}</p><img src="{html.escape(r['image'])}" style="max-width:480px">
<p>Check every gate that PASSES by your eye. All checked = kept.</p>{gates}</div>""")
    page = f"""<!doctype html><meta charset="utf-8"><title>KeptRate labeling</title>
<style>body{{font-family:sans-serif}}.card{{border:1px solid #ccc;padding:16px;margin:16px}}</style>
<h1>KeptRate human labeling ({len(scored)} images)</h1>
<button onclick="dl()">Download labels JSON</button>{''.join(cards)}
<script>
const meta={json.dumps([{'brief_id':r['brief_id'],'seed':r['seed'],'gates':[g['gate_id'] for g in r['gates']]} for r in scored])};
function dl(){{const out=meta.map((m,i)=>{{const gates={{}};document.querySelectorAll(`input[data-i="${{i}}"]`).forEach(c=>gates[c.dataset.gate]=c.checked);
return {{brief_id:m.brief_id,seed:m.seed,gates,kept:Object.values(gates).every(Boolean)}}}});
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,2)],{{type:'application/json'}}));
a.download='labels.json';a.click()}}
</script>"""
    Path(out_path).write_text(page)
    return out_path

def label_cli(scored, input_fn=input):
    labels = []
    for r in scored:
        print(f"\n{r['brief_id']} seed {r['seed']}  image: {r['image']}")
        gates = {}
        for g in r["gates"]:
            gates[g["gate_id"]] = input_fn(f"  gate {g['gate_id']} pass? [y/n] ").strip().lower().startswith("y")
        labels.append({"brief_id": r["brief_id"], "seed": r["seed"], "gates": gates,
                       "kept": all(gates.values())})
    return labels

def judge_audit(scored, labels):
    lab = {(l["brief_id"], l["seed"]): l for l in labels}
    pairs, per_gate = [], defaultdict(list)
    for r in scored:
        l = lab.get((r["brief_id"], r["seed"]))
        if not l: continue
        pairs.append((r["kept"], l["kept"]))
        for g in r["gates"]:
            if g["gate_id"] in l["gates"]:
                per_gate[g["gate_id"]].append((g["passed"], l["gates"][g["gate_id"]]))
    return {"overall": confusion_and_kappa(pairs),
            "per_gate": {g: confusion_and_kappa(p) for g, p in sorted(per_gate.items())}}

def failure_gallery_md(scored, briefs_by_id):
    lines = ["# KeptRate failure gallery", ""]
    fails = [r for r in scored if not r["kept"]]
    lines.append(f"{len(fails)} failures of {len(scored)} images. Judge/OCR verdicts; human-verify before any flaw claim.")
    for r in fails:
        b = briefs_by_id[r["brief_id"]]
        bad = [g for g in r["gates"] if not g["passed"]]
        lines += ["", f"## {r['brief_id']} seed {r['seed']}", f"Prompt: {b['prompt']}",
                  f"Image: `{r['image']}`", "Failed gates:"]
        lines += [f"- {g['gate_id']} ({g['core_or_edge']}): {g['detail']}" for g in bad]
    return "\n".join(lines) + "\n"
