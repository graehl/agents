**Source:** *On Decoder-Only Architecture For Speech-to-Text and Large Language Model Integration* — [PDF](https://arxiv.org/pdf/2307.03917) · [arXiv](https://arxiv.org/abs/2307.03917)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Foundational 2023 adapter-design paper (Speech-LLaMA) ablating CTC length compression, non-causal prefix attention, and LoRA on a frozen LLM for multilingual X→En ST.  
**Read:** Abstract, §1–§6 (`extract/wu2023-speechllama/html/2307.03917.md:1-425`).

### Claims and evidence
- **Architecture & setup** (`:73-82`, `:107-129`, `:382-390`): Frozen LLaMA-7B + frozen pre-trained CTC compressor (2× Conv2D 4× subsampling + 4 Transformer layers, 15.8M params, pre-trained with ASR CTC on 13 languages using LLaMA's 32K tokenizer) + trainable 4-layer Transformer audio encoder (14M params, projected to 4096-dim) + optional Stage-2 LoRA (rank 2 on $W_q, W_k, W_v, W_o$ = 2.1M params, jointly updating audio encoder). Trained on 14K hours in-house speech (1K h × 13 source languages + 1K h EN) with pseudo-labeled EN targets from an in-house MT service; evaluated on 13 X→En CoVoST 2 test sets in BLEU.
- **Deep continuous integration beats from-scratch seq2seq and shallow LLM rescoring** (Table 1 `:131-376`, `:398-402`):
  - From-scratch 240M Whisper-architecture seq2seq baseline (B1): **20.8** avg BLEU; + LLaMA 5-best log-linear rescoring (B2): **21.7** (+0.9 BLEU).
  - Best Speech-LLaMA (E6, 16.1M learnable params): **26.3** avg BLEU (+4.6 absolute / +21.2% relative over B2), winning on all 13 languages (e.g., RU 36.8 vs 27.7, ZH 12.3 vs 7.2, ET 18.7 vs 9.4, SL 22.7 vs 12.7).
- **Pre-trained ASR CTC compressor strongly beats jointly-trained Conv subsampling, and frame-averaging beats blank-removal** (Table 1 `:368-371`, `:406-408`):
  - E0 (32× Conv subsampling, jointly trained, 29M learnable, causal): **18.2** avg BLEU.
  - E1 (frozen CTC blank-removal, 14M learnable, causal): **22.5** (+4.3 over E0).
  - E3 (frozen CTC frame-averaging, 14M learnable, causal): **24.0** (+1.5 over E1).
  - Preliminary finding (`:115`, `:406`): pre-training the CTC compressor on source ASR transcriptions yielded much higher BLEU than pre-training on ST labels.
- **Non-causal prefix attention mask consistently helps** (Table 1 `:369-374`, `:412`): Switching from causal to bidirectional attention over the prompt+audio prefix improves CTC blank-removal from 22.5 → 23.5 (E1→E2; note prose at `:412` erroneously writes "1.5" while Table 1 values `:369-370` give +1.0), CTC frame-averaging from 24.0 → 24.7 (E3→E5, +0.7), and LoRA frame-averaging from 25.5 → 26.3 (E4→E6, +0.8).
- **Low-rank LLM adaptation (LoRA, $r=2$, 2.1M params) adds +1.5 to +1.6 BLEU** (Table 1 `:371-374`, `:416`): E3→E4 (causal) improves 24.0 → 25.5 (+1.5); E5→E6 (non-causal prefix) improves 24.7 → 26.3 (+1.6).
- **From-scratch decoder-only vs encoder-decoder** (Table 1 `:365-367`, `:420`): A randomly initialized 150M decoder-only model (D1, ~38% fewer params than B1's 240M) scores **20.4** avg BLEU (-0.4 vs B1's 20.8), showing competitive parameter efficiency even without LLM pretraining.

### What it means for our survey
- Early empirical anchor for **three enduring adapter findings**: (1) ASR-supervised compression beats naive fixed-stride conv when the speech encoder is small/unpretrained, (2) CTC frame-averaging outperforms hard blank-removal because blank frames still carry acoustic context, and (3) tiny two-stage LoRA ($r=2$) yields consistent +1.5 BLEU over adapter-only training.
- Important contrast with `verdini2025-connect`: here CTC compression beat Conv (+4.3–5.8 BLEU), whereas in `verdini2025-connect` CTC compression was the *worst* adapter—the key difference is that Speech-LLaMA's Conv baseline had **no pre-trained SFM** (only 2×Conv2D + 4 Transformer layers trained from scratch on ST), whereas its CTC compressor was pre-trained on 13K h of ASR!

### What it does not show
- **Confounded baseline**: B1/B2 are trained from scratch on 14K h (no pretrained Whisper weights, `:382`), and E0 (Conv) lacks ASR pretraining while E1–E6 have ASR-pretrained CTC compressors—so E1 vs E0 conflates compression mechanism with ASR pretraining.
- **Pseudo-labeled private training data & BLEU-only X→En evaluation**: In-house 14K h data with MT pseudo-labels (`:107`), no En→X directions, no neural MT metrics (COMET/MetricX), no cascade baseline using a strong ASR+LLM, and no evaluation of catastrophic forgetting on text tasks after LoRA.
- Does not ablate LoRA rank > 2 or non-causal prefix compatibility with standard LLM KV-cache / FlashAttention inference.

### Leads worth fetching
- **Gaido et al. (2021)** (*CTC-based compression for direct speech translation*, arXiv:2102.01578) — original CTC frame-averaging mechanism extended here.
- **AudioPaLM** (Rubenstein et al., 2023, arXiv:2306.12925) — discrete-token alternative cited as primary contrast (`:77`).
