**Source:** *Longer is (Not Necessarily) Stronger: Punctuated Long-Sequence Training for Enhanced Speech Recognition and Translation* — [PDF](https://arxiv.org/pdf/2409.05601v1) · [arXiv](https://arxiv.org/abs/2409.05601v1)

# koluguri2024-longer

2026-12-05, 4-neon-high. Purpose: determine whether training FastConformer-TDT / Canary-style models on progressively longer punctuated multi-sentence sequences (0–20 s → 0–40 s → 0–60 s) yields unbounded long-form gains or plateaus. Read: lines 1–260 (method, dataset construction, Tables 4–5).

**Claims.** Concatenates aligned training utterances into punctuated multi-sentence windows of 0–20 s, 0–40 s, and 0–60 s for a 1.1B FastConformer-TDT model. Scaling training windows from 0–20 s to 0–40 s improves long-form and general ASR: Earnings-21 drops from 12.12% to 11.61% (No-PnC) and 19.96% to 18.98% (PnC), and HuggingFace Open ASR average improves from 6.82% to 6.73% ([extract](../extract/koluguri2024-longer/html/2409.05601v1.md):199-200,240-241). Pushing training further to 0–60 s plateaus or slightly regresses: HF average moves back to 6.81%, Earnings-21 No-PnC to 11.63%, and Earnings-22 No-PnC from 14.13% to 14.15% ([extract](../extract/koluguri2024-longer/html/2409.05601v1.md):201,240-248).

**Means for us.** Directly supports our training-regime hypothesis: shifting training duration to match the deployment split/window regime (up to ~30–40 s) yields real gains—especially on punctuation and cross-sentence boundaries—but pushing training sequences past ~40 s gives diminishing or negative returns on Conformer architectures, reinforcing bounded split/window regimes rather than ever-longer single windows.

**Not shown.** AED models (e.g., Canary AED) across the same 20/40/60 s ablation; interaction with silence-aware test-time splitting heuristics.

**Leads worth fetching.** None required; pairs with `flynn2024-context` and `flynn2026-beyond` on encoder context saturation.
