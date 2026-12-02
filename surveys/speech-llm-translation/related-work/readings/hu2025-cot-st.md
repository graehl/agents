**Source:** *Chain-of-Thought Prompting for Speech Translation* — [PDF](https://arxiv.org/pdf/2409.11538) · [arXiv](https://arxiv.org/abs/2409.11538)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Evaluates two-step CoT prompting (injecting first-pass ASR hypotheses alongside continuous speech embeddings into an encoder-decoder T5 LLM) vs. single-pass CoT prediction, direct speech prompting, LoRA vs. full fine-tuning, and a matched NMT cascade.

**Read:** Full paper — Abstract & §I Introduction (`extract/hu2025-cot-st/html/2409.11538.md:10-23`), §II Model Description (`:24-40`), §III Experiment Details (`:42-57`), §IV Results, Tables I–VI (`:58-259`), §V Conclusions (`:260-263`), References (`:264-309`).

### Claims and evidence

- **Architecture & setup (`extract/hu2025-cot-st/html/2409.11538.md:26-57`):** Pairs a **tuned** Canary-1B speech encoder (~650M params; described as 24 layers in `:26` and 20 layers in `:54`) with a 1.2B **encoder-decoder** Megatron-T5 NMT LLM (12-layer encoder, 24-layer decoder, hidden 1280, 64k SentencePiece; ~1.8B total). Trained on a subset of Canary AST data (X→En: 2,752h De, 1,795h Fr, 1,397h Es; En→X: 1,640h each for De/Fr/Es) with **synthetic** AST targets from NVIDIA Megatron-NMT 500M models (`:46-50`), evaluated on **FLEURS** (6 directions, BLEU only).
- **CoT prompting (T5 encoder input) beats direct speech prompting and CoT prediction (T5 decoder output) (Tables I, III, V, `:62-101`, `:120-199`, `:246`, `:256`):**
  - `B1 SALM-T5 Baseline` (direct speech prompting, full FT): **31.1** avg BLEU (`:64-72`, `:139-147`).
  - `B2 CoT Prediction` (concatenated ASR+AST decoder output, Huang et al. 2023 adapted to T5, full FT): **31.5** avg BLEU with GT ASR targets (+0.4 over B1; degrades De→En 36.6→34.2) and **31.4** avg BLEU with estimated ASR hypotheses and masked ASR loss (`:90-100`, `:149-157`, `:246`).
  - `E1 CoT Prompting` (first-pass ASR hypothesis + fixed prompt + speech encodings concatenated into T5 encoder, full FT): **32.6** avg BLEU (**+1.5** over B1, **+1.1** over B2; text in `:256` misstates 31.5→32.6 as "+0.9") (`:64-72`, `:179-187`).
- **LoRA on T5 outperforms full fine-tuning (Table IV, `:102-113`, `:248-250`):** Freezing T5 weights and adding LoRA (encoder self-attn $r=128$, 8M params; decoder self-attn $r=128$ + cross-attn $r_Q=32, r_{KV}=64$, 47M params; 55M total) raises `E1` from **32.6 → 33.5** avg BLEU (`E2`, +0.9 avg, +0.3 to +1.8 per pair), yielding the headline **+2.4 BLEU** over `B1` and **+2.0 BLEU** over `B2` (`:104-112`, `:256`). Beats `SeamlessM4T-medium` (1.2B, 28.8) by +4.7 BLEU and `SeamlessM4T-large-v2` (2.3B, 32.2) by +1.3 BLEU, though `SeamlessM4T-large-v2` still leads on En→De (33.2 vs 32.6) and En→Es (23.7 vs 23.4) (`:159-197`).
- **Oracle ASR upper bound (Table II, `:74-85`, `:116-118`):** Replacing estimated ASR hypotheses with ground-truth transcripts in the T5 prompt lifts `E1` from **32.6 → 35.3** avg BLEU (**+2.7 BLEU**), confirming strong sensitivity to first-pass ASR accuracy.
- **Comparison to matched NMT cascade (Table VI, `:201-240`, `:258`):** Using the *exact same* ASR hypotheses fed to two 500M Megatron-NMT models (`B5 Cascade NMT`, 1B total) yields **32.8** avg BLEU vs. `E2` **33.5** (+0.7 avg). Crucially, `E2` is **tied with cascade on X→En** (De→En 38.3 vs 38.4, Fr→En 36.6 vs 36.7, Es→En 26.7 vs 26.6) and only beats cascade on **En→X** (+0.5 to +2.5 BLEU: En→De 32.6 vs 30.1, En→Fr 43.4 vs 42.2, En→Es 23.4 vs 22.9), which the authors attribute to Canary-encoder initialization (`:258`).

### What it means for our survey

- **Architecture-dependent CoT placement:** In an **encoder-decoder** LLM (T5), bidirectional encoder attention over `[ASR hyp + speech encodings]` (deliberation-style CoT prompting) outperforms autoregressive decoder concatenation (CoT prediction, `huang2023-industrial`) by +1.1 BLEU before LoRA.
- **Forgetting mitigation via LoRA:** Preserving pretrained NMT/LLM weights via LoRA beats full LLM fine-tuning by +0.9 BLEU even when the speech encoder is fully tuned — reinforcing the frozen-or-LoRA LLM finding for moderate-scale ST data (~1.4k–2.8k h/direction).
- **Modest real gain over cascade:** With matched ASR hypotheses, multimodal speech+text deliberation (`E2`) gives zero gain over a text-only cascade on X→En and +0.5–2.5 BLEU on En→X — a nuanced, direction-dependent result that tempers strong claims about speech-plus-text CoT beating cascades.

### What it does not show

- **Confounded LoRA ablation:** LoRA is only tested on `E1` (`E2`), never on `B1` (direct SALM-T5) or `B2` (CoT prediction), so the headline "+2.4 BLEU over direct" and "+2.0 BLEU over CoT prediction" conflate CoT prompting (+1.5 / +1.1) with LoRA (+0.9).
- **Encoder-decoder only:** Results on 1.2B Megatron-T5 do not directly transfer to decoder-only LLMs where input prompt and generated CoT share the same causal attention mechanism.
- **Narrow evaluation:** BLEU-only on clean read speech (FLEURS) across 6 high-resource European directions; no neural MT metrics (COMET/xCOMET), no ASR WER reporting, no latency/cost accounting for two-pass decoding, and synthetic training targets generated by the same Megatron-NMT family used in the cascade baseline (`:50`, `:258`).
- **Internal inconsistency:** Canary encoder is described as 24 layers in §II (`:26`) vs. 20 layers in §III-B (`:54`).

### Leads worth fetching

- **Du et al. (2024)**, *CoT-ST: Enhancing LLM-based Speech Translation with Multimodal Chain-of-Thought* (arXiv:2409.19510) — concurrent decoder-only multimodal CoT-ST work cited here (`:294`) and in `pareras2026-revisiting-direct`.
- **Chen et al. (2024)**, *LLaST: Improved End-to-End Speech Translation System Leveraged by Large Language Models* (Findings of ACL 2024, arXiv:2407.15415) — concurrent LLM-ST with ASR-augmented training and LoRA.
- **Chen et al. (2024)**, *SALM: Speech-Augmented Language Model with In-Context Learning for Speech Recognition and Translation* (ICASSP 2024) — the `B1` continuous-prompting baseline architecture.
- **Puvvada et al. (2024)**, *Less is More: Accurate Speech Recognition & Translation without Web-Scale Data* (Canary-1B, arXiv:2406.19674) — the speech encoder backbone.
