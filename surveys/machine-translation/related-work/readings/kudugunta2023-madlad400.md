---
key: kudugunta2023-madlad400
title: "MADLAD-400: A Multilingual And Document-Level Large Audited Dataset"
authors: ["Sneha Kudugunta", "Isaac Caswell", "Biao Zhang", "Xavier Garcia", "Christopher A. Choquette-Choo", "Katherine Lee", "Derrick Xin", "Aditya Kusupati", "et al."]
year: 2023
venue: NeurIPS 2023 (Datasets & Benchmarks)
arxiv: "2309.04662"
url: "https://arxiv.org/abs/2309.04662"
code_repo: "https://github.com/google-research/google-research/tree/master/madlad_400"
license: "Apache-2.0 (models) / ODC-By (dataset)"
regime: "T5-style shared encoder–decoder MT (3B, 7.2B, 10.7B) over 450+ languages + 8B UL2 decoder-only LM, trained on 2.8T–5.0T audited CommonCrawl tokens + 4.1B/11.9B parallel pairs"
adopt_triggers:
  - "Baseline architecture, tokenizer, pretraining objective, and capacity reference for our MADLAD-400 3B-MT CPT/compression/draft-head/decoder-conditioning work"
  - "Data-auditing and virama/script/length-ratio filtering reference for multilingual corpora"
fails_on:
  - "Stock 3B-MT lags NLLB-54B on FLORES-200 mean (23.5/49.2 vs 28.2/54.9 BLEU/chrF) and non-English xx2yy (8.8/31.2 vs 13.7/40.5) before modern frontier distillation/CPT"
  - "Single source-prefix <2xx> language tag with 256-token max pretraining length limits long-document and multi-constraint instruction following without architectural/CPT extensions"
---

