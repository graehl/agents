# Pixel 11+ Model Building, Quantization, and On-Device Optimization

> Verified model-building variants, quantization/QAT treatments, and CPU/TPU runtime practices for deploying ASR, encoder, and MT models on Pixel 11+ (ARMv9.3-A with `i8mm` and shared 512-bit `SME2`, plus on-device NPU/LiteRT).

Topic: `pixel11-deployment`
Governs: building, exporting, quantizing, fine-tuning, or optimizing CPU or TPU inference models and runtimes deployed on Pixel 11+ (ARMv9.3-A / SME2 / LiteRT NPU)

Read this before changing model export, quantization, QAT/calibration recipes, or on-device inference code (for example ONNX Runtime / `sherpa-onnx` / LiteRT) targeting Pixel 11 or newer ARMv9.3-A phones. Everything below reflects **tried and verified** outcomes; speculative ideas stay in project sketches rather than here.

## Hardware Mental Model (Pixel 11 CPU)

Pixel 11 (`cubs`, Tensor G6) runs 7 ARMv9.3-A cores — 1× C1-Ultra (4.11 GHz), 4× C1-Pro (3.38 GHz), and 2× C1-Pro (2.65 GHz) — all advertising `asimddp`, `i8mm`, `bf16`, `sve2`, `svei8mm`, `svebf16`, and `sme2` (`smei8i32`, `smeb16f32`, `smef32f32`).

- **Single shared 512-bit `SME2` engine:** Measured peak GEMM throughput is flat across 1 to 7 threads (`~1,862 GOPS` INT8 `smopa`, `~931 GFLOPS` BF16 `bfmopa`, `~465 GFLOPS` FP32 `fmopa`). Adding CPU threads does not multiply `SME2` FLOPs; it only accelerates non-SME work (activations, LayerNorm/RMSNorm, attention, LHS quantization/packing) while contending for the single SME unit.
- **LPDDR5X memory ceiling:** Sustained multi-threaded streaming read is `~39.2 GB/s`. Approximate SME2 ridge points are `~47.5 ops/B` (INT8), `~23.8 ops/B` (BF16), and `~11.9 ops/B` (FP32).
  - **Encoders / prefill (\(M \ge 32\)):** Compute-bound or transitional; `SME2` `smopa` / `bfmopa` dominates.
  - **Autoregressive decoders / small recurrent LMs (\(M = 1\)):** Strictly memory-bandwidth-bound or dispatch-overhead-bound; SME2 matrix tiles underutilize and thread-pool/packing overhead dominates small layers.

## Tried & Successful CPU Variants (ONNX Runtime \(\ge\) 1.32 + KleidiAI)

Upgrade Android `arm64-v8a` runtimes to **ONNX Runtime \(\ge\) 1.32.0** (prebuilt releases already ship Arm KleidiAI `i8mm` + `SME2` with runtime `AT_HWCAP`/`AT_HWCAP2` dispatch, keeping one backward-compatible `arm64-v8a` binary for older phones). Compared to ORT 1.28.2, ORT 1.32.0 fixes BF16 fastmath accuracy bugs, cuts steady RSS by 210–915 MiB on encoders, accelerates dynamic INT8 GEMMs by 1.6–1.7×, and adds 4-bit `M=1` `SME2` dot-product kernels (`+2.73×`).

| Workload regime | Winning format / graph | Winning runtime settings | Verified outcome |
|---|---|---|---|
| **ASR & MT encoders (INT8-tolerant)** | Signed `QInt8` per-channel weights fused directly into `com.microsoft::DynamicQuantizeMatMul` (`DQMM`) | ORT \(\ge\) 1.32 CPU EP, KleidiAI ON, 4–5 threads, `intra_op.allow_spinning=1` | Dispatches KleidiAI `qai8dxp1vlx4 × qsi8cxp4vlx4` `SME2` `smopa`; eliminates 44–87% ORT CSE blocking; 1.69–2.44× faster than `MatMulNBits(bits=8, al4)` on MT encoders; −37–46% RAM |
| **FP32 ASR encoders (quant-sensitive)** | FP32 ONNX graph | ORT \(\ge\) 1.32 CPU EP, **opt-in** `mlas.enable_gemm_fastmath_arm64_bfloat16=1` **only after per-model parity verification** | Dispatches KleidiAI `bfmopa`; 1.19–1.41× faster on parity-verified encoders (Conformer/FastConformer/NeMo CTC/Transducer/Cohere encoder) |
| **Large \(M=1\) decoders (e.g. multi-B MT)** | `MatMulNBits(bits=8, accuracy_level=4)` | ORT \(\ge\) 1.32 CPU EP, 4 threads (`cpu6` + big cluster) | ~1.29× faster than `DQMM` at \(M=1\) (~60% of LPDDR5X ceiling), avoiding per-token LHS dynamic-quantize/pack tax |
| **Small \(M=1\) decoders & recurrent/GLA LMs** | FP32 or `DQMM` (per model parity) | `mlas.disable_kleidiai=1`, `num_threads=1` | 1.17–1.71× faster and up to 3.6× lower tail latency by removing KleidiAI packing and multi-thread sync overhead |
| **Shared-SME2 multi-thread encoder builds** | Same `DQMM` / FP32 graphs | Custom ORT patch serializing SME2 matmul (`SME_THREADS=1`) while keeping parallel LHS quant/pack (`PAR_LHS_PACK=1`) | Bit-exact outputs; +5–8% end-to-end speedup on 4T/5T encoders (+83% on synthetic 5T GEMMs) by eliminating SME lock contention |

