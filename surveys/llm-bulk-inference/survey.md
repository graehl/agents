# Field Survey: High-Throughput Single-GPU LLM Bulk Inference (2023–2026)

- **Mode:** `grounded` (`15/16` primary sources fetched and verified via `related-work`; `1/16` metadata-verified only: `zhou2026-oscar` lacks arXiv HTML)
- **Coverage cutoff:** 2026-12-08 (`Contributing-model: 4-neon-high`)
- **Anchor set:** `vLLM` (2023), `SGLang` (2024), `Hydragen` (2024), `KIVI` (2024), `KVQuant` (2024), `YOCO` (2024), `FlashInfer` (2025), `MagicDec` (2025), `EAGLE-3` (2025), `MHA2MLA` (2025), `TransMLA` (2025), `TurboQuant` (2025), `NVFP4` (2025), `DFlash` (2026), `DSpark` (2026)
- **DBs queried:** OpenAlex (title search + forward citation snowballing by recency and citation count), arXiv API, HuggingFace Hub API, web search for Blackwell SM120 / Gemma 4 31B serving benchmarks.
- **Target decision:** Maximizing bulk offline MT teacher throughput (`google/gemma-4-31B-it` at FP8-equivalent or better translation quality) on a single 96 GB Blackwell GPU (`RTX PRO 6000`, SM120) and 48 GB L40S (SM89).
- **MoE companion note:** First-principles MoE roofline, HBM KV-occupancy coupling, and active-\(k\) vs. total-\(E\) trade-offs live in [`topics/moe-inference-dynamics.md`](topics/moe-inference-dynamics.md).

---

## 1. Serving Software Landscape & Claimed Throughput (Blackwell SM120 & Hopper/Ada)

| Engine | Core strengths | Quantization on SM120 (RTX PRO 6000) | Shared-prefix handling | Speculative decoding | Claimed / reported throughput regime (30B-class) | Trust grade |
|---|---|---|---|---|---|---|
| **vLLM (V1, v0.19–v0.34)** | Broadest model/quant ecosystem; PagedAttention (`kwon2023-vllm`), CUDA graphs, native `TurboQuant` & `NVFP4` KV cache dtypes, `language_model_only` vision stripping | Online FP8, pre-quantized FP8 (`block`/`dynamic`), `modelopt_fp4` NVFP4 (CUTLASS/FlashInfer; watch for Marlin W4A16 fallback!), `compressed-tensors` QAT W4A16 | Block-hash automatic prefix caching (saves prefill + KV *storage*; Cascade attention opt-in via FlashInfer) | EAGLE-3, MTP/assistant, N-gram, draft model | Local measured baseline (`distill-v2`, online FP8, BF16 KV, `max_model_len=2048`): **1,410–2,417 out tok/s** on Gemma-4-31B-IT; community B=1 FP8 32B: 70–90 tok/s; Gemma-4-31B NVFP4+FP8 KV on B200 C=192: ~1,097 out tok/s (long agentic context) | `reproduced` (local `distill-v2`); `benchmark-reported` (B200) |
| **SGLang (v0.5.11+)** | RadixAttention (`zheng2024-sglang`), zero-overhead CPU scheduler, native `FROZEN_KV_MTP` for `google/gemma-4-31B-it-assistant`, Spec V2 (`DFlash` integration) | FP8, NVFP4 via FlashInfer/CUTLASS | Automatic radix-tree prefix reuse across multi-turn / shared-system-prompt workloads | EAGLE-3, `FROZEN_KV_MTP` (+80% claimed on Gemma 4 31B), `DFlash` Spec V2 | Matches or beats vLLM when prefix reuse >80%; strong with Spec V2 / MTP | `benchmark-reported` |
| **TensorRT-LLM (PyTorch backend / `trtllm-serve`)** | Lowest TTFT/ITL and +15–25% dense raw throughput vs stock vLLM on NVIDIA silicon via ModelOpt + CUTLASS SM120 kernels | First-class ModelOpt NVFP4 (`nvidia/Gemma-4-31B-IT-NVFP4`) and FP8 | Paged KV + prefix caching | EAGLE-3, MTP/assistant | Top raw dense throughput on NVIDIA Blackwell (`InferenceMAX`); PyTorch backend avoids rigid C++ engine build conflicts with Gemma 4's heterogeneous head dims (256/512) | `benchmark-reported` |
| **Custom bulk engine (PyTorch + FlashInfer/CUTLASS/Triton)** | Zero continuous-batching scheduler overhead, static length-sorted / direction-grouped batches, exact Hydragen/Cascade shared-prefix GEMM, FP8/NVFP4 `lm_head` or direction-active vocab, fused QK-norm+RoPE+KV-quant | Full control over mixed precision (e.g., NVFP4 MLP + FP8 attn + FP8 `lm_head` + 4-bit KV) | Native 2-stage Hydragen/Cascade shared-prefix GEMM (reads prefix KV once per batch!) | Easy integration of static-batch MTP / EAGLE-3 / DFlash / MADLAD draft | Roofline on RTX PRO 6000 Blackwell for Gemma-4-31B: **~5.5–7.0k out tok/s (FP8)**, **~9.5–12k out tok/s (NVFP4)** | `untried` (target of our Phase 2 build) |

