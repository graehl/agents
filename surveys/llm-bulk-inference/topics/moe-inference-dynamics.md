# MoE inference dynamics

> First-principles roofline, HBM KV-occupancy coupling, batching, and pruning
> dynamics governing Mixture-of-Experts (MoE) decoding from interactive
> batch-1 latency to compute-bound bulk throughput.

Topic: `surveys/llm-bulk-inference/moe-inference-dynamics`

Reference notes for human recall (no `Governs:` route). Uses the RTX PRO 6000
Blackwell roofline from [`../GLOSSARY.md`](../GLOSSARY.md) (~500 / 1,000 /
2,000 TFLOPS in BF16 / FP8 / NVFP4 at ~1.7 TB/s GDDR7).

## 1. Compute ridge scales by \(E/k\)

For a dense GEMM of weight byte-width \(b\), arithmetic intensity at batch
size \(B\) is \(2B/b\) FLOP/byte. Because BF16, FP8, and NVFP4 scale compute
by \(1\times : 2\times : 4\times\) while scaling weight bytes by
\(1\times : 0.5\times : 0.25\times\), the compute ridge batch size is
**precision-invariant** at \(m_{\text{ridge}} \approx 294\) tokens on RTX PRO
6000 Blackwell.

In a routed MoE with \(E\) total experts and \(k\) active experts per token,
uniform routing assigns \(\lambda = Bk/E\) tokens per expert on average, so
saturating Tensor Cores requires an \(E/k\)-larger batch:

\[
B_{\text{ridge}}^{\text{MoE}} \approx \frac{E}{k} \cdot m_{\text{ridge}}.
\]

- Dense model: \(B_{\text{ridge}} \approx 294\) tokens.
- 128-expert, top-8 (e.g. Qwen3-30B-A3B, Gemma-4-26B-A4B):
  \(B_{\text{ridge}} \approx 16 \times 294 \approx 4{,}700\) tokens.
- 256-expert, top-8 (e.g. Qwen3.5-35B-A3B):
  \(B_{\text{ridge}} \approx 32 \times 294 \approx 9{,}400\) tokens.

Under uniform routing, the fraction of experts activated at least once in a
batch of size \(B\) is approximately \(1 - e^{-Bk/E}\):

- For \(E = 128, k = 8\): ~63% active at \(B = 16\) (\(\lambda = 1\)), ~98% at
  \(B = 64\) (\(\lambda = 4\)), and ~99.97% at \(B = 128\) (\(\lambda = 8\)).
- For \(E = 256, k = 8\): ~39% active at \(B = 16\) (\(\lambda = 0.5\)), ~86%
  at \(B = 64\), and ~98% at \(B = 128\).
- Real routing is skewed: cold experts fire slightly less often, while hot
  experts receive well above \(\lambda\) tokens.

## 2. HBM coupling: weights, KV occupancy, and the swap bottleneck

Everything in MoE serving couples through HBM capacity:

- Every gigabyte freed from resident weights (FP8/NVFP4 quantization, or
  pruning unused total experts \(E\)) or from KV-per-token (FP8/4-bit KV, MLA,
  or 3:1 linear-attention hybrids) expands HBM KV occupancy \(\to\) larger
  synchronous batch \(B_{\text{HBM}}\) \(\to\) higher tokens per expert
  \(m = B_{\text{HBM}} k / E\), moving MoE layers closer to compute
  saturation without swapping.
- Conversely, long contexts shrink \(B_{\text{HBM}}\) and push MoE layers back
  into the memory-bandwidth-bound regime.
- **KV prefetch hides latency, not bandwidth.** PCIe Gen5 (~50 GB/s) is
  \(32\times\text{–}160\times\) slower than GPU HBM (1.6–8 TB/s). On a
  48-layer GQA model (`4` KV heads, `d_h = 128` \(\implies\) 96 KB/tok BF16),
  an 8K-token sequence holds 768 MB of KV (384 MB FP8); streaming KV over PCIe
  once per decode step caps GPU throughput at ~65–130 tok/s total.
