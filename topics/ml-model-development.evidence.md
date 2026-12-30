# Evidence: ML Model Development Rules

Companion evidence ledger for [ml-model-development.md](ml-model-development.md).

## Architecture changes & optimizer-compromise shock (2026-12-28)

- **Case (`biattn` Gemma 4 E2B & 31B MT CPT, `~/draft`):**
  - Converting causal source attention to bidirectional (`+biattn`) on Gemma 4
    E2B (`text-and-ple`, 2.35B sparse `PLE` + 20/35 KV-shared layers) under
    imbalanced `65/27/8` sampling and uniform-LR `Adafactor` (`lr = 1e-5`, plus
    an aggressive 24k→60k restart that discarded optimizer state and FP32
    residuals) severely damaged lower-share `en→X` tail languages (`new22`
    `4.900` MX24-Large at `60k`, worse than stock `4.717`; `en→{lv,lt,et}`
    collapsed to `13.9–14.4`).
  - A matched `6k` `causal` vs. `biattn` control on `MetricX-24 XL v2.6`
    isolated **both** the initial `biattn` mask shock (`+0.903` MX24-XL penalty
    on `new22`, `42/44` dirs worse) **and** the imbalanced `Adafactor`/uniform-LR
    damage on sparse `PLE` rows (even pure `causal` still regressed past stock
    to `5.609` vs. `5.295` XL).
  - Switching from `Adafactor` to fused `AdamW` at low LR (`2e-6`, 100 warmup,
    balanced single-sentence pass, zero concat) immediately recovered **43 of
    44** tail directions in just `1,600` steps (`4.900 → 4.547` Large, beating
    stock `4.717` while holding `18-lang` core at `2.310`).
  - Similarly, brute-forcing `biattn` Gemma 4 31B-IT past its transition shock
    by simply continuing longer yielded only a modest `−0.05` net MX24 average
    gain on the 48-lang / 32-dir panels.
- **Takeaway:** Do not compromise on a recommended optimizer merely to fit a
  partial/shared GPU share, and always design an explicit transition regime
  (balanced mix, decoupled param-group LRs, frozen/anchored sparse embeddings
  during shock absorption) for architecture or additional-input model surgery.

## 2026-12-28 — Physical batch before optimizer compromise

- graehl asked to try a smaller physical batch first, allow demonstrated
  cost-efficiency wins without consent, and encourage optional 2- or 4-GPU
  Blackwell Spot. Waiting is acceptable. Compare total spend across GPUs.
- The E2B AdamW failure already had a full GPU. At 1,536 padded tokens
  backward needed 8.75 GiB with 8.46 free and 14.12 reserved but unused
  (`/local/graehl/biattn-e2b-all40-ple/train_adamw.log`). The 1,600-step
  recovery fit batch 16 in 768-token chunks with expandable segments.
  Preserve the examples when splitting. A smaller length cutoff that silently
  drops long examples changes the comparison.
- Correction to the preceding entry. A matched mask contrast estimates the
  mask effect at 6k. Causal CPT vs stock leaves all the other changes bundled.
  The recovery changed data, mixture, LR, concatenation and optimizer together.
  Neither comparison identifies damage from factored moments or proves that
  freezing PLE helps. Stock was already worse on English into Latvian,
  Lithuanian and Estonian than the 60k run (mean 15.37 vs 14.12 Large).
  See `~/draft/research/mt/papers/madlad-400-generalist-mt/talk/talk.repro.md`
  and `~/draft/untracked/ple-lid-1747/paired-stats.txt`.
- Traces. OOM at one chunk size calls for a smaller chunk. Higher throughput
  alone earns no exception. A matched cheaper run reaching the same quality
  qualifies without asking. A full-device failure at batch one can establish
  infeasibility without obligating a Spot purchase.

Contributing-model: 6.3-Astra

## 2026-12-30 — Outlier-free from-scratch pretraining & pretrained static-INT8 guidance