### CPU Pitfalls Proven Harmful (Do Not Repeat)

- **Never enable `mlas.enable_gemm_fastmath_arm64_bfloat16=1` globally.** Live on-device verification showed Whisper collapses (`98.7%` WER vs `5.2%` baseline) under global BF16 fastmath, whereas parity-checked encoders gain 1.19–1.41× with unchanged WER. Gate BF16 fastmath strictly opt-in per verified architecture/session.
- **Never ship `QUInt8` (`DynamicQuantizeLinear` + unsigned `MatMulInteger`) for new ARMv9.3-A CPU models.** KleidiAI's `SME2` dynamic QGEMM requires signed `QInt8` per-channel weights (`qsi8cxp`) via fused `DynamicQuantizeMatMul`; unsigned weights miss the `SME2` fast path, and unfused `DynamicQuantizeLinear` + `MatMulInteger` triggers heavy ORT CSE/memory overhead.
- **Never enable ORT `XnnpackExecutionProvider` (`--use_xnnpack`) on Pixel 11.** Across ASR and MT encoders, ORT's XNNPACK EP ran 4.7–5.0× slower than CPU EP with KleidiAI `SME2`.
- **Keep `session.intra_op.allow_spinning=1`.** Disabling thread-pool spinning (`0`) regressed encoder latency by ~1.68× on Pixel 11.
- **Do not over-compile C++ wrappers with non-portable `-march=armv9.3-a` for distribution.** Non-ORT C++ (fbank, beam search, tokenization) is rarely the bottleneck once ORT hits `SME2`; keep standard `arm64-v8a` ABI compatibility and rely on runtime `AT_HWCAP`/`AT_HWCAP2` dispatch inside ORT/KleidiAI (or explicit multi-versioned kernels) so binaries still run on older ARMv8 phones.

## Tried & Successful NPU / TPU Variants (LiteRT Fixed-Graph Acceleration)

Fixed-graph mobile NPUs (such as LiteRT AOT-compiled NPUs) behave very differently from CPU: weight-only or dynamic-INT8 graphs that win on CPU \(M=1\) expand weights to float on every call and regress sharply against native `BF16`.

- **Prefer `BF16` over `FP16` as the float baseline.** Transformer FFN output projections (`wo` / `down_proj`) routinely exceed `FP16` max (`65,504`, reaching `>96,000` in deep layers), causing silent overflow in `FP16` while `BF16` preserves FP32 exponent range.
- **Zero-training full-transformer static `W8A8` via two exact offline transforms (proven on deep encoder–decoder MT):**
  1. **Offline Walsh-Hadamard residual rotation (\(H_d\)):** Fold RMSNorm/LayerNorm scale \(\gamma\) into downstream projections and rotate residual streams by normalized Kronecker Hadamard \(H_d\) (zero runtime ops; FP32 relative error \(\sim 10^{-6}\)). Cuts attention and FFN output peaks dramatically and eliminates static-INT8 attention quality loss.
  2. **Input-channel outlier split on FFN `wo` / `down_proj` (\(k = 16\text{–}32\) channels in BF16):** Rank `wo` input channels by \(\max |x_j| \cdot \max |W_{:,j}|\), offline-permute upstream `wi_0`/`wi_1` output rows and `wo` input columns so top-\(k\) channels sit contiguously at `[0..k-1]`, and lower to `torch.split` → static-INT8 bulk matmul + tiny BF16 branch (`0.2%–0.4%` of `wo`, zero gather/scatter), collapsing `wo` output peaks by over an order of magnitude.
  3. **Use native `minmax` calibration once outliers are tamed.** After \(H_d\) + input-channel split remove the outlier tail, native `minmax` calibration outperforms percentile clipping (`p99.99`), which unnecessarily clips true signal peaks.
- **FFN-only static `W8A8` for speech encoders (short fixed windows):** When full-transformer static quantization hits compiler/layout limits or attention sensitivity, quantizing FFN projections only with a small calibration set (~32 clips) reduces weight memory and short-window latency; verify longer windows separately because static-INT8 layout overhead can cross over against `BF16` at longer sequence lengths.
- **Graph & memory hygiene for fixed-shape NPU compiles:**
  - **Table-free computed relative position bias** avoids quadratic per-length table bloat and lets long audio windows fit cleanly in mobile RAM.
  - **Multi-length weight sharing** packs adjacent sequence-length signatures into one compiled file with a single weight copy; verify memory after adding larger buckets, since distant lengths can trigger a second weight copy.
  - **Blended overlapping mid-size windows** (e.g. 10 s windows) beat single very-long compiled graphs (e.g. 20 s) on latency at equal accuracy.
  - **Avoid `W8A16` and weight-only `INT8` on fixed-graph NPUs**, and note that 4-bit weights only lower on some NPU compilers when expressed as `1×1 CONV_2D` (check accuracy closely on speech models before adopting).

