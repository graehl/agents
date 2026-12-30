# Shared ML model development

> Cross-project entry point for ML training, fine-tuning, decoding, and
> evaluation across graehl's projects. Owning project rules (`RULES.md` /
> `PROGRAM.md`) still govern the actual work.

Topic: `ml-model-development`

Read before planning, implementing, or running ML model training or evaluation,
including fine-tuning, decoding, and experiment scale-up. Follow only the
references relevant to the task.

## Reuse and shared learnings

- When establishing a program or materially revising its data, representation,
  or evaluation contracts, follow
  [research program setup](research-program-setup.md).
- Before writing a new training/evaluation path or recipe, search sibling
  programs and shared libraries (in `~/draft`, across ASR, MT, PII, and
  model-composition) for existing mechanisms and evidence. Distinguish a
  reusable mechanism from a scoped empirical prior.
- **Record every reproducible improvement as tentative standard practice with
  its expected impact stated** (graehl, 2026-12-02) — in the controlling
  `PROGRAM.md` and, when of general-ML importance, here or in the relevant
  `~/agents` topic owner.

## Quality, experiment order, and execution

- **ONNX sequence exports:** Read [ONNX exports](onnx-exports.md) before
  creating or changing an export or batching interface. Default to
  right-padded inputs with explicit lengths and in-graph masks.
- **Data splits:** Read [training data](training-data.md) before acquiring or
  partitioning data. Keep whole source documents/recordings on one side of a
  split.