- **When KV hierarchy offloading works:** promote waiting sequences into HBM
  and keep them resident for `T = 50–200` consecutive decode steps (amortizing
  the PCIe transfer across `T` tokens), or work in regimes with tiny KV per
  sequence (short context, MLA, or linear-attention hybrid states). During
  those `T` steps, the simultaneously active per-layer batch remains bounded
  by \(B_{\text{HBM}}\).

## 3. Standard fused MoE batching vs. lazy (layer-first) queuing

- **Standard fused MoE (`grouped_gemm`)** already sorts and permutes all
  \(Bk\) token–expert pairs by exact router ID *within each layer* before
  loading weights, advancing every item in the batch synchronously.
- **Static sequence-level pre-sorting** rarely localizes experts across an
  entire output: routing is largely token-local and independent across
  30–48 layers.
- **Lazy / layer-first queuing** (buffering tiny hidden states—~4–8 KB/token—
  across a huge backlog \(N\) at layer \(\ell\) and firing an expert only once
  its queue reaches \(m \ge m_{\text{ridge}}\)) is a **lossless (`0%` error)**
  bulk throughput win when weights exceed GPU HBM (CPU/NVMe offload) or EP
  skew starves cold experts. When weights and KV already fit in HBM at high
  synchronous \(B\), continuous batching already keeps experts saturated.

## 4. Why low-batch accelerators fade in bulk

- **Speculative decoding (lossless, `0%` error):** Wins at low batch (and in
  the MagicDec KV-bandwidth-bound regime) by trading idle compute for weight
  or KV reads; fades toward `1×` at compute-bound bulk. On fine-grained MoEs,
  verifying \(\gamma + 1\) draft tokens in parallel triggers the *union* of
  their routed experts, pulling more expert weights from HBM at \(B = 1\) than
  on dense models.
- **Per-token channel selection (e.g., rotated ternary sketch + top-\(k\)):**
  Effective in interactive low-to-medium batches (`B = 1..16`, where each
  expert serves \(\lesssim 1\) token). At larger batches (`B = 64..128`), the
  union of selected channels across \(m\) tokens hitting an expert grows as
  \(\sim 1 - (1 - p)^m\) and approaches the dense expert. Extending it to
  compute-bound bulk also fails FLOP math: a weight-sketch screen over
  `80/128` of gate and up projections costs ~42% of dense SwiGLU MACs, while
  unstructured single-channel sparsity cannot fill 16-wide Tensor Core tiles
  without training-time block structure (which reduces to an even
  finer-grained MoE with a cheap learned router).

## 5. Active \(k\) vs. total \(E\) as the speed–quality dial

- **Reducing active experts \(k\)** (`8 -> 6 -> 4`, or dynamic top-\(p\)
  routing on existing router logits, plus short CPT or on-policy distillation
  recovery from the full-\(k\) checkpoint): directly cuts both batch-1 DRAM
  reads and compute-bound bulk FLOPs by \(k_{\text{orig}} / k\), preserves
  native dense kernels and full generalist capacity \(E\), and stacks cleanly
  with FP8/NVFP4 and speculative decoding.
- **Reducing total experts \(E\)** (pruning or merging experts + short CPT/OPD
  to prevent repetition-loop cliffs): does **not** reduce batch-1 reads or
  full-bulk FLOPs at fixed \(k\). It pays off in two cases:
  1. **Purpose-specific deployments**, where a narrow domain or language
     leaves many of the 128–256 experts rarely activated.
  2. **Hard VRAM cliffs**, where trimming 25–40% of \(E\) frees HBM for larger
     \(B_{\text{HBM}}\) KV occupancy, drops GPU count, or eliminates an
     inter-node EP All-to-All hop.

## Related

- Single-GPU bulk inference survey: [`../survey.md`](../survey.md)
- Survey glossary (Blackwell SM120 ridge math): [`../GLOSSARY.md`](../GLOSSARY.md)
- MoE architecture & load-balancing survey: [`../../frontier-llm-techniques/survey.md`](../../frontier-llm-techniques/survey.md)
- MoE async-RL routing stability: [`../../../topics/mixed-policy-rl.md`](../../../topics/mixed-policy-rl.md)
