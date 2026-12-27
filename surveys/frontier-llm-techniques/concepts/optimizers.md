# Frontier LLM Optimizers: Muon & MuonClip

> **Grounding:** Grounded (fetch + full-text read of primary extracts). Covers `liu2025-moonlight-muon`, `kimi2025-k2`, and `li2026-muon-adamw-reversal`.

## Overview & Mechanism

For a decade, **AdamW** (element-wise adaptive first/second moments with decoupled weight decay) has been the default frontier LLM optimizer. **Muon** (MomentUm Orthogonalized by Newton-Schulz; Jordan et al., 2024) replaces element-wise preconditioning on 2D weight matrices with **matrix orthogonalization** of the momentum buffer \(\mathbf{M}_t = \mu \mathbf{M}_{t-1} + \mathbf{G}_t\):

\[\mathbf{O}_t = \mathrm{Newton\text{-}Schulz}_N(\mathbf{M}_t) \approx (\mathbf{M}_t \mathbf{M}_t^\top)^{-1/2} \mathbf{M}_t = \mathbf{U}\mathbf{V}^\top,\]

where \(N=5\) quintic polynomial iterations \(\mathbf{X}_k = a\mathbf{X}_{k-1} + b(\mathbf{X}_{k-1}\mathbf{X}_{k-1}^\top)\mathbf{X}_{k-1} + c(\mathbf{X}_{k-1}\mathbf{X}_{k-1}^\top)^2\mathbf{X}_{k-1}\) (\(a=3.4445, b=-4.7750, c=2.0315\)) run in bf16 from \(\mathbf{X}_0 = \mathbf{M}_t / \|\mathbf{M}_t\|_F\). Theoretically, Muon approximates steepest descent under the **spectral norm** (an induced operator norm on hidden-space linear maps), whereas Adam approximates steepest descent under a dynamically scaled \(\ell_\infty\)/max norm. Non-matrix parameters (embeddings, LM head, RMSNorm) remain on AdamW.

Scaling Muon from small benchmarks to multi-trillion-token frontier MoEs required **three concrete stabilizers** discovered sequentially across `liu2025-moonlight-muon` and `kimi2025-k2`:

1. **Decoupled weight decay (\(\lambda = 0.1\)):** Prevents unbounded weight and layer-output RMS growth past bf16 precision range in over-trained regimes (`liu2025-moonlight-muon`).
2. **Shape-aware RMS update matching (\(0.2 \cdot \sqrt{\max(A,B)}\)):** Because an orthogonalized full-rank \([A,B]\) matrix has theoretical \(\mathrm{RMS}(\mathbf{O}_t) = \sqrt{1/\max(A,B)}\), scaling by \(0.2 \cdot \sqrt{\max(A,B)}\) equalizes update RMS across matrix shapes and matches AdamW's empirical 0.2–0.4 update RMS, enabling direct reuse of AdamW's LR and weight decay (`liu2025-moonlight-muon`):
   \[\mathbf{W}_t = \mathbf{W}_{t-1} - \eta_t \left(0.2 \cdot \mathbf{O}_t \cdot \sqrt{\max(A,B)} + \lambda \mathbf{W}_{t-1}\right).\]
3. **QK-Clip (`MuonClip`):** At \(\ge\) 50B MoE scale, Muon's full-rank updates increase singular-vector alignment with existing weights, growing \(\|\mathbf{W}_q\|, \|\mathbf{W}_k\|\) and compounding through the bilinear product \(\mathbf{W}_q \mathbf{W}_k^\top\) into **attention-logit explosion** (\(S_{\max} > 1000\)). Because QK-Norm is incompatible with MLA (unmaterialized inference keys) and logit soft-capping does not arrest underlying weight growth, `kimi2025-k2` rescales only unshared MLA head weights post-update whenever per-head batch max logit \(S_{\max}^h > \tau\) (\(\gamma_h = \tau / S_{\max}^h\)): \(\mathbf{W}_{qc}^h, \mathbf{W}_{kc}^h \leftarrow \sqrt{\gamma_h}\,\mathbf{W}_{qc}^h, \sqrt{\gamma_h}\,\mathbf{W}_{kc}^h\) and \(\mathbf{W}_{qr}^h \leftarrow \gamma_h\,\mathbf{W}_{qr}^h\), leaving shared \(\mathbf{k}^R\) untouched.