**Source:** *MADLAD-400: A Multilingual And Document-Level Large Audited Dataset* — [PDF](https://arxiv.org/pdf/2309.04662) · [arXiv](https://arxiv.org/abs/2309.04662) · Local extract: [`extract/kudugunta2023-madlad400/html/2309.04662.md`](../extract/kudugunta2023-madlad400/html/2309.04662.md)

**Reader:** `4-neon` (2026-12-30). **Scope read:** §§1–4 and Appendix A.8–A.9 (architecture, data audit, parallel filtering, training config, eval tables). **Purpose:** ground the baseline architecture, dimensions, tokenizer, and pretraining assumptions of `MADLAD-400 3B-MT` so architecture modifications and comparisons against decoder-only families (`Hy-MT3`, `Gemma 4`) rest on exact specs.

## Layer 0 — Triage Card

- **Delta over prior:** Combines a **manually self-audited 419-language CommonCrawl corpus** (`2.8T` clean / `5.0T` noisy tokens, removing 79 of 498 candidate languages after 20-doc manual review per language) with **4.1B public parallel pairs** (`156` langs, `4,124` LPs, expanded via 8-gram English-side multiway matching to `11.9B` pairs across `20,742` LPs) to train **Apache-2.0 dense T5 encoder–decoder MT models** (`3B`, `7.2B`, `10.7B`) using 50/50 supervised MT + MASS denoising with UniMax (`N=10` epoch cap) sampling.
- **Evidence ceiling & failure boundary:** Competitive with 5× larger `NLLB-54B` on WMT 15-lang `xx2en` (`MT-7.2B` `34.9 / 60.6` vs. `NLLB` `34.2 / 60.4`), and vastly stronger than the matched `LM-8B` UL2 decoder-only model even at 10-shot (`MT-3B` `30.8 / 57.7` WMT, `23.5 / 49.2` FLORES vs. `LM-8B` 10-shot `22.8 / 49.4` WMT, `15.6 / 38.2` FLORES). However, stock `MT-3B` trails `NLLB-54B` on FLORES-200 (`−4.7` BLEU / `−5.7` chrF) and `xx2yy` (`8.8` vs `13.7`), and was pretrained only at `max_seq_len = 256` with a lone source-side `<2xx>` tag (no instruction following, no terminology/style slots, no document context).
- **Adopt-when trigger:** Any architectural change to our MADLAD-400 3B-MT backbone (e.g., decoder-side target conditioning, asymmetric encoder-heavy pruning, speculative `cross_ffn` draft heads, longer sequence length CPT, or MoE/adapter extensions).

## Layer 1 — Operational Spec & Evidence Matrix

### Architecture & Pretraining Table (`extract/kudugunta2023-madlad400/html/2309.04662.md:2041-2120`, Appendix A.8 Table 13)

| Model | Arch | SPM Vocab | Objective | Heads | Enc L | Dec L | \(d_{\text{model}}\) | \(d_{\text{ff}}\) | Batch | Max Len | Steps | Dropout |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`MT-3B`** | T5 Enc–Dec | 256k shared | 50% MT + 50% MASS | 16 | 32 | 32 | 1024 | 8192 | 4096 | 256 | 1M | 0.1 |
| `MT-7.2B` | T5 Enc–Dec | 256k shared | 50% MT + 50% MASS | 16 | 32 | 32 | 2048 | 8192 | 4096 | 256 | 500k | 0.1 |
| `MT-10.7B` | T5 Enc–Dec | 256k shared | 50% MT + 50% MASS | 32 | 48 | 48 | 2048 | 16384 | 4096 | 256 | 250k | 0.2 |
| `LM-8B` | Decoder-only | 256k shared | UL2 | 16 | — | 32 | 4096 | 16384 | 1024 | 1024 | 500k | — |

*(Note: Section 4.1 prose at `:224` swaps the layer count descriptions for 7.2B and 10.7B relative to Table 13 at `:2063-2120`; Table 13 gives `3B: 32/32 d1024`, `7.2B: 32/32 d2048`, `10.7B: 48/48 d2048`.)*

### Load-Bearing Details & Architectural Gotchas

1. **Deep-narrow T5 3B geometry (`32L + 32L`, `d_model=1024`, `d_ff=8192`, 8× FFN ratio):**
   - Very narrow residual stream (`d=1024`) with wide 8× FFNs (`8192`) and 32 decoder layers makes each autoregressive decode step **memory-bandwidth-bound** (every token reads all 32 decoder blocks), explaining why our `enc-heavy` asymmetric compression and frozen-backbone `cross_ffn` 2-token speculative draft heads pay off heavily on MADLAD-3B.
   - `256k` shared SentencePiece vocab (`T=100`, `99.9995%` char coverage, `:2047`) costs `256k × 1024 ≈ 262M` params (~10% of the 3B model) and **must tie `encoder.embed_tokens` and `decoder.embed_tokens`** when loading/fine-tuning in `transformers 5.x`.
2. **Language routing bottleneck (`<2xx>` source prefix only, `:224, :2049`):**
   - Target language is injected only as a single token prepended to the encoder input (`<2xx>`). No decoder-side target embedding exists in stock MADLAD, which motivates our learned decoder-side `tgt_lang_cond` (`lang_emb_prefix` with zero-init layer gates) and explains stock sensitivity on short/non-Latin inputs.
3. **256-token pretraining length ceiling (`Table 13`):**
   - All three MT models were pretrained at `Max. Seq. Length = 256` tokens (sentence-level), with AdaFactor (`factorized=False`), `10k` warmup, and inverse-square-root decay (`0.01 → ...`). Document-level or multi-constraint prompt translation requires explicit length/format CPT.
4. **Data audit & script/encoding lessons (`:87-212`):**
   - Manual 20-doc audit across 498 languages caught 79 unusable languages, 141 Bible-heavy languages, detached viramas across 40 South/SE Asian languages (requiring extraneous-space-before-virama removal), Zawgyi-encoded Myanmar (`my`, `mnw`), and heavy Chinese web pornography (`−56%` file size after blocklist).
   - Unmatched toxicity wordlists (NLLB-style) produced severe false positives on benign/religious corpora (Tanzil `id, ur, tg, fa, no`) — useful only for targeted porn filtering (`zh, ko`).
   - Parallel filtering (`:160-188`): exact src+tgt dedup, `<75%` src-tgt overlap (for `>5` tok), length ratio `[0.66, 1.5]` (disabled for unspaced CJK/SE-Asian scripts `zh, ja, ko, km, my, lo, th, ...`), and `>=50%` in-script check.
   - Back-translation filtering (`:226`): round-trip chrF `>=0.32`, src–tgt copy chrF `<=0.30`, asymmetric length ratio `(0.45, 1.6)`, source LangID match, mixed `1:1` with parallel for `10k` steps.

### Baseline Benchmark Numbers (`2309.04662.md` Tables 4–5, BLEU / chrF)

| Model | WMT `xx2en` | WMT `en2xx` | WMT Avg | FLORES `xx2en` | FLORES `en2xx` | FLORES Mean | FLORES `xx2yy` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `NLLB-54B` | 34.2 / 60.4 | **31.1 / 58.0** | **32.7 / 59.2** | **35.5 / 59.6** | **20.7 / 50.1** | **28.2 / 54.9** | **13.7 / 40.5** |
| `MADLAD MT-3B` | 33.4 / 60.0 | 28.2 / 55.4 | 30.8 / 57.7 | 29.7 / 54.4 | 17.3 / 44.1 | 23.5 / 49.2 | 8.8 / 31.2 |
| `MADLAD MT-7.2B` | **34.9** / 60.6 | 29.3 / 56.2 | 32.1 / 58.4 | 30.9 / 55.4 | 17.8 / 44.7 | 24.4 / 50.0 | 8.4 / 30.9 |
| `MADLAD MT-10.7B` | 34.6 / **60.8** | 29.0 / 56.2 | 31.8 / 58.5 | 31.9 / 56.4 | 18.6 / 45.7 | 25.3 / 51.1 | 10.1 / 34.0 |
| `MADLAD LM-8B (10-shot)` | 26.2 / 53.4 | 19.3 / 45.5 | 22.8 / 49.4 | 22.4 / 47.6 | 8.7 / 28.8 | 15.6 / 38.2 | 4.2 / 17.1 |

### Skeptics' Notes & Relevance to Architecture Decisions

- **Encoder–decoder efficiency edge:** `MT-3B` (`32+32`, `d1024`) crushed the 2.7× larger decoder-only `LM-8B` (`32L`, `d4096`) trained on the same corpus (`+8.0` BLEU WMT, `+7.9` BLEU FLORES) — confirming bidirectional source encoding + cross-attention is far more parameter-efficient for pure MT than a generic pretrained causal LM.
- **Why modern decoder-only MT (`Hy-MT3`) caught up:** Modern decoder-only MT models (`Hy-MT3-1.8B/7B/30B-A3B`) rely on (a) vastly stronger multilingual LLM pretraining + post-training distillation/RL, (b) sparse MoE (`30B-A3B`) decoupling capacity from active FLOPs, and (c) native prompt/instruction/terminology conditioning. Our own `MADLAD` CPT v2/v3 (distilled from frontier + 31B with decoder `tgt_lang_cond`, inline terminology, style conditioning, and `cross_ffn` draft head) proves the T5 encoder–decoder backbone still scales dramatically once fed modern teacher supervision — leaving **sparse MoE FFN upcycling**, **shallow-decoder / encoder-heavy rebalancing**, and **on-policy rubric/distillation** as the cleanest architectural levers to test next.
