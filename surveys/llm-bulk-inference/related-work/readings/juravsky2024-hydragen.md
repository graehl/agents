**Source:** *Hydragen: High-Throughput LLM Inference with Shared Prefixes* — [PDF](https://arxiv.org/pdf/2402.05099v2) · [arXiv](https://arxiv.org/abs/2402.05099v2)

## 2026-12-08 — 4-neon-high (purpose: eliminating redundant shared-prefix KV reads in bulk MT; read: abstract, Sec 1, Sec 3)

- **Claims & mechanism:** Decomposes exact attention into (1) shared-prefix attention and (2) unique-suffix attention, merged via exact online log-sum-exp (`extract/juravsky2024-hydragen/html/2402.05099v2.md:L67-L111`). By batching decode queries across all \(B\) sequences against the shared prefix KV (`L68-L72`, `L113`), it converts memory-bandwidth-bound per-sequence GEMVs into a single Tensor-Core GEMM that reads prefix KV **once** instead of \(B\) times.
- **Meaning for our MT teacher:** In canonical MT teaching batches grouped by direction, **68–72 of ~156 tokens (45%)** are an identical shared prefix. Exact Hydragen decomposition in our custom SM120 bulk engine eliminates ~45% of KV storage AND ~45% of KV decode memory traffic with mathematically zero quality degradation.
- **Not shown:** At short prefix lengths (`P=70` vs paper's `P=1k–16k`), the kernel launch and online-softmax merge overhead must stay tiny (a single fused Triton/FlashInfer merge or two fast SDPA/GEMM calls) so the 45% bandwidth savings isn't eaten by launch overhead.
- **Leads:** `ye2025-flashinfer` (Cascade Inference SMEM-accelerated implementation).
