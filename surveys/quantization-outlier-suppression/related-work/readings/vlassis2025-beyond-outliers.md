**Source:** *Beyond Outliers: A Study of Optimizers Under Quantization* — [PDF](https://arxiv.org/pdf/2509.23500) · [arXiv](https://arxiv.org/abs/2509.23500)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Disconfirming check on whether low activation kurtosis / MMR from Muon/SOAP actually guarantees superior PTQ/QAT accuracy across 6 optimizers (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full main paper (`extract/vlassis2025-beyond-outliers/vlassis2025-beyond-outliers.md:1-320`, Abstract, §§1–4, Tables 1–4, Figs. 1–5).

### Layer 0 — Triage card

- **Provenance:** Vlassis, Ashkboos, Volkova, Hoefler, Alistarh (ETH Zürich / ISTA / Red Hat AI), ICLR 2026, arXiv:2509.23500.
- **Delta over baseline:** Benchmarks six tuned optimizers (**AdamW, Muon, PSGD, Scion, Shampoo, SOAP**) across 50M–1.5B OLMo2-style models (`ReLU²`, QK-Norm, reordered/Peri-LN, tied embeddings, 20× Chinchilla tokens) under BF16, matched-loss **row-wise W4A4 RTN PTQ**, and **4-bit QuEST QAT**. Derives an exact layerwise error-propagation decomposition \(R_\ell = A_\ell + B_\ell + C_\ell\) with linear-layer gain \(G_\ell = G_{1,\ell} G_{2,\ell}\) (spectral ratio × weight-perturbation alignment ratio).
- **Evidence ceiling & failure boundary:** `single-source`, Chinchilla 20× token regime (`≤30B` tokens at 1.5B), tested on **W4A4 dynamic row-wise RTN** (not W8A8 static per-tensor, and without `SSNorm`/`HadaSmooth` or PTQ rotations). **Crucial disconfirming finding:** MMR and kurtosis do **not** predict W4A4 PTQ accuracy across optimizers — at matched common loss (1.5B), **Muon** wins BF16 (`69.19%`) and has the **lowest MMR**, yet suffers the **worst W4A4 RTN PTQ drop (`47.75%`)** vs. **Shampoo (`63.88%`)** and **AdamW (`62.51%`)**, because Muon's linear layers have the highest error-amplification gain \(G_\ell\) (`cos φ_ℓ / cos ψ_ℓ`). Under 4-bit QAT (QuEST), **Shampoo** has the smallest drop (`-1.20` at 1.5B, highest \(\rho_{4\text{bit}}\)), while **Muon** still slightly edges out AdamW in absolute QAT accuracy (`67.08%` vs `66.82%`).
- **Adopt-when trigger:** **Never select an optimizer for quantization solely on activation kurtosis or MMR** — measure actual target-precision PTQ/QAT degradation (or end-to-end error propagation \(R_L\)), and verify whether Muon's high W4A4 PTQ gain \(G_\ell\) persists under W8A8 static quantization or after adding `HadaSmooth`/`SSNorm`.

### Claims and verified numbers

- **Architecture & setup (§2, Table 1, `extract/vlassis2025-beyond-outliers/vlassis2025-beyond-outliers.md:45-70`):** OLMo2 backbone (RMSNorm, reordered/output norm, QK-Norm, RoPE, no biases) + tied embeddings + `ReLU²` FFN; 50M–1.5B (1B–30B ClimbMix tokens, 20× Chinchilla), 8-LR sweep per optimizer-size pair.
- **Full-precision BF16 zero-shot avg (PIQA, HellaSwag, ARC-E; Table 2, `:78-91`):**
  - 760M: **Muon `64.63`**, AdamW `63.90`, Scion `63.82`, Shampoo `63.05`, SOAP `62.27`, PSGD `61.47`.
  - 1.5B: **Muon `69.19`**, Shampoo `68.16`, AdamW `67.93`.
  - Higher LR consistently raises MMR across all optimizers; Muon achieves the lowest MMR (Fig. 2, `:92-95`).
- **Matched Common-Loss (CL) row-wise W4A4 RTN PTQ (Table 3, `:106-119`):**
  - 760M (CL `2.75`): **Shampoo `59.26`**, AdamW `59.22`, Scion `53.74`, PSGD `52.11`, **Muon `50.00`**, **SOAP `46.22`**.
  - 1.5B (CL `2.57`): **Shampoo `63.88`**, AdamW `62.51`, **Muon `47.75`** (`-16.1` pts below Shampoo despite having lower MMR!).
- **Why MMR & kurtosis fail across optimizers (§3.2, Figs. 1, 3, 4, `:15-21, 100-175`):**
  - On 760M, last-block row-wise MMR and kurtosis have near-zero rank correlation with W4A4 PTQ accuracy, whereas final-layer relative activation deviation \(R_L = \|\Delta h_L\|^2 / \|h_L\|^2\) correlates strongly (Fig. 1).
  - Exact ABC decomposition \(R_\ell = A_\ell + B_\ell + C_\ell\) shows total error \(R_\ell\) is dominated by **propagated error \(A_\ell\)**, not single-layer quantization error \(B_\ell\).
  - Linear-layer gain \(G_\ell = G_{1,\ell} G_{2,\ell}\) has \(G_{1,\ell} \approx 1\) across optimizers, so amplification is controlled by the **alignment ratio** \(G_{2,\ell} = (\cos\phi_\ell / \cos\psi_\ell)^2\): **Muon** exhibits the highest linear-layer gain \(G_\ell\), while **Shampoo** and **AdamW** have the lowest \(\cos\phi_\ell\) (perturbations less aligned with quantized weights).
- **4-bit QuEST QAT & scaling laws (§3.3, Table 4, Fig. 5, `:178-218`):**
  - 760M: **Shampoo `62.76` (`-0.46`)**, Muon `62.32` (`-3.57`), Scion `62.30` (`-2.38`), AdamW `62.22` (`-2.63`), SOAP `61.79` (`-0.77`), PSGD `60.50` (`-1.58`).
  - 1.5B: **Shampoo `67.34` (`-1.20`)**, Muon `67.08` (`-2.11`), AdamW `66.82` (`-1.63`).
  - Fitted QAT parameter efficiency \(\rho_{4\text{bit}}\) ranks **Shampoo** highest, followed by AdamW and Scion.

### What it means for our goals

- **Major reality check against `park2025-osp` and `he2024-outlier-features`:** Lower MMR/kurtosis under Muon or SOAP does **not** automatically yield better PTQ! Without `SSNorm` + `HadaSmooth` (and on an OLMo2+ReLU²+tied-embedding architecture where AdamW still updates the tied LM head), raw Muon actually lost badly to AdamW and Shampoo under naive W4A4 RTN PTQ due to higher cross-layer error amplification \(G_\ell\) — and notice how `xu2026-incoherent-feedback` independently explains why Muon + tied AdamW embeddings builds a massive late-layer spike unless paired with `Dual-Hadamard`!
- **For QAT from scratch:** Shampoo has the lowest quantization tax \(\rho_{4\text{bit}}\) (though high memory/compute overhead per `park2025-osp` Table 1), while Muon still slightly beats AdamW on absolute 1.5B QAT accuracy because its BF16 baseline starts `+1.26` pts higher.
- **Concrete rule for our trainings:** Always run the **actual target-precision (static INT8) eval** on an A/B check — never declare victory from kurtosis/MMR telemetry alone.

### What the paper does NOT show

- Does **not** evaluate **W8A8** (especially **static per-tensor** INT8, where a single outlier channel destroys scale resolution much more dramatically than in row-wise W4A4!).
- Does **not** test Muon + `SSNorm` / `HadaSmooth` (`park2025-osp`, `xu2026-incoherent-feedback`), nor PTQ with rotations/SmoothQuant, nor over-trained (`>20×` TPR) regimes.