---

## 2. Five Core Technical Axes

### 2.1 Shared-Prefix Attention & KV Bandwidth (`ye2025-flashinfer`, `juravsky2024-hydragen`, `zheng2024-sglang`)
- **The hidden trap of standard prefix caching:** PagedAttention (`kwon2023-vllm`) and RadixAttention (`zheng2024-sglang`) deduplicate shared-prefix KV *storage* and skip redundant *prefill*, yet naive paged decode still streams the shared prefix KV blocks from HBM/GDDR **\(B\) separate times** per decode step (`juravsky2024-hydragen`, `extract/juravsky2024-hydragen/html/2402.05099v2.md:L59-L72`).
- **Exact solution (Hydragen / FlashInfer Cascade):** Decompose attention into shared-prefix attention and unique-suffix attention, compute the shared-prefix pass by **batching queries across all \(B\) sequences into a Tensor-Core GEMM** (reading prefix KV **once**), and merge via exact online log-sum-exp (`juravsky2024-hydragen:L67-L113`; `ye2025-flashinfer`, `extract/ye2025-flashinfer/html/2501.01005v2.md:L142-L174`).
- **Relevance to Gemma 4 31B MT:** In canonical MT teaching prompts, **68–72 of ~156 total tokens (45%)** are an identical per-direction prefix, and Gemma 4 31B's 50 sliding-window layers carry **409,600 KV elements/token** (90.9% of total 450,560 elem/tok = 901 KB/tok BF16!). Exact Hydragen/Cascade decomposition removes ~45% of KV decode bandwidth and storage with zero quality loss.

### 2.2 Precision & Quantization on Blackwell SM120 (`nvidia2025-nvfp4`)
- **NVFP4 (`nvidia2025-nvfp4`, `extract/nvidia2025-nvfp4/html/2509.25149v2.md:L43-L166`):** Microscaling E2M1 with 16-element blocks, per-block E4M3 FP8 scale factors, and global FP32 scale, accelerated natively by Blackwell 5th-gen Tensor Cores (~2× FP8 compute, ~0.5× FP8 bytes).
- **Published Gemma 4 31B checkpoints (all ungated on HF):**
  - `nvidia/Gemma-4-31B-IT-NVFP4` (ModelOpt 0.37.0): NVFP4 W4A4 on MLPs (67.8% of linear FLOPs), high-precision `self_attn` and `lm_head`, FP8 KV calibration; NVIDIA reports **−0.25% GPQA Diamond delta** (75.71% → 75.46%).
  - `RedHatAI/gemma-4-31B-it-FP8-block` (`128×128` weight blocks + `128`-group dynamic activations) and `RedHatAI/gemma-4-31B-it-FP8-dynamic` (per-channel weights + per-token activations).
  - `google/gemma-4-31B-it-qat-w4a16-ct`: Google's own QAT symmetric INT4 (`group_size=32`, Marlin W4A16 — particularly valuable on L40S 48 GB which lacks native FP4 Tensor Cores!).
- **Disconfirming caution for multilingual MT:** Low-resource scripts (Sinhala, Lao) have high subword fertility and can degrade under naive 4-bit RTN quantization (as we proved on MADLAD-400 in `~/draft/research/mt/papers/madlad-400-generalist-mt/`). Every quant candidate must pass our **MetricX-24 + chrF++ paired bootstrap gate** on `quality-6dir`.