Nearest alternatives: **AdamW** (element-wise diagonal preconditioning; \(2\times\) optimizer state memory), **SOAP / Shampoo** (Kronecker-factored second-order preconditioning with higher compute/state overhead), and **QK-Norm** (attention-logit stabilizer for standard MHA/GQA where K is materialized).

---

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime | Sources |
| :--- | :--- | :--- | :--- |
| **Muon achieves ~2\(\times\) compute-optimal FLOP efficiency vs AdamW** | `contested` (pretraining loss `reproduced` at small scale; downstream fine-tuning reverses at high TPR) | vs grid-searched AdamW on dense Llama (399M–1.5B non-emb, 8.9B–38.9B tokens, 8K seqlen): Muon fits \(2.506\,C^{-0.052}\) vs AdamW \(2.608\,C^{-0.054}\), matching validation loss at **~52% FLOPs** (`liu2025-moonlight-muon`). However, `li2026-muon-adamw-reversal` finds that Muon's pretraining-loss advantage narrows with scale and **reverses on the downstream learning–forgetting Pareto frontier** past a crossover TPR that shrinks from **320 TPR (30M)** to **10 TPR (600M)** on StackMathQA. | `liu2025-moonlight-muon`, `li2026-muon-adamw-reversal` |
| **AdamW outperforms Muon on the fine-tuning learning–forgetting frontier at high pretraining TPR** | `single-source` | Across ~600 pretraining runs and 29,000 fine-tuning runs on 30M–600M OLMo models (150M–154B DCLM tokens, WSD) fine-tuned on GSM8K, StackMathQA, Alpaca, and MusicPile: AdamW overtakes Muon in both lowest-pretraining-loss and best-frontier settings, mirrored by AdamW's higher logit Margin-to-Spread Ratio (MSR, \(\rho^{\mathrm{GD}}/\rho^{\mathrm{Muon}} \to 3\pi/8 \approx 1.18\)). *Dense \(\le\)600M only; MoE/MuonClip/RL untested.* | `li2026-muon-adamw-reversal` |
| **Muon outperforms AdamW on 3B/16B MoE pretraining at 1.2T tokens** | `single-source` | Controlled `Moonlight@1.2T` vs `Moonlight-A@1.2T` (2.24B/15.29B non-emb DeepSeek-V3-Small arch, identical data/schedule): Muon wins 10/11 benchmarks — HumanEval **37.2 vs 29.3** (+7.9 pp), MBPP **52.9 vs 49.2**, MATH **19.8 vs 16.1**, C-Eval **59.9 vs 57.2** — while **trailing on BBH (43.2 vs 45.3, -2.1 pp)**. | `liu2025-moonlight-muon` |
| **Distributed Muon (ZeRO-1) halves optimizer-state memory with minimal overhead** | `single-source` | vs ZeRO-1 AdamW: 1 momentum buffer vs 2 (**50% state memory**); \((1, 1.25]\times\) DP communication (extra bf16 gather, plus bf16 TP gather if TP enabled); negligible end-to-end step latency at \(N=5\) NS steps. | `liu2025-moonlight-muon` |
| **MuonClip (Muon + QK-Clip) stabilizes 1T MoE / 15.5T-token training with zero loss spikes** | `single-source` | On 1.04T/32.6B Kimi K2 (MLA + 384-expert MoE, \(\tau=100\)), QK-Clip activates on 12.7% of heads during the first 70k steps (~30% of training) then self-deactivates completely, eliminating the \(S_{\max} > 1000\) explosion seen on 9B/53B vanilla Muon; 0.5B/3B ablation at \(\tau=30\) shows negligible loss/downstream impact. *No matched AdamW control at 53B or 1T.* | `kimi2025-k2` |
| **Muon-SFT improves over AdamW-SFT on AdamW-pretrained checkpoints** | `failed-replication` / negative | On AdamW-pretrained Qwen2.5-7B (`tulu-3-sft-mixture`), Muon-SFT **loses to Adam-SFT on all 4 benchmarks** (MMLU 70.8 vs 71.4, HE 77.4 vs 79.3, MBPP 71.6 vs 71.9, GSM8K 85.8 vs 89.8). Similarly, Muon-pretrain + AdamW-SFT degrades MMLU (50.2 vs 55.7 Muon+Muon and 52.0 AdamW+AdamW). | `liu2025-moonlight-muon` |

