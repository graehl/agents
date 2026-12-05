**Source:** *Search-Aware Tuning for Machine Translation* — [PDF](https://aclanthology.org/D14-1209.pdf)

## 2026-12-05 — 4-neon

**Purpose:** Ground search-aware tuning over intermediate beam bins (non-forced partial-fitness survival) and test whether partial vs. potential fitness avoids forced-gold brittleness.
**Read:** Full text (`extract/liu2014-search-aware/liu2014-search-aware.md:1-426`).

### Claims and evidence
- **Forced-gold survival fails (`liu2014-search-aware.md:17-31, 325-339`, Table 6):** Exact forced decoding (`MAXFORCE`, Yu et al. 2013) only reached **12% of sentences / 7% of words** on NIST02 dev (due to OOVs/unreachable references) and lagged search-aware tuning by ~5 BLEU.
- **Partial vs. Potential fitness is load-bearing (§3.1–3.2, Table 2, `liu2014-search-aware.md:68-120, 203-215`):**
  - Naive *partial* BLEU (prorating reference length on incomplete prefixes) **failed or hurt** (`SA-MERT^par` −0.2 to +0.1; `SA-PRO^par` **−1.0 to −2.7 BLEU**) because prefixes covering easy source words scored artificially high.
  - *Potential* BLEU (concatenating the partial hypothesis with a cheap monotonic future completion `future(d, x)`) gained across **every** tuner on 5 NIST Ch→En test sets: `SA-MERT^pot` **+1.2 avg BLEU**, **`SA-MIRA^pot` +1.8 avg BLEU** (+1.3 to +2.6), `SA-PRO^pot` +1.1 avg BLEU; and +0.4 BLEU on En→Ch (Table 7).
- **Search-quality & beam compression (Table 4, Fig. 5, `liu2014-search-aware.md:238-268`):** `SA-MERT^pot` raised test k-best oracle BLEU by **+1.6** (`41.1 → 42.7`) and matched beam-16 standard MERT at **beam 4**.
- **Runtime warning (Table 8, `liu2014-search-aware.md:348-358`):** Adding intermediate bins slowed exact MERT 17× (`3m → 50m`), while margin/gradient tuners (`SA-MIRA`, `SA-PRO`) stayed fast (`2m → 7m`).

### Implications for decode-hyperparam tuning
- Directly validates generalized survival traces (high-fitness partial prefixes, not forced exact gold) AND gives a sharp design rule: for monotonic ASR (CTC/RNN-T), semi-global prefix edit distance or cheap cached-greedy suffix completion gives well-calibrated potential fitness; for non-monotonic MT, naive prefix edit distance is hazardous without a future completion!
- Reinforces using gradient/margin updates (`SA-MIRA` / Boltzmann risk) rather than exact MERT envelopes over multi-step traces.