- **Mandate & grounding:** graehl directed placing concrete, evidence-backed
  outlier-suppression guidance to try on **all from-scratch trainings** (without
  locking into Park et al.'s full OSP recipe) plus static-INT8 guidance for
  pretrained models targeting edge TPUs/NPUs. Grounded in the 23-paper survey
  [`surveys/quantization-outlier-suppression/survey.md`](../surveys/quantization-outlier-suppression/survey.md)
  (and cross-linked `frontier-llm-techniques` readings).
- **Why a 3-pillar from-scratch architectural stack (instead of Park et al.'s
  full OSP or Muon alone):**
  - *Normalization & residual variance:* `kim2025-peri-ln` (ICML 2025, 5 seeds
    400M–3.2B) shows Pre-LN variance grows exponentially (overflowing FP16 by
    0.5B tok at 3.2B), whereas **Peri-LN** keeps variance linear, beats Pre-LN
    `+1.9–2.8` pts avg with `<0.5×` seed std, and works even with fixed
    \(\gamma=1\) output norm (production-adopted in `gemma2025-gemma3` with
    **QK-Norm**). `park2025-osp` (ACL 2025, 1.4B/1T) shows **Muon alone still
    has excess kurtosis 1575**, while adding `SSNorm` drops it to `66.7` and
    beats Adam in 16-bit at 100B (`41.8` vs `41.5`) + W4A8 (`12.4` vs `21.6`)
    — whereas Park's learnable `EmbProj` *hurt* 16-bit by `-1.5` pts at 100B
    and full OSP trailed Adam `-1.5` pts in 16-bit at 1T (`44.4` vs `45.9`).
  - *Attention sinks:* `bondarenko2023-quantizable`,
    `sun2024-massive-activations`, and `gu2024-attention-sink` (ICLR 2025
    Spotlight) prove massive activations act as key-only biases (`v*=0`) on
    1–4 sink tokens; `qiu2025-gated-attention` shows post-SDPA headwise `G1`
    sigmoid gating (`<0.01%` params, `<2%` step time) cuts sink share
    `46.7% → 7.3%` and max activation `1053 → 98` while *improving* BF16
    quality, LR tolerance, and YaRN (post-hoc CPT grafting onto converged
    checkpoints fails to dislodge pretrained sinks).
  - *LM-head common-mode feedback:* `xu2026-incoherent-feedback` (Dec 2026,
    `provisional`, 9B MoE/134B) explains why Muon trunks still grow late-layer
    massive activations (AdamW rank-1 common-mode feedback at the LM head) and
    shows **HadaSmooth** (0 params, `+0.10%` train time, **0.0% deploy cost**
    via \(W_{\mathrm{deploy}} \leftarrow WH\)) + `Frz-γ` slightly beats Base
    in BF16 (`61.89%` vs `61.58%`), cuts L24 top-1 share `207×`, and lifts
    zero-overhead static per-tensor W8A8 `+5.34 pp` (`49.70% → 55.04%`;
    `60.56%` w/ folded SmoothQuant). Strictly supersedes Park's `EmbProj`.
    (Same paper warns EMA centering collapses Sigmoid+ALF MoE routers by 60%.)
  - *Optimizer–PTQ reversal (why kurtosis/MMR cannot be the gate):*
    `vlassis2025-beyond-outliers` (ICLR 2026, 50M–1.5B, 6 optimizers) shows
    **Muon wins BF16 (`69.19%`) and has lowest MMR, yet loses worst on matched
    row-wise W4A4 RTN PTQ (`47.75%` vs Shampoo `63.88%` / AdamW `62.51%`)**
    due to cross-layer error amplification \(A_\ell\), reversing under QuEST
    QAT (`Muon 67.08% > AdamW 66.82%`).
- **Why static per-tensor pretrained guidance diverges from dynamic GPU PTQ:**
  - `son2024-cushioncache`, `chen2024-prefixquant`, `wang2025-mergequant`, and
    `zhang2026-quantnpu` independently prove dynamic-evaluated rotation/smoothing
    methods collapse under static per-tensor ranges (SmoothQuant-O3 `14,022`
    PPL; static Hadamard W4A4 `141.02`; dynamic-trained SpinQuant deployed
    statically `1187.69` C4; MergeQuant falls back to dynamic on `down_proj`
    and `o_proj`).
  - `chen2024-prefixquant` rescues causal-decoder static per-tensor W8A8 to
    `6.17` vs FP16 `6.14` (and W4A4KV4 `71.08%`, beating dynamic SpinQuant
    `68.23%`) via 12s offline sink prefixing; `zhang2026-quantnpu` achieves
    zero-online-WHT integer-only static W8A8 (`16.42 / 0.6165` vs FP32
    `16.85 / 0.6130`, `15.1%` faster W4A8 than W4A16 on Hexagon SM8650) via
    two-stage selective static optimization + top-10% `down_proj` INT16;
    `li2024-svdquant` provides a zero-custom-op low-rank 16-bit outlier-absorption
    branch transferrable selectively to worst `wo` layers (folding \(\lambda^{-1}\)
    into `W_up`).
  - For QAT: `liu2025-paretoq` establishes ~90/10 FP\(\to\)QAT (`wd=0`),
    `gemma2025-gemma3` + `hu2025-ostquant` establish short KD/KL-Top
    self-distillation (hard CE on WikiText overfits PPL while hurting ARC
    `2.2–2.8 pp` in `hu2025-ostquant` and zero-shot `1.0–2.7 pp` + MATH-500
    collapse `3.0%` in `mao2025-sasq`), and `panferov2025-quest` §4.6 confirms
    trust-masked STE stabilizes W+A QAT even without online Hadamard.
- **Traces:** (1) From-scratch ASR/MT student → agent applies `Peri-LN +
  SSNorm/Frz-γ + QK-Norm + headwise G1 + HadaSmooth` and verifies BF16 +
  static-INT8 jointly rather than relying on kurtosis or Park's `EmbProj`.
  (2) Pretrained checkpoint → static-INT8 mobile TPU/NPU → agent runs outlier
  geometry diagnostic first, avoids dynamic-only QuaRot/SpinQuant drop-ins,
  chooses PrefixQuant / Quant.npu / selective SVDQuant `wo` branch, and if QAT
  is required uses short KL-Top self-distillation rather than hard CE or raw
  norm penalties.

Contributing-model: 4-neon
