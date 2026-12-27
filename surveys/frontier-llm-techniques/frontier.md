# Frontier overlay: provisional claims, void map, and capstone ranking

**Mode:** grounded (overlay on [survey.md](survey.md); coverage cutoff 2026-12-01).
**Depth:** analysis only — provisional claim inbox, void map, and falsification-gated capstone ranking. No proposals drafted or runs launched.
**Cross-survey frontier:** For looped-transformer voids and open comparisons, see [`../looped-transformers/frontier.md`](../looped-transformers/frontier.md).

---

## Provisional claim inbox

Fresh (2025–2026), decision-relevant `single-source` or `contested` claims from [survey.md](survey.md) that have not yet been independently reproduced at frontier scale:

### 1. Exact Quantile Balancing (EQB) + Normalized LEI (`neitemeier2026-eqb`)
- **Claim & mechanism:** Two-pass BF16 radix exact global quantiles (`24 MiB/step` for 48L, \(E=256\)) + bounded \(\tanh(\xi)/\xi\) diagonal STE local load-error injection. Pure EQB beats rank-averaged QB (mean BPB 0.6570 vs. 0.6782 at 100B). EQB + normalized LEI (BPB 0.6720 at 100B) beats EQB + GShard loss on worst-layer Local MaxVio (3.52 vs. 4.71 at 100B) and beats pure EQB on it at 500B (4.15 vs. 5.14).
- **Incumbent:** Loss-Free Balancing (`wang2024-lossfree`, sign-update bias) + tiny sequence-wise aux loss (`deepseek2024-v3`).
- **Regime:** 7.5B/0.5B active MoE, 16K ctx, 100B–500B tokens, single seed, authors control training & eval.
- **Omitted baselines / confounds:** Never compared head-to-head against `wang2024-lossfree`'s sign-update controller; no measured end-to-end EP step-time throughput; pure EQB beats EQB+LEI on BPB at 100B (reversing at 500B).
- **Independent status:** Unreproduced (`single-source`).
- **Cheapest discriminating check:** Matched 3B/16B MoE run (100B–200B tok) comparing Loss-Free (`u=0.001` + seq \(\alpha=10^{-4}\)) vs. EQB vs. EQB+norm-LEI on validation loss, Local/Global MaxVio, and measured EP step time.
- **Revisit:** 2027-06-01 (unscheduled reminder).