---

## Contested, Negative, and Baseline-Sensitivity Findings

- **Pretrain–SFT optimizer lock-in:** `liu2025-moonlight-muon` Tables 6–7 establish a clear negative result: mixing Muon and AdamW across pretraining and SFT degrades downstream accuracy in *both* directions. Muon cannot simply be dropped into post-training of existing AdamW base models.
- **Uncontrolled attention-logit explosion at scale:** Even with weight decay and RMS matching, vanilla Muon exhibited max attention logits >100 at 3B/16B (`liu2025-moonlight-muon` App. D) and >1000 with spikes/divergence at 9B/53B (`kimi2025-k2` Sec. 2.1), requiring QK-Clip (or QK-Norm on non-MLA models) to scale safely.
- **Scaling-law extrapolation & baseline caveats:** In `liu2025-moonlight-muon`, the ~2\(\times\) FLOP advantage is fitted on dense models \(\le\) 1.5B / 38.9B tokens, and Muon's fitted exponent (\(-0.052\)) is slightly flatter than AdamW's (\(-0.054\)); at 1T scale (`kimi2025-k2`), no AdamW baseline was run. Whether Muon's advantage persists, narrows, or reverses under stronger AdamW tuning or heavier over-training is a key open axis (see placeholder below).

---

## Per-Paper Summaries

### liu2025-moonlight-muon

