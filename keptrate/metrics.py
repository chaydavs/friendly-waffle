"""Headline metrics. Keep rate, pass@k, attempts-to-first-keep first;
pass^k secondary (users reroll and cherry-pick, per audit). No composite."""
import math
from collections import defaultdict

def wilson(p, n, z=1.96):
    if n == 0: return (0.0, 0.0)
    d = 1 + z*z/n; c = p + z*z/(2*n)
    m = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return (max(0, (c-m)/d), min(1, (c+m)/d))

def brief_metrics(results, gen_seconds=None):
    """results: scored dicts for one brief, seed order preserved."""
    k = len(results); kept = [r["kept"] for r in results]
    p = sum(kept)/k if k else 0
    first = next((i+1 for i, x in enumerate(kept) if x), None)
    secs = gen_seconds or [r.get("gen_seconds", 0) for r in results]
    mean_s = sum(secs)/len(secs) if secs else 0
    lo, hi = wilson(p, k)
    return {"brief_id": results[0]["brief_id"] if results else None, "k": k,
            "keep_rate": round(p, 4), "wilson_95": [round(lo, 4), round(hi, 4)],
            "pass_at_k": any(kept), "pass_pow_k": all(kept) and k > 0,
            "attempts_to_first_keep": first,
            "generations_per_usable": round(1/p, 2) if p else None,
            "seconds_per_usable": round(mean_s/p, 1) if p else None,
            "mean_gen_seconds": round(mean_s, 1),
            "note": None if p else f"no usable image in {k} tries"}

def summarize(scored, gen_seconds_by_key=None):
    by_brief = defaultdict(list)
    for r in scored: by_brief[r["brief_id"]].append(r)
    per_brief = []
    for bid, rs in sorted(by_brief.items()):
        rs.sort(key=lambda r: r["seed"])
        secs = [(gen_seconds_by_key or {}).get((bid, r["seed"]), r.get("gen_seconds", 0)) for r in rs]
        per_brief.append(brief_metrics(rs, secs))
    by_family = defaultdict(list)
    for r in scored: by_family[r["family"]].append(r["kept"])
    gate_fail = defaultdict(lambda: [0, 0])
    for r in scored:
        for g in r["gates"]:
            gate_fail[g["gate_id"]][1] += 1
            if not g["passed"]: gate_fail[g["gate_id"]][0] += 1
    return {"per_brief": per_brief,
            "per_family_keep_rate": {f: round(sum(v)/len(v), 4) for f, v in sorted(by_family.items())},
            "overall_keep_rate": round(sum(r["kept"] for r in scored)/len(scored), 4) if scored else 0,
            "gate_failure_rates": {g: round(f/n, 4) for g, (f, n) in sorted(gate_fail.items())},
            "n_images": len(scored)}

def confusion_and_kappa(pairs):
    """pairs: [(judge_kept, human_kept)]. False-keep = judge pass, human fail."""
    tp = sum(1 for j, h in pairs if j and h); fp = sum(1 for j, h in pairs if j and not h)
    fn = sum(1 for j, h in pairs if not j and h); tn = sum(1 for j, h in pairs if not j and not h)
    n = len(pairs)
    if not n: return {"n": 0}
    po = (tp+tn)/n
    pj, ph = (tp+fp)/n, (tp+fn)/n
    pe = pj*ph + (1-pj)*(1-ph)
    kappa = (po-pe)/(1-pe) if pe < 1 else 1.0
    return {"n": n, "tp": tp, "false_keep": fp, "false_reject": fn, "tn": tn,
            "agreement": round(po, 4), "kappa": round(kappa, 4),
            "false_keep_rate": round(fp/(fp+tn), 4) if fp+tn else 0}