### 2.3 Training-Free / Calibration-Only Inexact KV Compression (`liu2024-kivi`, `hooper2024-kvquant`, `zandieh2025-turboquant`)
- **FP8 KV (`E4M3`):** 2× KV capacity & bandwidth reduction; standard low-risk default on Hopper/Blackwell.
- **KIVI (`liu2024-kivi`):** Tuning-free asymmetric 2-bit KV (per-channel keys, per-token values), raising max batch size ~4× and end-to-end throughput 2.35–3.47×.
- **KVQuant (`hooper2024-kvquant`):** Pre-RoPE key quantization + non-uniform sensitivity-aware 3-bit types + dense-and-sparse outlier isolation (<0.1 ppl drop, ~1.7× kernel speedup).
- **TurboQuant (`zandieh2025-turboquant`, `extract/zandieh2025-turboquant/html/2504.19874v1.md:L87-L119`):** Random orthogonal rotation + Beta-optimal Lloyd-Max scalar quantization + 1-bit QJL unbiased inner-product residual. Provably within \(2.7\times\) of Shannon's lower bound; already shipped in our vLLM 0.34.0 (`turboquant_k8v4`, `turboquant_4bit_nc`, `turboquant_k3v4_nc`, `nvfp4`).
- **OSCAR (`zhou2026-oscar`, metadata-verified):** Offline spectral covariance-aware rotation for 2-bit KV quantization (calibrated, no finetuning).

### 2.4 Speculative Decoding in Bulk / High-Batch Regimes (`li2025-eagle3`, `sadhukhan2025-magicdec`, `chen2026-dflash`, `cheng2026-dspark`)
- **Critical roofline distinction (latency vs. bulk throughput):** At low batch sizes, speculative decoding wins by turning memory-bound weight reads into parallel compute. At high batch sizes where dense GEMMs approach compute saturation (\(B \gtrsim 300\text{–}600\)), naive speculative decoding can **hurt** throughput if wasted rejected tokens burn linear Tensor-Core FLOPs.
- **When speculative decoding STILL wins at high batch (`sadhukhan2025-magicdec`, `extract/sadhukhan2025-magicdec/html/2408.11049v5.md:L45-L81`):** When **KV-cache read bandwidth** (or weight bandwidth under a KV-capacity-capped batch size!) bottlenecks decode, verifying \(K+1\) tokens reads each sequence's past KV cache **once** across \(K+1\) queries, raising bulk throughput!
- **2025–2026 frontier drafters:**
  - **EAGLE-3 (`li2025-eagle3`, `extract/li2025-eagle3/html/2503.01840v3.md:L67-L71`):** Fuses multi-layer target features + training-time test; 1.4× over EAGLE-2 at B=1. Official checkpoint exists for Gemma 4 31B: `RedHatAI/gemma-4-31B-it-speculator.eagle3` (greedy, 3 spec tokens). Autoregressive drafting (sequential passes) limits high-batch scaling.
  - **MTP / Assistant (`google/gemma-4-31B-it-assistant`):** Google's official companion MTP drafter; SGLang's `FROZEN_KV_MTP` claims >80% generation efficiency boost.
  - **DFlash (`chen2026-dflash`, `extract/chen2026-dflash/html/2602.06036v2.md:L87-L157`):** Parallel **block diffusion** drafter conditioned via persistent KV injection of target context features — generates an entire draft block in **one forward pass**, breaking EAGLE-3's sequential draft ceiling.
  - **DSpark (`cheng2026-dspark`, `extract/cheng2026-dspark/html/2607.05147v1.md:L98-L163`):** DeepSeek-AI + PKU (Jul 2026) — adds semi-autoregressive refinement and **confidence-scheduled verification** on top of DFlash so target compute is spent only on draft tokens with positive expected acceptance, directly solving the high-batch wasted-FLOPs problem!

### 2.5 Architectural KV Changes Requiring Finetuning (`sun2024-yoco`, `ji2025-mha2mla`, `meng2025-transmla`)
- **MHA2MLA (`ji2025-mha2mla:L653-L663`) & TransMLA (`meng2025-transmla:L41,L159-L245`):** Convert pretrained GQA/MHA models to Multi-Head Latent Attention using SVD/RoRoPE alignment + lightweight fine-tuning (68.75–87.5% KV reduction, with larger models losing less quality).
- **YOCO (`sun2024-yoco`) & Cross-Layer KV Sharing (Gemma 4 E2B/E4B's own `num_kv_shared_layers`):** Share KV across decoder depth layers so KV scales sub-linearly with depth.
- See our concrete triage sketch for Gemma 4 31B-IT: `~/draft/research/mt/gaps/sketches/gemma4-31b-kv-arch-speedups.md`.