## Training, Calibration, and QAT Treatments That Support Pixel 11 Variants

Use the cheapest treatment that achieves parity on the **actual target on-device op**:

1. **Step 0 — Outlier anatomy before touching training.** Profile per-layer input and output maxima (`wi`, `wo`/`down_proj`, `q/k/v/o`) on a small calibration set (~32–72 real domain examples). Remember that single-layer relative error can mislead (e.g. 11% layer error with zero end-to-end MetricX loss, or 1–16 spiking `wo` *input* channels spraying across hundreds of *output* channels, falsifying output-channel splitting).
2. **Step 1 — Zero-training offline transforms + PTQ first.**
   - For **CPU `DQMM`:** Fuse signed per-channel `QInt8` weights directly to `DynamicQuantizeMatMul`; check end-to-end WER / MetricX on real device or exact `per_row` asymmetric activation simulation before spending QAT compute.
   - For **TPU static `W8A8`:** Try offline \(H_d\) residual rotation + `wo` top-\(k\) input-channel split + native `minmax` calibration first. On encoder–decoder MT, this reaches BF16 quality parity with zero retraining.
3. **Step 2 — Targeted QAT when PTQ loses accuracy (quant-sensitive ASR encoders or sub-8-bit `W4A8`):**
   - **Match the exact target arithmetic in fake-quant:**
     - CPU `DQMM` (`SME2`): dynamic **per-row** asymmetric INT8 activations (`qai8dxp`, ties-away-from-zero) × per-channel symmetric signed INT8 weights (`qsi8cxp`).
     - CPU `M=1` `MatMulNBits`: dynamic INT8 activations (`accuracy_level=4`) or FP32 activations (`accuracy_level=1`) × **per-group** (`block_size = 32/64/128`) symmetric signed INT8 weights.
     - CPU `BF16` fastmath: BF16-rounded inputs & weights with FP32 accumulation (STE) to screen/adapt fragile layers before enabling `bfmopa`.
     - TPU static `W8A8`: **asymmetric per-tensor** static INT8 input AND output activations × per-channel symmetric INT8 weights, optionally scoped to FFN layers or paired with `wo` top-\(k\) BF16 split channels (requantizing the bulk INT8 output before adding the BF16 branch).
   - **Freeze BatchNorm during QAT on Conformer / FastConformer models.** Keep `_BatchNorm` layers in `eval()` mode even when the training loop calls `model.train()` at epoch boundaries; unfrozen BN running stats drift under fake-quant noise and degrade ASR WER.
   - **Protect heavy-tailed `down_proj` / `wo` / `fc2` / `w2` layers:** Freeze their static activation scales to calibrated values during gradient QAT (or split top-\(k\) input channels into BF16) to avoid clipping-vs-rounding local minima.
   - **Stabilize QAT with QuEST trust-masked STE + online top-K self-distillation KD + zero weight decay:** Compute quantization and LSQ scale gradients in FP32 with log-parameterized positive scales, distill against frozen float teacher top-K + exact residual-tail logits, and keep `HadaSmooth` / Dual-Hadamard (folded offline at zero inference cost) on softmax heads when training from scratch or CPT.
   - **Never gate recipes on proxy metrics alone.** Verify every QAT/PTQ candidate on an end-to-end task metric (WER/CER/ER or MetricX-24 + chrF++) using the exact deployed format.

## Engineering & Measurement Hygiene for Pixel 11 Changes

- **Benchmark protocol:** Always record pre- and post-run `thermal_status` (`== 0`), skin/battery temperature, big/mid/little CPU cluster frequencies, warm-run median of \(\ge 3\) runs after warm-up, peak RSS (`wait4` `ru_maxrss` / `VmHWM`), and verify zero competing compute processes across **both** main (`u0_*`) and work (`u10_*`) Android profiles.
- **Android sandbox portability:** Never hardcode `/tmp` or `/data/local/tmp` in C++ unit tests or runtime helpers; honor `TMPDIR` (falling back to `/tmp`) so tests pass unmodified inside Android work-profile app sandboxes (`u10_*`). Avoid GoogleTest `CaptureStderr()` when it opens files under `/data/local/tmp`; capture stderr via POSIX `pipe()`/`dup2()` instead.
- **Keep CI/device disks flat:** Strip Android test binaries (`llvm-strip`) before syncing and prune stale artifacts under a single exclusive `flock` so on-device CI runs leave zero disk growth.
