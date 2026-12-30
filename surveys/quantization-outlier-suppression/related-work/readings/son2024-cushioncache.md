**Source:** *Prefixing Attention Sinks can Mitigate Activation Outliers for Large Language Model Quantization* — [PDF](https://arxiv.org/pdf/2406.12016) · [arXiv](https://arxiv.org/abs/2406.12016)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground CushionCache — prefixing attention-sink KV entries to mitigate activation outliers specifically for **static per-tensor W8A8** quantization of pretrained models (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper (`extract/son2024-cushioncache/html/2406.12016.md:1-460`, Abstract, §§1–7, Limitations, Tables 1–6, Figs. 1–3).

### Layer 0 — Triage card

- **Provenance:** Son, Park, Han, Kim, Lee (POSTECH / Google), EMNLP 2024 Main, arXiv:2406.12016.
- **Delta over baseline:** Prepends a learned/searched **static KV-cache prefix (`CushionCache`)** to a frozen pretrained decoder-only LLM via (1) greedy discrete prompt search minimizing downstream quantization MSE \(L_q\), followed by (2) quantization-aware prefix tuning (`L_pred + λ L_q`, weights frozen). Redirects attention sinks into the prefix KV cache so subsequent real tokens avoid massive activations (`Top-1` drops `50–100×`), enabling **static per-tensor W8A8** without model-weight changes.
- **Evidence ceiling & failure boundary:** `single-source` on 5 decoder-only 7B–8B LLMs (LLaMA2-7B, LLaMA3-8B, Mistral-7B, OPT-6.7B, BLOOM-7B). Lifts static per-tensor W8A8 zero-shot accuracy by **+18.9 to +32.0 pp** on LLaMA/Mistral (`35.86% → 67.85%` on LLaMA3-8B vs FP16 `68.83%`). **Limits:** (1) Still leaves a ~0.5–1.2 PPL gap on static W8A8 WikiText-2 (`6.13 → 7.41` on LLaMA3-8B, vs `PrefixQuant`'s tighter static results); (2) greedy search is slow (`15.8h` on 4×A6000 for LLaMA3-8B); (3) **decoder-only** — does **not** directly fix bidirectional encoder self-attention (e.g., MADLAD encoder `wo` without prepending/isolating sink tokens in encoder inputs, explicitly noted in § Limitations).
- **Adopt-when trigger:** Strong training-free / prefix-only baseline for **static per-tensor W8A8** on pretrained decoder-only LLMs when model weights cannot be retrained; compare directly against `chen2024-prefixquant` (faster offline outlier-token search + blockwise QAT/clipping).

### Claims and verified numbers

- **Massive activation suppression (§6.1, Table 5, `extract/son2024-cushioncache/html/2406.12016.md:365-380`):** Last-block input Top-1 activation drops by **50–100×** while Top-10% and median stay unchanged:
  - LLaMA2-7B: `2461.40 → 25.83` (median `0.23 → 0.24`).
  - LLaMA3-8B: `288.32 → 4.94` (median `0.06 → 0.06`).
  - Mistral-7B-v0.1: `352.05 → 3.51` (median `0.04 → 0.04`).
- **Static per-tensor W8A8 results (Tables 1–2, `:210-257`):** Symmetric group-wise weights, asymmetric **static per-tensor** activations (calibrated on WikiText-2 train):
  - **LLaMA2-7B (FP16 `5.47` PPL / `65.63%` 7-task):** Per-tensor Static collapses (`9250.33` / `36.37%`); **+CushionCache** recovers **`5.98` / `64.47%`** (`+28.10 pp`); SmoothQuant-O3 fails (`15439.73` / `36.32%`), **+CushionCache** recovers **`5.87` / `64.67%`**.
  - **LLaMA3-8B (FP16 `6.13` / `68.83%`):** Static collapses (`9759.46` / `35.86%`); **+CushionCache** recovers **`7.41` / `67.85%`** (`+31.99 pp`).
  - **Mistral-7B-v0.1 (FP16 `5.25` / `69.14%`):** Static `85.51` / `48.83%` → **+CushionCache** **`5.84` / `67.75%`** (`+18.91 pp`); SmoothQuant-O3 + CushionCache **`5.60` / `68.39%`**.
  - **OPT-6.7B / BLOOM-7B:** Smaller gains (`11.45 → 11.00`, `11.93 → 11.50`), because LLaMA/Mistral (SwiGLU + Pre-RMSNorm) exhibit sharper massive activations.
- **Component ablation (LLaMA3-8B, per-tensor dynamic; Table 3, `:323-333`):** Baseline `58.94%` → **Greedy-searched discrete prefix alone `67.78%` (+8.84, ~91% of total gain!)** → +Prefix tuning `68.13%` → +Quant-aware loss `68.66%` (FP16 `68.83%`).
- **4/6-bit per-token dynamic bonus (Table 4, `:335-355`):** SmoothQuant-O1 W4A4 LLaMA3-8B improves `130.32 → 29.09` PPL (`40.25% → 48.78%` acc); W6A6 `6.93 → 6.74` (`66.72% → 67.60%`).
- **Search cost (Table 6, `:408-416`):** 4×A6000 GPUs: `6.02h` (LLaMA2-7B), `15.79h` (LLaMA3-8B, dominated by `12.09h` greedy vocab scan over 128K tokens).

### What it means for our goals

- **Proves SmoothQuant-O3 ALONE fails catastrophically on static per-tensor W8A8** on modern SwiGLU/Pre-RMSNorm LLMs (`LLaMA2-7B: 15,439 PPL`, `LLaMA3-8B: 14,022 PPL`, `Mistral-7B: 618 PPL`) because SmoothQuant only addresses *channel-wise* outliers and cannot remove *token-localized* massive activations!
- **Demonstrates that ~91% of the static-activation recovery comes simply from isolating the sink token(s) into a pre-computed KV prefix** (greedy discrete search alone!), before any gradient tuning!
- **Encoder-decoder note:** Directly applicable to autoregressive decoders (like MADLAD decoder or on-device LLMs); for bidirectional **encoders**, a KV prefix is equivalent to prepending/appending fixed sink/register tokens whose activations are computed once or kept outside the quantized sequence (or skipped at output), which requires verifying whether the pretrained encoder accepts a synthetic prefix without translation drift.

### What the paper does NOT show

- No W4A4 static per-tensor results (Table 4 drops back to per-token dynamic for W6A6/W4A4), no encoder-decoder models, no long-context retrieval evals (checking whether prepended CushionCache shifts RoPE or hurts needle retrieval), and weights used symmetric *group-wise* quantization rather than per-channel INT8.