- **Primary links:** [arXiv HTML](https://arxiv.org/html/2502.16982) · [PDF](https://arxiv.org/pdf/2502.16982) · [Reading note](../related-work/readings/liu2025-moonlight-muon.md)
- **Contribution:** Identifies the two fixes needed to scale Muon beyond small runs — decoupled weight decay (\(\lambda=0.1\), plus RMSNorm \(\gamma\) decay) and shape-aware RMS update matching (\(0.2\sqrt{\max(A,B)}\), proven via Lemma 1) — and introduces ZeRO-1 Distributed Muon (50% optimizer state memory, \((1,1.25]\times\) DP comm).
- **Key results:** Dense scaling law (399M–1.5B, compute-optimal) shows ~52% FLOPs vs grid-searched AdamW. Controlled 3B/16B MoE (`Moonlight@1.2T` vs `Moonlight-A@1.2T`) improves 10/11 benchmarks (HumanEval +7.9 pp, MATH +3.7 pp, MBPP +3.7 pp; BBH -2.1 pp), with higher weight SVD entropy across >90% of matrices. Full 5.7T Moonlight reaches MMLU 70.0, GSM8K 77.4, HumanEval 48.1.
- **Limits:** Controlled AdamW MoE comparison stops at 1.2T (pre-cooldown); scaling law is dense-only \(\le\) 1.5B; pretrain/SFT optimizer mismatch hurts cross-stage transfer; early max attention logits >100 foreshadowed K2's logit explosion.

### kimi2025-k2

- **Primary links:** [arXiv HTML](https://arxiv.org/html/2507.20534) · [PDF](https://arxiv.org/pdf/2507.20534) · [Reading note](../related-work/readings/kimi2025-k2.md)
- **Contribution:** Introduces **MuonClip**, adding per-head post-update **QK-Clip** to Muon to resolve attention-logit explosion in MLA-based frontier MoEs, and pre-trains **Kimi K2** (1.04T total / 32.6B active, 384 experts, 64 attention heads) on **15.5T tokens** with **zero loss spikes**.
- **Key results:** Eliminates the \(S_{\max} > 1000\) logit explosion observed at 9B/53B with vanilla Muon; on K2 (\(\tau=100\)), QK-Clip activates on 12.7% of heads in the first 70k steps and self-deactivates completely afterward, with negligible loss impact in 0.5B/3B \(\tau=30\) ablations. Kimi-K2-Base achieves MMLU 87.79%, MMLU-Pro 69.17%, EvalPlus 80.33%, MATH 70.22%, GSM8K 92.12%.
- **Limits:** No matched AdamW baseline at 53B or 1T; total GPU hours undisclosed; QK-Clip vs QK-Norm not ablated on non-MLA architectures.

---

### li2026-muon-adamw-reversal

- **Primary links:** [PDF](https://arxiv.org/pdf/2611.03633) · [arXiv](https://arxiv.org/abs/2611.03633) · [Reading note](../related-work/readings/li2026-muon-adamw-reversal.md)
- **Contribution:** Evaluates whether Muon's pretraining loss speedup persists through fine-tuning on the learning–forgetting Pareto frontier (\(\mathcal{L}_{\mathrm{FT}}\) vs. held-out \(\mathcal{L}_{\mathrm{PT}}\)) across ~600 pretraining runs and 29,000 fine-tuning runs on 30M–600M OLMo models (150M–154B DCLM tokens), and introduces the **Margin-to-Spread Ratio (MSR)** \(\rho = \bar{h}/\bar{\kappa}\) to explain perturbation robustness.
- **Key results:** Despite Muon reaching lower pretraining loss at every budget, **AdamW overtakes Muon after fine-tuning** beyond a crossover token–parameter ratio (TPR), in both lowest-pretraining-loss and best-frontier settings across GSM8K, StackMathQA, Alpaca, and MusicPile. On StackMathQA, the crossover TPR drops from **320 TPR at 30M** to **10 TPR at 600M**. In a Gaussian linear associative memory (\(N=\gamma d\)), Theorem 4.2 proves one-step \(\rho^{\mathrm{GD}}/\rho^{\mathrm{Muon}} = \frac{3\pi}{8}(1 - \frac{9}{10\gamma}) + O(\gamma^{-3/2}) + o_p(1) \to 1.18\); both \(10^4\)-step simulations and 30M–100M LMs show \(\rho^{\mathrm{AdamW}}/\rho^{\mathrm{Muon}}\) crossing 1 as TPR grows.
- **Limits:** Tested only on dense models \(\le\)600M under SFT; does not test MoE, MuonClip, RL post-training, or late-stage Muon\(\to\)AdamW switching during WSD cooldown.

---

## Theoretical Background (Linked Standalone Packet)

- **Central Flows for EOS & RMSProp (`cohen2025-central-flows`, ICLR 2025):** [papers/cohen2025-central-flows.md](../../../papers/cohen2025-central-flows.md) · [OpenReview](https://openreview.net/forum?id=sIE2rI3ZPs) · [arXiv](https://arxiv.org/abs/2410.24206). Models time-averaged trajectories at the Edge of Stability via third-order Taylor expansion; derives RMSProp's implicit stationary preconditioner as a convex program (revealing why its \(\|\nabla L\|_{P^{-1}}^2\) term slows descent) and explains **acceleration via regularization** (higher \(\eta\) strengthens implicit sharpness regularization, steering into flatter regions that permit larger stable effective steps). Full-batch, momentum-free (\(\beta_1=0\)) scope.