- **Pretrained tokenizer Unicode audit:** On pretrained model intake, audit
  `tokenizer.json`'s `normalizer` and the vocabulary's NFC/NFD/NFKC split
  ([research-program-setup](research-program-setup.md#text-normalization-is-a-representation-decision)):
  favor any form covering `>= 99%` of tokens (default NFC), enforce it across
  train, eval, runtime, and ASR↔LM/MT boundaries rather than mutating vocab
  strings in place, and preserve NFC/NFD equivalence closure when pruning a
  `normalizer: null` vocabulary.
- **Experiment order and execution readiness:** Prefer cheap upstream
  improvements over expensive inference options
  ([Experiment order](../_RESEARCH/judgment.md#experiment-order-for-model-development)),
  and verify real-caller batching/cache behavior and amortized payoff before
  scaling ([ML execution readiness](../_RUNS/resources.md#ml-execution-readiness)).
  Length-sorted static batching is usually sufficient for inference; reserve
  continuous/in-flight batching for sustained high-volume queues with wide
  length variance where whole-workload wall time clearly pays for the
  complexity.
- **Speculative GPU utilization & advisory intent (graehl, 2026-12-19):** A
  **fully idle GPU on any machine we have up (local or Spot) is an invitation
  to use** when a session notices a worthy follow-up opportunity relative to
  what is already on-deck (e.g., a short probe or CPT leg that is still
  improving). Check `agentctl others`, `agentctl spot list`, and live
  `nvidia-smi` first, and surface visible intent/waiting via `agentctl`
  (`agentctl active "local GPU busy/waiting: <run>"` / `agentctl spot` leases),
  understanding that `agentctl` intent records are **advisory and time out**
  when a session goes idle (if two peers race and one or both OOM, that is
  acceptable — just recover cleanly). Start the worthy run speculatively in the
  background rather than idling while stopping to ask, and report what was
  launched so the user can redirect or cancel it.
- **Optimizer fit and quality per dollar (graehl, 2026-12-28):** Prefer
  validated fused kernels (e.g. CUDA AdamW). Before trading optimizer state
  for memory, try smaller physical batches with the recommended optimizer.
  Accumulate to the same logical batch, preserving loss normalization and
  clipping once per update. Test through state allocation and the next backward.
  A shared GPU, a slow step or a single OOM doesn't justify a downgrade.
  Wait for full capacity or consider sharding across 2 or 4 Blackwells on
  Spot (encouraged, optional). Favor quality per dollar over elapsed time.
  Without consent, adopt a smaller-state optimizer only if a matched comparison
  beats that accumulated baseline on held-out quality at equal spend or cost
  to target quality, or even the minimum viable batch demonstrably cannot fit
  on full hardware. Ask before accepting lower quality.
- **Architecture changes & additional-inputs model surgery (graehl,
  2026-12-28):** Changing attention masks (e.g., causal→bidirectional),
  wiring new conditioning inputs/heads, or altering model structure induces an
  initial distribution shock; continuing training past the expected initial
  dip is normal, but do not rely on brute-force continuation alone under an
  imbalanced mix or coarse optimizer. Plan the transition regime explicitly:
  use balanced sampling, appropriate optimizer state (`AdamW`, not
  row/col-factored approximations on sparse embeddings), decoupled param-group
  LRs (freeze or low-LR-anchor sparse/pretrained embeddings during initial
  shock absorption), and preserve optimizer state across continuations (see
  [ml-model-development.evidence.md](ml-model-development.evidence.md)).
- **Outlier-free from-scratch pretraining default (graehl, 2026-12-30;
  [survey](../surveys/quantization-outlier-suppression/survey.md)):** Try the
  low-cost outlier-suppression stack on **all from-scratch trainings**
  (MT students, ASR encoders/LMs, general Transformers), gated by a cheap
  matched BF16 + target static-INT8 A/B check (never proxy on kurtosis/MMR
  alone, which fails to predict PTQ across optimizers):
  1. **Peri-LN** (\(y = x + \mathrm{Norm}(\mathrm{Module}(\mathrm{Norm}(x)))\))
     with **Single-Scale or fixed-\(\gamma\) Output-RMSNorm** (`SSNorm` /
     `Frz-γ`), plus **QK-Norm** (MHA/GQA; **QK-Clip** for MLA).
  2. **Post-SDPA headwise sigmoid gate (`G1`)** (or explicit **key-only bias**
     `k*, v* = 0` when a query-dependent gate is unwanted) to eliminate
     attention sinks; do not expect post-hoc CPT grafting of `G1` to dislodge
     already-pretrained sinks.
  3. **HadaSmooth** (fixed Kronecker Hadamard \(H\) before the LM/output head,
     plus \(H^\top\) on tied input embeddings for **Dual-Hadamard**, folded
     offline into \(W_{\mathrm{deploy}} \leftarrow WH\) at 0% inference cost;
     prefer over learnable `EmbProj`, which regresses 16-bit quality). Do not
     apply EMA residual centering to Sigmoid MoE routers.
  4. **Optimizer check:** Muon/SOAP improve training efficiency and Muon works
     well under QAT, but Muon can suffer worse cross-layer error amplification
     on RTN PTQ than AdamW/Shampoo — verify optimizer choice directly under the
     target deployment quantizer.
- **Pretrained static-INT8 PTQ/QAT for mobile NPUs & TPUs (2026-12-30;
  [survey](../surveys/quantization-outlier-suppression/survey.md)):** Do
  **not** blindly apply dynamic per-token GPU PTQ papers (`QuaRot`, `SpinQuant`,
  `DuQuant`, `FlatQuant`, `OSTQuant`) verbatim to **static per-tensor** edge
  compilers (LiteRT, Qualcomm QNN/ExecuTorch) — 1–4 outlier/sink tokens survive
  intra-token rotations and blow up shared static scales. Instead:
  1. **Diagnose offending layers (`down_proj`/`wo`, `o_proj`, residual) first:**
     separate token-localized sink spikes from all-token channel outliers.
  2. **Causal decoders with token-localized sinks:** try **PrefixQuant**
     (offline 12s sink detection into a static FP16 KV prefix), ablating
     with/without online Hadamards (`R_3, R_4`).
  3. **Zero-online-WHT mobile NPUs / bidirectional encoders / heavy-tailed
     `down_proj` (`wo`):** use **Quant.npu** (offline-folded `R_1, R_2` +
     two-stage selective static-scale optimization keeping unrotated
     heavy-tailed outputs/KV/SiLU out of Stage 1 backprop + promoting only the
     top ~10% worst `down_proj` layers to 16-bit) **or** a selective
     **SVDQuant** rank-16/32 BF16 branch on those worst `wo` layers (folding
     \(\lambda^{-1}\) offline into `W_up` — zero custom kernels).
  4. **When QAT is needed:** prefer ~90% FP pretrain + short **self-distillation
     KD-QAT** (`~5k` steps, **KL-Top** `k=256–1000` against frozen BF16 logits
     on a matched task mix, `wd=0`, LSQ or QuEST trust-masked STE gradients);
     avoid hard CE on small calibration corpora (overfits PPL, hurts zero-shot
     and autoregressive generation) and avoid raw activation-norm penalties.
- **Provenance, adaptation, and RL guardrails:** Keep run/config provenance
  through [RUNS](../RUNS.md) and comparisons through
  [research evidence](../_RESEARCH/evidence.md). Read
  [fine-tuning](fine-tuning.md) for replay, `AdamWScheduleFree`/WSD/Muon/8-bit
  schedules, supervision-quality ceilings, checkpoint optimizer round-trip
  verification, and early stopping; read [training data](training-data.md) for
  draw-time shuffling, document-boundary-aware packing/length-binning, and
  non-destructive filtering; read [mixed-policy RL](mixed-policy-rl.md) before
  reward tuning or async RL (presume learned-metric RL is metric-gaming until
  confirmed off-reward, anchor on general capabilities, and stabilize lag/TIM).

## Standing project rules vs. Pareto-better methods

Applies when evidence shows a better accuracy-for-compute ML method or model
choice is blocked by a standing project rule (`RULES.md`, `AGENTS*.md`,
`PROGRAM.md`, or `_PROGRAM/`).

- **Raise for override and bypass temporarily:** Whenever evidence gives
  reasonable suspicion that an alternative ML method or model selection would
  be Pareto-better than a technique mandated by a standing project rule, flag
  that rule for override and feel free to bypass it temporarily to test or use
  the better option. "Pareto-better" is construed broadly: better on an
  explicit or inferred accuracy/cost tradeoff, or likely to beat the
  incumbent's accuracy if swept or scaled to equal or lower cost — you do not
  need a cost- or accuracy-matched point (or strict two-axis dominance) in hand
  first.
- **Check provenance (`git blame` / `Contributing-model:`):** Inspect who
  authored the blocking rule. Because Anthropic models have a recurring
  pattern of writing unasked lasting rules and bans (and misattributing them),
  if an Anthropic model authored the rule, correct the rule directly and alert
  the user. Otherwise, keep a dated user-attributed rule intact until the user
  confirms the override.

## Partial training is named and chosen explicitly

(graehl, 2026-11-24) **Partial training** is any run where some
starting weights cannot change freely (LoRA/adapter, frozen layers/modules,
head-only). An untagged name asserts that every weight was trained.

| Tag | Meaning |
|---|---|
| `r64` / `r64-attn` | rank-64 adapter on all layers (add module qualifier when arms differ) |
| `r64·top8` | composable tags: rank-64 adapter on last 8 layers only (`r64-attn·frz10`, etc.) |
| `frz8` / `top4` | first 8 layers frozen / only last 4 layers trained |
| `enc-frz` / `dec-frz` / `head` | encoder frozen / decoder frozen / output head only |

- **Keep the scope tag everywhere:** Carry the tag in the run name, directory,
  table label (or a dedicated "Trained" column), plot legend, and prose (never
  write a bare "fine-tune" for partial training; if a label must shorten, drop
  something else).
- **Explicit option & startup announcement:** Leaving weights untrained must
  be an explicitly named CLI option (never a silent default or hardcoded
  constant), and the trainer prints and records at startup: trained vs. total
  parameter counts, layers trained out of total, and adapter rank/modules.

## Shared ML entry points

Discovery pointers (`~/agents` owns cross-project policy/surveys; `~/draft`
owns ML implementations, project contracts, and evidence; do not make unrelated
projects depend on `~/draft` to run):

| Concern | Canonical starting point |
|---|---|
| Canonical `~/draft` rules index | `~/draft/RULES.md` |
| Shared training, checkpointing, samplers | `~/draft/trainlib.py` (`WeightedLengthBatchSampler`, `LogicalMixBatchSampler`), `~/draft/topics/fine-tune-checklist/general.md` |
| Selection vs. held-out evaluation | `~/draft/topics/eval-split-discipline.md` |
| Contention-aware Blackwell→T4 speed estimation | `~/draft/topics/t4-roofline-estimation.md` |
| Decode weight & beam-pruning tuning (`tunelib`) | `~/draft/topics/decode-hyperparam-tuning.md` |
| Multi-GPU single-host Blackwell FSDP2 / 8-bit AdamW / Muon | `~/draft/topics/multi-gpu-large-model-runs.md` |
| Corpus catalogs & teacher/eval-aware filtering | `~/draft/topics/training-corpora.md`; `~/draft/topics/data-filtering-teacher-eval-aware.md` |
| Exact shared-prefix KV reuse | `~/draft/decodelib.py` (`split_common_prefix`, `prefill_prefix`, `prepare_batch`) |
| Direct SM120/SM89 bulk LLM inference engine | `~/draft/research/mt/gemma4_bulk_engine.py` |
| ASR technique status & evidence | `~/draft/research/speech-recognition/topics/asr-techniques.md` |
| Mixed-policy / async RL & post-training survey | `~/agents/topics/mixed-policy-rl.md`; `~/agents/surveys/rl-post-training/survey.md` |
| Outlier-free pretraining & static-INT8 quantization survey | `~/agents/surveys/quantization-outlier-suppression/survey.md`; `~/agents/fields/quantization-and-activation-outliers.md` |
