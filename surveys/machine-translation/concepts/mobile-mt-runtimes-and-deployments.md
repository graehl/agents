# Mobile & On-Device MT Runtimes and Deployment Tradeoffs

> Grounded open-source engineering case study of [`Ngoroth/offline-translator-android`](https://github.com/Ngoroth/offline-translator-android) (`v1.0.0`, released 2026-12-30, Apache-2.0) alongside our `MADLAD-400` ONNX/LiteRT mobile stack and the `Hy-MT` lineage.

## 1. Case Study: `Ngoroth/offline-translator-android` (`v1.0.0`)

An Apache-2.0 Android 14+ (`arm64-v8a`, `x86_64`) offline speech + text translator (Conversation, silent incremental Listening, Text) shipping **two user-selectable on-device MT backends** (plus Telegram's Rust `TinyASR` + `TinyLID` + Silero VAD 6.2.2 for speech; note `TinyASR` is **GPL-3.0-or-later**):

| Axis | `engine-tencent` (`Hy-MT3-1.8B`) | `engine-mozilla` (Mozilla Translations / Bergamot-Marian) | Our `MADLAD-400` Mobile Stack (`lw-sherpa-onnx`) |
|---|---|---|---|
| **Model & Quant** | `tencent/Hy-MT3-1.8B-GGUF` `Q4_K_M` (`1.35 GB`, Apache-2.0; rev `4c4370b3`) | Per-pair Marian `int8shiftAll` + lexical shortlist (`~36–40 MB`/direction, MPL-2.0 + LGPL-2.1 ssplit data) | `MADLAD M69` `W8A32` ONNX (`~2.6 GB`) + `cross_ffn` 2-tok draft head, or Pixel 11 LiteRT TPU chunks |
| **Coverage** | 72 languages (direct, single weight file) | 51 languages (EN-direct; non-EN via 2-hop EN pivot) | 69 languages (direct, single weight file) |
| **Runtime & ISA** | CPU-only `llama.cpp` v1.0.0 (`b1b770d9`), `n_gpu_layers=0`, `flash_attn=DISABLED`; dual `.so` dispatch (`armv8-a+dotprod+fp16+i8mm` / `AVX2+F16C+FMA`), **no SME2/NPU** | Maintained Mozilla `translations` (`8eada038`) Marian/Bergamot static C++ closure with **Ruy** (ARM) / **intgemm** (x86_64), 4 sentence workers, 4 eager graph replicas | ORT 1.32.0 CPU (`DQMM` encoder + `MatMulNBits` `al4` decoder + shared-SME2 patch) or LiteRT Tensor G6 NPU (`2.04×` vs CPU) + SME2 output proj (`2.03×`) |
| **Target RAM** | `>= 8 GiB` phone (`~1.40 GiB` PSS on `Hy-MT2-1.8B`) | `568 MiB` (direct) – `882 MiB` (2-hop pivot) PSS with 4 eager replicas | `~2.6–3.0 GiB` W8A32 CPU; smaller with enc-heavy pruning / LiteRT |
| **Constraints** | Hardcoded plain prompt only (no terminology, style, or multi-turn context) | Plain sentence translation only (no terminology/style) | Inline terminology (`Option A`), decoder style conditioning, target-lang conditioning |
| **Threading** | 4T default, throttled to 2T when overlapping Listening ASR | 4 sentence workers (`BlockingService`, serialized JNI mutex) | 4T encoder + 4T/1T decoder tuning + draft head |

## 2. Empirical Mobile Engine Comparisons (from `Ngoroth` `docs/testing/`)

> **Evidence boundary:** Both comparison runs (`2026-11-14` and `2026-11-15`) executed **CPU-only on an x86_64 Android SDK 37 emulator** (4 logical CPUs, 16-KiB pages, 8 GiB RAM) — **not ARM phones**. Raw `.cache` artifacts were deleted on 2026-11-16, and the 4-way run evaluated `Hy-MT2-1.8B` (before the v0.3.0/v1.0.0 upgrade to `Hy-MT3-1.8B`). Treat ratios as directional CPU-architecture evidence, not ARM/Pixel-11 performance proof.

### A. Four-way engine screen (`fourway-20261115-main-v1`, 10 dirs, 44 tourist/ASRLIKE cases, 528 calls)

| Engine (all CPU 4T, x86_64 emulator) | Payload | Warm P50 Speed vs. `Hy-MT2` (CLEAN / ASRLIKE) | Highest Sampled PSS | Cold Load + 1st Call | Blinded Serious Flags CLEAN (`/20`) | Blinded Serious Flags ASRLIKE (`/20`) |
|---|---:|---|---:|---:|---:|---:|
| **Mozilla Bergamot/Marian** (8 packs, EN-pivot) | ~325 MB (8 dirs) | **169.2× / 180.7×** (`15–28 ms` direct, `39–62 ms` pivot) | 882 MiB | `342–397 ms` | 5 | 8 |
| **`Hy-MT2-1.8B Q4_K_M`** (`llama.cpp`) | 1.13 GB | `1.00×` (`2.9–5.7 s`) | 1,398 MiB | `6.05–7.35 s` | 4 | 7 |
| **`Index-Translate-2B Q4_K_M`** (`llama.cpp`) | 1.31 GB | `0.95× / 0.99×` (`2.9–5.6 s`) | 1,362 MiB | unmeasured (ADB err) | **3** | **3** |
| **Stock `MADLAD-400-3B Q4_K_M`** (`llama.cpp`, 32+32L, no draft) | 1.86 GB | `0.67× / 0.78×` (`2.3–9.2 s`) | 2,124 MiB | `10.0–10.2 s` | 4 | 5 |

### B. Small-model speed screen (`emulator-20261114-main`, 10 dirs, 56 tourist cases, 504 calls)

| Engine (CPU 4T, x86_64 emulator) | Payload | RU↔EN Warm P50 | Highest PSS | Blinded MAJOR + CRITICAL (`/56`) |
|---|---:|---:|---:|---:|
| **Mozilla Bergamot/Marian** (`int8shiftAll` + shortlist) | 72 MB (`RU↔EN`) / 325 MB (8 dirs) | **20 ms** (`56–60×` faster than NLLB) | 362–886 MiB | **10** (`9` maj + `1` crit) |
| **`NLLB-200-distilled-600M`** (`CTranslate2` INT8, CC-BY-NC) | 657 MB | `852–1,053 ms` | 1,003 MiB | 27 (`23` + `4`) |
| **`NiuTrans/LMT-60-0.6B Q4_K_M`** (Apache-2.0) | 484 MB | `1,610–1,735 ms` *(3 EN→RU warmups hit 256-tok cap)* | 970 MiB | 25 (`23` + `2`) |

### Key Takeaways for Our MT Architecture & Deployment Decisions

1. **Why compact bilingual/lexical-shortlist Marian (`Bergamot`) is ~170× faster than 1.8B decoder-only LLMs — and where it breaks:**
   - Dedicated tiny encoder–decoder models with **lexical shortlists** + `int8shiftAll` (Ruy/intgemm) run in `15–60 ms` on CPU (vs. `3–6 s` for 1.8B Q4 LLMs). Even so, 4 eager graph replicas still consume `362–886 MiB` PSS, EN-pivoting compounds errors (`80 yuan → $80`), and small bilingual models show higher serious-error rates on unpunctuated ASRLIKE input (`8/20`) and negation/date reversals (`not until Dec 6 → не раньше 6 декабря`).
2. **Stock unoptimized `MADLAD-3B` in `llama.cpp` loses on mobile latency/RAM, confirming our exact optimization bets:**
   - Unmodified 32+32L `MADLAD-400-3B` was `0.67–0.78×` the speed of `Hy-MT2-1.8B` at `2.12 GiB` PSS — yet notably **beat both `Hy-MT2-1.8B` (`5` vs `7`) and Mozilla (`5` vs `8`) on ASRLIKE serious-error flags** even without our CPT or noise training!
   - Combining **asymmetric shallow-decoder pruning + 2-token `cross_ffn` speculative draft head + Pixel 11 LiteRT TPU (`2.04×`) / SME2 output projection (`2.03×`)** directly closes the stock MADLAD latency gap while keeping encoder–decoder robustness and adding inline terminology + style conditioning (absent from `Ngoroth`'s `Hy-MT3` wrapper).
3. **High-value runtime patterns worth borrowing from `Ngoroth/engine-tencent` (`tencent_runtime.cpp`):**
   - **Zero-copy 2-slot instruction-prefix KV cache (`kv_unified` + `llama_memory_seq_cp`):** Caches the tokenized prompt prefix for both active conversation directions, verifying no BPE merge across the instruction/source boundary before caching, and clears request KV cells cleanly in an RAII destructor.
   - **Strict UTF-8-prefix-constrained greedy decoding (`detail::Utf8Prefix`):** Filters logits on-the-fly so partial multi-byte UTF-8 sequences cannot produce invalid scalars or emit EOS (`120020`) mid-character, enabling safe streaming updates without replacement characters.
   - **Runtime dual-`.so` ISA dispatch (`tencent_cpu_features.cpp`) + fail-closed JNI contracts:** Ships baseline + `dotprod+fp16+i8mm` `.so` probed via `getauxval`, validates exact GGUF metadata/template/vocab IDs at load time, throttles MT threads (`4T → 2T`) when overlapping streaming ASR, and checks 16-KiB ELF alignment in CI.
4. **Candidate comparator to watch:** `Index-Translate-2B` (`Q4_K_M`, `1.31 GB`) tied `Hy-MT2-1.8B` on speed/RAM and had the fewest blinded serious flags (`3/20` clean, `3/20` ASRLIKE — though still committing a critical sesame→peanut allergen error). Worth tracking alongside `Hy-MT3-1.8B` in `AIP-2948` / future mobile evaluations.
