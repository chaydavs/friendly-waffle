# Evidence pack: [one-sentence flaw]

- **Flaw:** [e.g. price text corrupts when headline + date are also present]
- **Model:** [exact model, quantization, steps, resolution, hardware, date]
- **Brief / prompt:** [exact prompt text]
- **Seeds:** [range, N >= 8; 16 for headline]  **Failures:** [x/N]
  **Keep rate:** [p, Wilson 95% CI]
- **Expected:** [exact string / gate]  **Actual:** [observed failures, attach 3 images]
- **Control:** [same brief minus trigger condition: pass rate. Isolates cause.]
- **Human-verified:** [yes/no; N labeled by hand; judge agreement x/N]
- **Business impact:** [generations per usable = 1/p; why failure is unshippable]
- **Repro:** [repo link + exact command]
- **Caveats:** [quantization vs hosted; closed-model proxy; small n]

Rules: reproducible, human-verified, on-promise (breaks a marketed claim),
quantified cost, not already famous. Disclose privately, one flaw free in
outreach, more in conversation. Never public-shame. Nothing company-specific
goes public without the company's knowledge.