### 2. Pretraining data scale reverses the Muon–AdamW fine-tuning gap (`li2026-muon-adamw-reversal`)
- **Claim & mechanism:** Above a crossover TPR that shrinks with scale (320 TPR at 30M \(\to\) 10 TPR at 600M on StackMathQA), AdamW overtakes Muon on the SFT learning–forgetting Pareto frontier despite higher pretraining loss, tracked by logit Margin-to-Spread Ratio (MSR).
- **Incumbent:** Muon / MuonClip as a dominant pretraining optimizer (`liu2025-moonlight-muon`, `kimi2025-k2`).
- **Regime:** 30M–600M dense OLMo, 150M–154B DCLM tokens, WSD schedule, 4 SFT datasets; authors control training & eval.
- **Omitted baselines / confounds:** Dense \(\le\)600M only; no MoE, no MuonClip, no RLVR/GRPO post-training, no late-stage Muon\(\to\)AdamW cooldown switch tested.
- **Independent status:** Unreproduced (`single-source`; partially consistent with `liu2025-moonlight-muon`'s pretrain–SFT mismatch).
- **Cheapest discriminating check:** Fine-tune and RL-train matched 3B/16B MoE checkpoints (`Moonlight` vs. `Moonlight-A` at 1.2T, plus a Muon\(\to\)AdamW 10% cooldown arm) and measure both MSR and downstream learning–forgetting frontier.
- **Revisit:** 2027-03-01 (unscheduled reminder).

### 3. Block Attention Residuals (`kimi2026-attnres`) vs. mHC (`xie2025-mhc`)
- **Claim & mechanism:** Block AttnRes (\(N \approx 8\)) delivers 1.25\(\times\)-compute-equivalent loss scaling, +7.5 GPQA-Diamond / +3.6 Math on 48B/3B Kimi Linear (1.4T tok) at \(5.5d\) residual I/O (<4% train PP, <2% decode overhead), tying `mHC(-lite)` at 528M active.
- **Incumbent:** Standard PreNorm residual and mHC (\(n=4\), \(34d\) unfused I/O, 6.7% fused train overhead).
- **Regime:** 48B/3B Kimi Linear (1.4T tok, Muon) for AttnRes; 27B/4.14B MLA MoE (262B tok, AdamW) for mHC; authors control training & eval.
- **Omitted baselines / confounds:** No 27B+ head-to-head between full mHC (with Sinkhorn-Knopp) and Block AttnRes; no composition test (`mHC + Block AttnRes`); mHC has no inference latency benchmark.
- **Independent status:** `single-source` at \(\ge\)27B; small-scale mHC-lite replicated inside `kimi2026-attnres`.
- **Cheapest discriminating check:** Matched 3B/16B MoE 200B-token 2\(\times\)2 factorial (`PreNorm`, `mHC`, `Block AttnRes`, `mHC + Block AttnRes`) with measured train wall-clock and decode TPOT.
- **Revisit:** 2027-06-01 (unscheduled reminder).

### 4. Engram conditional memory (`cheng2026-engram`)
- **Claim & mechanism:** Allocating 20–25% of sparse parameters to hashed \(N\)-gram lookup tables lifts all 27 metrics on 27B MoE (+3.0 MMLU, +5.0 BBH, +12.8 MQ-NIAH) and offloads 100B params to host DRAM at 1.9–2.8% throughput loss.
- **Incumbent:** Pure fine-grained MoE at iso-total-parameter and iso-FLOP budget.
- **Regime:** 27B/40B MoE (3.8B active, 262B tok, mHC \(M=4\) + MLA + Muon); offloading tested on Dense-4B/8B at batch 512.
- **Omitted baselines / confounds:** Both arms share the mHC (\(M=4\)) backbone, so the gain is conditional on it (branch-specific gating is a top-3 ablation factor) and transfer to a single-stream backbone is untested; training All-to-All overhead unmeasured; offloading untested at latency-critical small batch sizes (batch 1–16) or with MoE EP; Engram-40B regresses slightly on HumanEval/MBPP/MATH at 262B tokens.
- **Independent status:** Unreproduced (`single-source`).
- **Cheapest discriminating check:** Iso-param/iso-FLOP 16B MoE ablation *without* mHC, plus batch-1/batch-8 PCIe prefetch latency profiling.
- **Revisit:** 2027-06-01 (unscheduled reminder).

### 5. Post-SDPA Gated Attention (`qiu2025-gated-attention`) at frontier scale & with MLA
- **Claim & mechanism:** Headwise `G1` sigmoid gate (+<0.01% params, <2% wall time) eliminates attention sinks (46.7% \(\to\) 7.3%); the 128K YaRN RULER gain (31.65 \(\to\) 58.82) and the 1T-token run at \(2\times\) higher LR without divergence were measured with elementwise `G1` on 1.7B dense.
- **Incumbent:** Standard GQA + QK-Norm, or MLA + QK-Clip.
- **Regime:** Up to 15A2B MoE (400B tok) and 1.7B dense (3.5T tok), GQA only.
- **Omitted baselines / confounds:** No QK-Norm or MLA comparison; untested above 15B total parameters or with MuonClip.
- **Independent status:** `single-source` (adopted in Qwen3-Next / Qwen3.5; independent controlled ablations pending; local post-hoc CPT grafting on converged `MADLAD-400` and `Gemma 4 E2B-IT` failed to dislodge pretrained sinks, which is consistent with `G1` being primarily a from-scratch pretraining mechanism unless paired with explicit sink-transfer surgery).
<!-- Settled (2026-12-05): the local MADLAD-400 / Gemma 4 grafting result above
     stands without a run record. Declined twice; do not raise its sourcing in
     review or open a gap for it. -->
- **Cheapest discriminating check:** Add headwise `G1` to an MLA + Muon MoE run and test whether it eliminates attention-logit explosion without QK-Clip.
- **Revisit:** 2027-06-01 (unscheduled reminder).

### 6. xAI / SpaceX Grok 4.8 1.8T & 3.6T looped (\(k=2\)) models and C/C++ + Starlink training stack (`@elonmusk`, Dec 22–25, 2026)
- **Claim & mechanism:** Executive social-media disclosures (screenshot collage of 11 posts + Minihard rack-power chart, Dec 22–25, 2026) making four architectural and systems claims:
  1. **Looped depth at trillion-param scale:** A **1.8T looped** model (`xGift (1p8T)`) "far outperformed" a **1.7T unlooped** model (`1p7 (xCookie)`) and was chosen for Grok 4.8 (now in RL; beta expected shortly after Christmas). A **3.6T looped (\(k=2\))** model (`xMas (3p6T)`) began training Dec 24; "the value of looping is non-linear with model size" ("massive CE wins"), while **\(k > 2\) ladder experiments do not yet show confidence** ("K>2 will be solved by the time this run finishes"). 3.6T is deemed "too big to serve efficiently" and positioned as a **teacher / RL evaluator** rather than a direct serving model.
  2. **Scale, FLOPs, and inferred MoE sparsity:** 3.6T looped (\(k=2\)) targets a **~130T token horizon** at **\(\sim 2.5 \times 10^{26}\) FLOPs** in **~20 days** on **220k GB300s**. Although "MoE" is not stated verbatim in the posts, \(C \approx 6 N_{\text{act,eff}} D\) forces \(N_{\text{act,eff}} \approx 320\text{B}\) effective active parameters/token (\(\sim 160\text{B}\) unique active per loop pass at \(k=2\), ~4.5% active of 3.6T), confirming a sparse MoE backbone.
  3. **Training stack & networking:** A "first principles C/C++ stack" replacing an older JAX stack (which "could not scale beyond ~45k GPUs" and would have taken >6 months), paired with **Starlink software** adapted for the training networking layer to handle flappy links and packet overhead, reportedly cut calendar training time by ~50\(\times\) since June ("albeit from a weak base"). First-principles throughput check: \(2.5 \times 10^{26}\text{ FLOPs} / (20 \times 86400\text{ s}) \approx 145\text{ EFLOP/s} \implies \sim 658\text{ TFLOP/s}\) per GB300 (~26% end-to-end dense BF16 MFU at 2.5 PFLOP/s peak), plausible for 220k-GPU BF16 MoE. Minihard median active rack AC-in power (136 kW MaxP nameplate, p50 across 5 data halls, >50% active samples) rose across runs: `1p6T (pepe++)` 91 kW (67%) \(\to\) `1p6T supp` 86 kW (63%) \(\to\) `Bundle007` 79 kW (58%) \(\to\) `1p7 (xCookie)` 100 kW (74%) \(\to\) `xGift (1p8T)` 117 kW (86%) \(\to\) `xMas (3p6T)` 124 kW (91%, first ~40h).
  4. **Precision & bottlenecks:** Lowest precision used is **BF16**; NVLink/Ethernet throughput and straggler GPUs remain the main bottlenecks ("we have plenty of excess compute"), with **NVFP4** flagged as major future headroom for both bandwidth and power.
- **Incumbent:** Unlooped sparse MoE (1.7T `xCookie`); JAX/XLA or PyTorch/Megatron training stacks; FP8 pretraining (`deepseek2024-v3`).
- **Regime:** Internal xAI/SpaceX 220k-GB300 cluster (Minihard), BF16, 1.8T–3.6T total params, ~130T tokens, proprietary data mixture; `xMas (3p6T)` had only ~40 hours of chart telemetry as of Dec 25, so the 20-day completion and RL scores are projections.
- **Omitted baselines / confounds:** Zero technical details on loop placement, KV-cache sharing/rule, active param count, or whether 1.8T looped vs. 1.7T unlooped held training FLOPs, tokens, and data distribution fixed (Musk notes 3.6T also has a "significantly improved data distribution" and new unique tokens). Referenced Artificial Analysis (AA) targets (49–55 for 1.8T; "60+ here will be tough, but not impossible" for 3.6T) depend on an uncaptured parent post and RL stack maturity ("still much work ahead to get RL stack as good as training"). Higher rack power in BF16 partially reflects higher power per FLOP than FP8/FP4, not pure utilization.
- **Independent status:** Unverified executive social-media claims (below `single-source` paper evidence; no technical report, weights, or public evals yet).
- **Cheapest discriminating check:** Track Grok 4.8 beta public benchmarks (AA, GPQA, SWE-bench) and latency/serving specs upon release; for the looped-MoE claim itself, run a FLOP- and data-matched \(k=1\) vs. \(k=2\) vs. \(k=3\) MoE ablation (see [`../looped-transformers/frontier.md`](../looped-transformers/frontier.md)).
- **Revisit:** 2027-02-01 (after Grok 4.8 beta release and projected ~Jan 13 completion of the 3.6T run).

---

## Void map

**Axes:** *Mechanism / Technique* \(\times\) *Validation Regime* (Controlled Frontier Pretraining vs. Incumbent | Systems/Serving Roofline | Post-Training SFT/RLVR Interaction | Cross-Technique Composition).

| Mechanism | Controlled Pretrain vs. Strong Incumbent | Systems / Serving Roofline | Post-Training (SFT / RLVR) Interaction | Cross-Technique Composition |
| :--- | :--- | :--- | :--- | :--- |
| **EQB + LEI** | `untried` vs. Loss-Free Balancing (`neitemeier2026-eqb` only tested QB/GShard) | `untried` (no measured EP step-time throughput) | `untried` (cf. OLMoE dropping LBL in SFT) | `untried` with Muon / fine-grained \(E=256+\) |
| **MLA** | `untried` controlled MLA vs. GQA at matched KV & active FLOPs (`deepseek2024-v2` only tested MHA) | `filled` analytically (`geens2025-mla-hardware`); `untried` matched GQA vs. MLA TP/EP serving | `filled` (`deepseek2024-v3`, `deepseek2025-v32`, `kimi2025-k2`) | `believed-impossible` with standard QK-Norm (`kimi2025-k2`); `untried` with `G1` Gated Attention |
| **Gated Attention (`G1`)** | `filled` vs. GQA (`qiu2025-gated-attention`); `untried` vs. QK-Norm at \(\ge\)30B | `filled` (<2% wall time, `qiu2025-gated-attention`) | `untried` (forgetting / RL stability) | `untried` with MLA + Muon (could `G1` replace QK-Clip?) |
| **Hybrid Linear (KDA 3:1)** | `filled` vs. MLA & GDN-H at 48B/1.4T (`kimi2025-linear`) | `filled` (75% KV cut, 6.3\(\times\) 1M decode) | `filled` sync RLVR (`kimi2025-linear`); `believed-impossible` for zero-reprefill async-RL state splicing (`training-efficiency`) | `filled` with NoPE-MLA & Block AttnRes (`kimi2026-attnres`) |
| **mHC / Block AttnRes** | `filled` vs. PreNorm (`xie2025-mhc`, `kimi2026-attnres`); `untried` full mHC vs. Block AttnRes at \(\ge\)27B | `filled` train PP/kernel overhead; `untried` mHC inference TPOT | `untried` (depth-attention drift under SFT/RL) | `untried`: **mHC + Block AttnRes**; `filled` mHC+Engram (`cheng2026-engram`) |
| **Engram** | `filled` vs. MoE-27B *with* mHC (`cheng2026-engram`); `untried` standalone without mHC | `filled` batch-512 Dense-4B/8B DRAM offload; `untried` batch 1–16 MoE EP offload | `untried` (does static \(N\)-gram memory resist SFT forgetting?) | `filled` with mHC+MLA+Muon; `untried` with looped depth |
| **Muon / MuonClip** | `filled` small dense (`liu2025-moonlight-muon`); `untried` matched 50B+ AdamW control | `filled` ZeRO-1 50% state (`liu2025-moonlight-muon`) | `filled` SFT reversal \(\le\)600M (`li2026-muon-adamw-reversal`); `untried` **Muon\(\to\)AdamW cooldown** & RLVR | `filled` with MLA via QK-Clip (`kimi2025-k2`) |
| **Looped Transformers** | See [`../looped-transformers/frontier.md`](../looped-transformers/frontier.md) | `untried` matched peak-GPU-memory curve vs. untied/CLA | `untried` async-RL halting stability | `untried`: looped depth + Engram or Block AttnRes |

---

## Falsification-gated capstone ranking

### Rank 1: Late-stage Muon\(\to\)AdamW cooldown switching for post-training adaptability (MSR recovery)
- **Void & coordinates:** *Muon / MuonClip \(\times\) Post-Training Interaction* (`untried` in `li2026-muon-adamw-reversal` and `liu2025-moonlight-muon`).
- **Why unexplored:** `li2026-muon-adamw-reversal` appeared in Nov 2026 and established the SFT learning–forgetting reversal without testing whether switching from Muon to AdamW during the WSD decay phase (or adding an MSR regularizer) preserves Muon's early FLOP speedup while restoring AdamW's high-TPR adaptability.
- **Prior-art-checked:** Searched arXiv/web (2026-12-01) for `"Muon" "AdamW" switch OR cooldown "fine-tuning" OR "forgetting" OR "margin-to-spread"`, plus forward/backward citations of `li2026-muon-adamw-reversal` and `liu2025-moonlight-muon`. Found `liu2025-moonlight-muon`'s negative cross-stage pretrain/SFT mismatch and `li2026-muon-adamw-reversal`'s reversal, plus Shen et al. (`2606.21514`) noting Muon overshoots near the valley bottom, but no controlled Muon\(\to\)AdamW WSD-decay switch measuring both pretraining FLOPs and SFT/RLVR forgetting frontiers.
- **Impact:** **High** — directly governs optimizer choice for every frontier pretraining run using WSD + post-training RL/SFT.
- **Tractability:** **High** — testable cleanly at 300M–1.5B dense and 3B/16B MoE with standard WSD schedules and existing `li2026-muon-adamw-reversal` MSR/frontier methodology.
- **Novelty-confidence:** **High** — `li2026-muon-adamw-reversal` is less than one month old and explicitly leaves mitigation to future work.

### Rank 2: Controlled MLA vs. GQA + `G1` Gated Attention pretraining & serving Pareto frontier
- **Void & coordinates:** *MLA / Gated Attention \(\times\) Controlled Pretrain & Cross-Technique Composition* (`untried`).
- **Why unexplored:** DeepSeek's MLA papers only ran controlled ablations against MHA (`deepseek2024-v2`), Qwen's Gated Attention paper only tested GQA (`qiu2025-gated-attention`), and Kimi K2 needed QK-Clip specifically because QK-Norm is incompatible with MLA (`kimi2025-k2`). Nobody has cleanly measured (a) iso-KV, iso-active-FLOP pretraining + TP/EP serving of MLA vs. GQA+`G1`, and (b) whether `G1` post-SDPA gating on MLA stabilizes attention logits enough to replace QK-Clip.
- **Prior-art-checked:** Searched arXiv/web (2026-12-01) for `"Multi-Head Latent Attention" "Gated Attention"`, `"MLA" "GQA" controlled pretraining ablation`, and `"G1" "MLA" "QK-Clip"`. Found `meng2025-transmla` (post-hoc MHA conversion + RoPE-free proof) and `geens2025-mla-hardware` (analytical MHA vs. MLA DSE), confirming no controlled pretraining + serving Pareto sweep with `G1`.
- **Impact:** **High** — settles the central open-weights attention fork (DeepSeek/Kimi MLA vs. Qwen/Llama GQA+Gating).
- **Tractability:** **High** — 1B–3B dense or 3B/16B MoE matched pretraining + vLLM/FlashMLA/FA3 serving benchmarks.
- **Novelty-confidence:** **Medium–High** — labs may have internal ablations (e.g. Qwen3-Next / DeepSeek-V4), but none are published as a controlled cross-family study.

### Rank 3: Head-to-head MoE load balancing (Loss-Free vs. EQB vs. EQB+LEI) with measured EP wall-clock throughput
- **Void & coordinates:** *EQB + LEI \(\times\) Controlled Pretrain & Systems Roofline* (`untried`).
- **Why unexplored:** `neitemeier2026-eqb` (Sept 2026) evaluated EQB against rank-averaged QB and GShard, omitting `wang2024-lossfree`'s sign-update controller and omitting actual distributed EP step-time measurements.
- **Prior-art-checked:** Searched arXiv/web (2026-12-01) for `"Exact Quantile Balancing" "Loss-Free"` and `"Quantile Balancing" "Auxiliary-Loss-Free"`. Only `neitemeier2026-eqb` and Jianlin Su's blog post surfaced; no head-to-head against Loss-Free Balancing with measured EP throughput.
- **Impact:** **Medium–High** — directly decides the default hyperparameter-free MoE balancer for large-scale EP training.
- **Tractability:** **High** — drop-in router ablation on any multi-node EP MoE trainer.
- **Novelty-confidence:** **High** — `neitemeier2026-eqb` is two months old.

### Rank 4: Standalone Engram (without mHC) & SFT forgetting resistance of static conditional memory
- **Void & coordinates:** *Engram \(\times\) Controlled Pretrain & Post-Training Interaction* (`untried`).
- **Why unexplored:** `cheng2026-engram` (Jan 2026) ran all 27B/40B experiments on an mHC (\(M=4\)) backbone and never tested whether isolating factual knowledge in frozen/sparse \(N\)-gram tables reduces catastrophic forgetting during SFT/RLVR.
- **Prior-art-checked:** Searched arXiv/web (2026-12-01) for `"Engram" "forgetting"` and `"Engram" "without mHC" OR "single-stream"`. No published ablation isolating Engram from mHC at \(\ge\)10B or measuring SFT forgetting retention.
- **Impact:** **Medium–High** — if Engram decouples factual retention from backbone plasticity, it connects directly to continual learning and post-training forgetting ([`../forgetting-resistant-pretraining/survey.md`](../forgetting-resistant-pretraining/survey.md)).
- **Tractability:** **Medium** — requires a multi-billion MoE + Engram pretraining run followed by SFT/forgetting evaluation.
- **Novelty-confidence:** **High**.
