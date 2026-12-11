# KeptRate

*How many generations until one image is actually usable?*

KeptRate measures image models the way product teams buy them: a commercial
brief (poster, menu, product listing, social ad, brand series, icon set) with
atomic all-pass gates. Headline numbers: **keep rate, pass@8,
attempts-to-first-keep, generations and seconds per usable image**. pass^8 is
secondary (users reroll and cherry-pick). No composite score, ever.

Free/local only. No paid APIs. Dollar figures, if any, are labeled
API-equivalent estimates, never money spent. Local results are labeled with
model + quantization; a 4-bit local result is not the hosted model.

## Briefs (12, 61 gates)

`briefs/briefs.jsonl` — poster/menu (3, incl. 5-string edge + phone digits),
product main (2, white bg / no text / ~85% frame) vs product secondary (2,
exact copy required — opposite gates), social 4:5 + 9:16 story safe zones,
brand series 4-panel (palette tolerance, not exact HEX), icon set
(16–24px legibility gate; raster only, vector untested). Every gate carries a
basis tag (paper / product claim / workflow) and core vs edge, per the
test-basis audit. Absence gates (no invented claims/logos/badges) throughout.
Contrast by text role: headline ≥3:1, body/small print ≥4.5:1.

## Run on Mac (M1 Max, 64GB)

```bash
cd ~/keptrate
python3 -m venv .venv && source .venv/bin/activate
pip install mflux pillow
brew install tesseract
ollama pull qwen2.5vl:7b
mflux-generate --help   # verify flags once; mflux CLI evolves

python3 run.py generate --generator mflux --seeds 8     # 12 briefs x 8 = 96 images, cached/resume-safe
python3 run.py score --generator mflux --judge ollama --ocr tesseract
python3 run.py gallery                                  # open results/labeling.html, label all 96, download labels.json
python3 run.py audit --labels ~/Downloads/labels.json   # judge confusion + kappa, overall and per gate
```

Outputs: `results/summary.json` (per brief/family keep rate, Wilson 95% CI,
pass@8, pass^8, attempts-to-first-keep, generations/seconds per usable, gate
failure rates), `results/failure-gallery.md`, `results/scored.json`.
Generation is cached by prompt+seed+model+size; reruns never regenerate.

SDXL fallback: diffusers on MPS works but is slow (~190s/image published);
schnell 4-bit via mflux is primary. Add SDXL only as a second-model comparison
after the schnell baseline exists.

## Test anywhere (mock, no GPU)

```bash
python3 -m unittest discover -s tests
python3 run.py generate --generator mock --seeds 8
python3 run.py score --generator mock --judge mock --ocr stub
```

## Flaw hunting

A flaw counts only if reproducible over ≥8–16 seeds, human-verified (not judge
error), breaks a marketed promise, and costs a user something quantified in
generations-per-usable. Use `templates/evidence-pack.md`. Disclose privately,
one flaw free in outreach, never public-shame. Closed models (Ideogram,
Recraft) run only on free tiers/demos/company access — never spend to
evaluate a company being pitched.

## Honest limits

Small n (96 images) cannot rank close models; report Wilson intervals, hunt
large effects. Quantized ≠ hosted. Judge (Qwen2.5-VL 7B) will false-keep and
false-reject; the human audit is part of every run, per GenEval2 drift.
