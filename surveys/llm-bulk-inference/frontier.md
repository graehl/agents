# Frontier Map: High-Throughput Single-GPU LLM Bulk Inference

Companion to `survey.md`. Tracks provisional claims, voids, falsification checks, and capstone candidates for bulk Gemma 4 31B-IT MT teaching on Blackwell 96 GB / L40S 48 GB.

## Provisional Claim Inbox

1. **NVIDIA NVFP4 preserves multilingual MT teacher quality on Gemma 4 31B-IT**
   - *Claim:* `nvidia/Gemma-4-31B-IT-NVFP4` (NVFP4 MLP + high-precision attn/lm_head + FP8 KV) keeps GPQA Diamond within −0.25% of BF16.
   - *Missing evidence:* Zero published multilingual MT (MetricX-24 / chrF++ on low-resource Brahmic/CJK/European scripts) measurements; no SM120 (RTX PRO 6000) vs B200 throughput verification confirming native W4A4 vs Marlin fallback in vLLM 0.34.
   - *Cheapest check:* Run `bench_bulk_mt.py` on `quality-6dir` (N=1,200) and score MetricX-24 + chrF++ paired bootstrap vs BF16 (in progress on `mt-bw-bench`).
   - *Revisit:* After `mt-bw-bench` baseline sweep completes (2026-12-08).

2. **TurboQuant 4-bit / 3-bit KV cache (`turboquant_4bit_nc`, `turboquant_k8v4`) accelerates short-context bulk MT on SM120**
   - *Claim:* Up to 5–6× KV compression and 8× attention speedup on H100 (`zandieh2025-turboquant`).
   - *Confound:* Attention speedup claims are dominated by long contexts (4k–128k). At MT sequence lengths (\(L \approx 156\)), TurboQuant's rotation/dequant kernel overhead may offset KV bandwidth savings UNLESS the 2–4× KV capacity gain unlocks much higher batch size \(B\) (e.g., 512→1024 on 96 GB or 180→512 on 48 GB L40S).
   - *Cheapest check:* Paired A/B in vLLM 0.34 (`auto` vs `fp8` vs `turboquant_k8v4` vs `turboquant_4bit_nc` vs `nvfp4`) on `quality-6dir` + `bulk-4k`.

3. **EAGLE-3 / MTP assistant improves *bulk* throughput (not just B=1 latency) on Gemma 4 31B-IT**
   - *Claim:* `RedHatAI/gemma-4-31B-it-speculator.eagle3` (~1.5–1.7× speedup) and `google/gemma-4-31B-it-assistant` (+80% in SGLang `FROZEN_KV_MTP`).
   - *Confound:* At saturated batch sizes (\(B \ge 512\)) on short MT sequences, dense GEMMs may already be compute-bound, causing speculative rejection FLOPs to reduce net `sent/s`.
   - *Cheapest check:* Measure `vllm` with and without `eagle3` / `assistant` on `bulk-4k` at optimal concurrency.

## Void Map (Gemma 4 31B-IT Bulk MT on Single 96 GB Blackwell SM120)

Axes: **Bottleneck eliminated** × **Mechanism** × **Training cost**

| Cell | Status | Notes / Evidence |
|---|---|---|
| Weight bandwidth/compute × Native SM120 NVFP4 + FP8 attn | `in-progress` | `nvidia/Gemma-4-31B-IT-NVFP4` exists; unmeasured on multilingual MT + SM120 |
| Prefix KV bandwidth (45% of MT tokens) × Exact Hydragen/Cascade GEMM in static bulk engine | `untried` (`void`) | FlashInfer Cascade exists, but vLLM default PagedAttention for Gemma 4's heterogeneous head dims (256/512) doesn't specialize for single-direction fixed-prefix bulk MT batches |
| `lm_head` (262k vocab = 2.82 GB BF16) × FP8 `lm_head` + exact direction-active output vocabulary | `untried` (`void`) | All public Gemma 4 FP8/NVFP4 checkpoints exclude `lm_head` (leaving it BF16 over all 262k tokens every step); for single-direction MT (e.g. `en-si`), active target tokens are <15% of 262k! |
| Oversized sliding KV (50 layers × 16 KV heads × 256 dim = 91% of KV) × TransMLA / KV-head pruning / cross-layer KV sharing | `untried` (`void`, needs finetuning) | Gemma 4 E2B/E4B uses `num_kv_shared_layers`, but 31B has `0`; sketched for triage in `~/draft/research/mt/gaps/sketches/gemma4-31b-kv-arch-speedups.md` |
| Task-specific MT drafter (our 2.67B MADLAD generalist or E2B/DFlash) → Gemma 4 31B verifier | `untried` (`void`) | MADLAD-400 all40 is ~2.10 MetricX-24 (near 31B teacher!) and decodes at ~500–1,000+ sent/s, though tokenizer mismatch (125k SP vs 262k Gemma-4) requires cross-tokenizer alignment or a lightweight Gemma-4-vocab DFlash/EAGLE-3 MT-finetuned drafter |

**Prior-art-checked:** Web search + HF API + OpenAlex forward snowball on `"Gemma 4 31B" NVFP4 FP8 throughput`, `"FlashInfer Cascade" Gemma 4`, `"TransMLA" Gemma`, `"DFlash" MT translation` (2026-12-08). No prior work benchmarks or exploits exact shared-prefix Hydragen + FP8/pruned `lm_head` + mixed NVFP4/FP8 for Gemma 4 31B bulk MT on SM120.

## Capstone Ranking (for Immediate Action)

1. **Custom SM120 Bulk MT Engine (NVFP4/FP8 weights + FP8/4-bit KV + Exact Hydragen shared-prefix GEMM + FP8 `lm_head` + zero-overhead static/in-flight bulk loop):**
   - *Impact:* Directly targets all three bottlenecks (weights, 901 KB/tok sliding KV, 262k `lm_head`) without retraining the teacher.
   - *Tractability:* High — buildable directly on PyTorch + Triton/CUTLASS/FlashInfer on our live RTX PRO 6000 Blackwell worker.
   - *Novelty-confidence:* High for Gemma 4 31B bulk MT.
2. **MT-Domain Finetuned DFlash / EAGLE-3 Drafter (or Confidence-Scheduled DSpark):**
   - *Impact:* High on 48 GB L40S and medium-batch Blackwell; moderate on already-compute-bound massive-batch Blackwell.
   - *Tractability:* Moderate (needs 1–2 GPU-days of teacher-trace distillation on MT data).
3. **Sliding-Layer KV Architecture Compression (Cross-Layer KV Sharing or TransMLA on the 50 sliding layers):**
   - *Impact:* 4–6× KV reduction (eliminating the KV wall permanently on both 48 GB and 96 GB GPUs).
   - *Tractability:* Medium-hard (needs teacher-preserving distillation + strict MetricX-24 parity check).
