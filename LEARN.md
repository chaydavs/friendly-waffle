# LEARN — Lesson 1: keep rate, not average score

## The idea
A benchmark average (0.83) hides the product question: *how many generations
until one image passes every check?* If keep rate p = 0.25, a user needs
1/p = 4 generations per usable image. A model with a lower average but
p = 0.75 needs 1.33. The second model is 3x cheaper to ship with, and no
average-score leaderboard shows it. That is the whole project in one formula.

## Why all-pass gates
A poster with the right headline and a corrupted price is not 80% usable.
It is unshippable. So each brief is a checklist and usable = every gate
passes. Per-gate failure rates stay visible for diagnosis; there is no
composite score to game.

## pass@8 vs pass^8
- pass@8: at least one of 8 seeds passes. "Can it ever do this?" Users who
  reroll and cherry-pick live here. Headline.
- pass^8: all 8 pass. "Can I trust it blind?" Brand/series/automated use.
  Secondary in KeptRate, per the audit.
- Attempts-to-first-keep is the lived version: seed order, how many tries
  until the first usable image.

## Why audit your own judge
GenEval2 showed an old judge drifted up to 17.7 points from human judgment on
newer models. A VLM judge false-keep (judge says pass, human says fail) is
the dangerous direction: it inflates keep rate. So Sai labels all 96 MVP
images by hand and we report confusion matrix + Cohen's kappa, per gate.
A gate with poor kappa goes deterministic/human-only.

## Why text and counting are hard for diffusion
The model denoises in a compressed latent space guided by text embeddings;
it has no character-level spelling mechanism and no explicit counter.
Exact strings, digit strings ($12.99, phone numbers), and counts fail first,
especially when several exact strings compete in one brief. That conjunction
failure is a flaw-hunting probe, not a generic suite.

## Quantization honesty
FLUX.1 schnell 4-bit local is not hosted FLUX. Label every result with model,
quantization, steps, resolution, seeds. If a flaw might be a quantization
artifact, say so in the evidence pack and offer to rerun on their endpoint.

## Check questions (answer out loud, no notes)
1. Model A average 0.85, keep rate 0.25. Model B average 0.78, keep rate
   0.75. Which is cheaper per usable image, and by how much?
2. A brief passes 1 of 8 seeds. pass@8? pass^8? Generations per usable?
3. Why is judge false-keep worse than false-reject for this project?
4. Why do product main and secondary listings need opposite text gates?
5. Your poster flaw reproduces 11/16 seeds locally at 4-bit. What caveat
   goes in the evidence pack, and what control isolates the trigger?
