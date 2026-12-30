**Source:** *When Attention Sink Emerges in Language Models: An Empirical View* — [PDF](https://arxiv.org/pdf/2410.10781) · [arXiv](https://arxiv.org/abs/2410.10781)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground the mechanistic conditions (optimization, data, loss, norm, attention normalization/biases) under which attention sinks and massive activations emerge in LM pretraining (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper + Appendices A–C (`extract/gu2024-attention-sink/gu2024-attention-sink.md:1-570`, Abstract, §§1–8, Tables 1–7, Figs. 1–16).

### Layer 0 — Triage card

- **Provenance:** Gu, Pang, Du, Liu, Zhang, Du, Wang, Lin (Sea AI Lab / NUS), ICLR 2025 Spotlight, arXiv:2410.10781; code: `sail-sg/Attention-Sink`.
- **Delta over baseline:** Systematic controlled pretraining ablations (60M LLaMA2-style models on 5B Pile tokens, plus 1B validation) proving that attention sinks act as **key-only no-op biases** (even with \(\mathbf{v}^* = \mathbf{0}\)), emerge regardless of PE, FFN, or Pre/Post-LN, are *amplified* by weight decay, and vanish when softmax's sum-to-one normalization is removed (unnormalized sigmoid attention).
- **Evidence ceiling & failure boundary:** `single-source` controlled ablations primarily at 60M / 5B tokens (1B scale check for unnormalized sigmoid attention shows val loss `3.10` vs. softmax `3.07`, a slight quality regression). Does not test quantization accuracy directly or measure post-sink persistent channel outliers.
- **Adopt-when trigger:** Use to rule out ineffective fixes (Post-LN, changing PE/FFN, or adding value-only bias do NOT prevent sinks/massive activations) and to justify **key-bias / learned-sink** (`v*=0`, i.e., `softmax1` / learned sink logit) as the minimal architectural sink-escape hatch.

### Claims and verified numbers

- **Geometry of first-token sink in LLaMA3-8B (§3.1, Fig. 2, `extract/gu2024-attention-sink/gu2024-attention-sink.md:57-65`):** Token 1 has huge hidden-state \(\ell_2\)-norm (`h_1^l`), **smaller** key and value \(\ell_2\)-norms than other tokens, and very high **cosine similarity** \(\cos(q_t, k_1)\) across queries (so QK angle, not key norm, creates the sink).
- **Universality & persistence (Table 1, §3.3–3.4, `:75-100`):** Using \(\operatorname{Sink}_1^{0.3}\) (fraction of heads giving `>30%` mean attention to token 1 at \(T=64\)): LLaMA3-8B Base `99.02%` vs. Chat `98.85%`; LLaMA2-7B Base `92.47%` vs. Chat `92.88%` — instruction tuning barely moves pretrained sinks. Present even on random token sequences (`91.23%` LLaMA3-8B) and down to Pythia-14M.
- **Optimization & data triggers (§§4–6, Table 2, Figs. 4–6, `:104-160`):**
  - Emerges after ~1k–2k steps when optimization succeeds on sufficient data (disappears when data is restricted to 50M–200M tokens on fixed compute).
  - **Weight decay amplifies sinks (Table 2, `:116-120`):** \(\gamma=0 \to 15.20\%\) (val loss `3.72`), \(\gamma=0.1 \to 18.18\%\) (`3.73`), \(\gamma=0.5 \to 41.08\%\) (`3.80`), \(\gamma=1.0 \to 37.71\%\) (`3.90`); only breaks at destructive \(\gamma \ge 2.0\).
  - **Sliding window attention (Fig. 6, `:156-160`):** Sink sticks to the *absolute* first token (not the relative window start); small windows suppress sink emergence.
- **Architectural invariants that DO NOT stop sinks (§7.1–7.2, Table 3, Fig. 7, `:164-192`):**
  - All PEs (NoPE `20.35%`, Abs PE `32.73%`, Learnable `33.13%`, Rel PE `35.53%`, ALiBi `20.78%`, RoPE `18.18%`) exhibit attention sinks.
  - **Post-LN does NOT remove massive activations** (`Sink_1 = 13.54%`): massive activations simply appear in the pre-Post-LN residual sum instead of post-LN `h_1^l` (Fig. 7 Left).
- **Key-only bias (`v*=0`) suffices to eliminate first-token sinks and massive activations (§7.3, Tables 4–5, Fig. 7, `:194-224`):**
  - Baseline: `Sink_1 = 18.18%`, val loss `3.73`.
  - Learnable sink token (`x*`): `Sink_* = 74.12%`, `Sink_1 = 0.00%`, val loss `3.72` — **still has massive activations** inside `x*` (Fig. 7 Middle).
  - Learnable KV biases (`k*, v*`): `Sink_* = 72.76%`, `Sink_1 = 0.04%`, val loss `3.72` — **no massive activations**.
  - **Learnable K bias only (`v* = 0`):** `Sink_* = 73.34%`, `Sink_1 = 0.00%`, val loss `3.72` — **no massive activations**.
  - Value bias only (`+ v*` after attention): `Sink_1 = 17.53%`, val loss `3.73` — **fails to remove sinks or massive activations**.
  - Increasing fixed `||v*||` from `0` to `20v'` pushes sinks back onto token 1 (`0.00% → 25.88%`, Table 5) and recreates massive activations (Fig. 7 Right).
- **Softmax normalization removal (§7.4, Table 6, Fig. 8, `:226-260`):**
  - Unnormalized sigmoid attention (`Z_i = 1`): `Sink_1 = 0.44%*`, val loss `3.70` (60M), no massive activations; adding normalization back (`Z_i = sum`) restores sinks (`30.24%`).
  - At **1B scale**, unnormalized sigmoid attention cuts `Sink_1` from `45.11% → 2.46%*` and removes massive activations (Fig. 8 Right), but val loss trails softmax slightly (`3.10` vs. `3.07`).

### What it means for our goals

- **Proves why `v*=0` sink mechanisms (`softmax1` / learned per-head sink logit as in `gpt-oss` / K-only bias) work cleanly:** Attention sinks are fundamentally a **no-op key dump** forced by softmax's sum-to-one normalization, NOT a value-bias need.
- **Rules out false leads:** Switching Pre-LN → Post-LN or changing RoPE/ALiBi/NoPE does not eliminate massive activations; prepending a learnable sink token merely moves the massive activation onto the sink token rather than eliminating it from tensor dynamic range!
- **Caution on unnormalized sigmoid attention:** Even at 1B, it slightly trailed softmax (`3.10` vs. `3.07`), whereas K-only bias (`v*=0`) and `G1` gated attention keep exact standard softmax compatibility (and FlashAttention speed) with equal or better loss.

### What the paper does NOT show

- Most ablations are at 60M / 5B tokens; no quantization metrics (W8A8/W4A4), no encoder-decoder / bidirectional tests, and no comparison with `G1` gated attention or optimizer changes (Muon/SOAP).
