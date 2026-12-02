# Connecting speech encoders to LLMs: adapters, compression, and posterior bridges

**Sources:**
- Gaido et al. (ACL 2024), *Speech Translation with Speech Foundation Models and Large Language Models: What is There and What is Missing?* — [HTML](https://arxiv.org/html/2402.12025) · [PDF](https://arxiv.org/pdf/2402.12025) · [reading](../related-work/readings/gaido2024-sfm-llm-st.md)
- Wu et al. (IEEE ASRU 2023), *On Decoder-Only Architecture For Speech-to-Text and Large Language Model Integration* — [HTML](https://arxiv.org/html/2307.03917) · [PDF](https://arxiv.org/pdf/2307.03917) · [reading](../related-work/readings/wu2023-speechllama.md)
- Verdini et al. (Interspeech 2025), *How to Connect Speech Foundation Models and Large Language Models? What Matters and What Does Not* — [HTML](https://arxiv.org/html/2409.17044) · [PDF](https://arxiv.org/pdf/2409.17044) · [reading](../related-work/readings/verdini2025-connect.md)
- Ma et al. (Findings of EMNLP 2025), *LegoSLM: Connecting LLM with Speech Encoder using CTC Posteriors* — [HTML](https://arxiv.org/html/2505.11352) · [PDF](https://arxiv.org/pdf/2505.11352) · [reading](../related-work/readings/ma2025-legoslm.md)

## The 5-block abstraction (`gaido2024-sfm-llm-st`)

Every encoder-to-LLM ST architecture decomposes into five blocks: **SFM** (speech encoder) → **Length Adapter (LA)** (temporal downsampling) → **Modality Adapter (MA)** (projection into LLM embedding space) → **Prompt-Speech Mixer (PSMix)** (concatenation/interleaving with text prompt) → **LLM**. Early papers (2023–2024) varied all five blocks and training data simultaneously, leaving the load-bearing choices unisolated.

## What actually matters (`verdini2025-connect`)

Controlled 2×2×5 factorial (2 frozen SFMs: SeamlessM4T, Whisper × 2 frozen LLMs: Llama 3.1 8B, Mistral 7B v0.3 × 5 adapters: Base linear, Conv1D, WLQ-former, CTC-compressed, CIF) on CoVoST 2 + MuST-C:

- **SFM choice dominates everything (`single-source`):** SeamlessM4T beats Whisper in every single (LLM, adapter) cell; best SeamlessM4T (Llama+WLQ-former **85.44** COMET ST; Mistral+Base **7.78** WER ASR) beats best Whisper (Llama+Conv **83.00** COMET; Llama+Base **9.02** WER) by **+2.44 COMET** and **−1.24 WER**.
- **LLM choice barely moves the needle at matched 7–8B scale (`single-source`):** Best Llama 3.1 (85.44 COMET / 7.99 WER) vs Mistral-7B-v0.3 (85.29 / 7.78) differ by <0.2.
- **No one-size-fits-all adapter (`single-source`):** The winning adapter flips across SFM×LLM pairs (Seamless+Mistral → Base 85.29; Seamless+Llama → WLQ-former 85.44; Whisper+Mistral → WLQ-former 82.00; Whisper+Llama → Conv 83.00).
- **Length mismatch is not critical for quality — only for compute (`single-source`):** Uncompressed `Base` (50 Hz on Whisper vs ~2.7 text tokens/s) ranks 1st or 2nd in 7 of 8 (SFM, LLM, task) cells.
- **Content-based adapters (CTC/CIF) underperform (`contested`):** In `verdini2025-connect`, CTC-based compression is worst in all 4 cells (down to **76.84** COMET / **15.21** WER on Whisper+Llama, −6.16 COMET vs Conv).

## CTC compression vs. CTC-posterior embedding bridges (`wu2023-speechllama`, `ma2025-legoslm`)

- **CTC frame averaging (`wu2023-speechllama`, `single-source`):** On frozen LLaMA-7B + ASR-pretrained encoder (14K h in-house, 13 CoVoST2 X→En pairs), CTC frame-averaging (`E3`, 24.0 BLEU) beats CTC blank-removal (`E1`, 22.5, +1.5) and unpretrained 32× Conv (`E0`, 18.2, +5.8). Adding a non-causal prefix mask (+0.7 to +1.0) and rank-2 LoRA (+1.5 to +1.6) lifts `E6` to **26.3 BLEU** (+4.6 over a 240M from-scratch seq2seq + 5-best LLaMA rescoring). *Why this conflicts with `verdini2025-connect`:* `wu2023-speechllama` pretrained the CTC compressor jointly on 14K h ASR and stacked a 4-layer Transformer audio encoder + LoRA on top; `verdini2025-connect` froze the SFM and LLM.
- **CTC-posterior × LLM embedding table (`ma2025-legoslm`, `single-source`):** Instead of projecting continuous hidden states, LegoSLM multiplies frame-level CTC token probabilities \(o_t\) by the LLM's frozen/finetuned token embedding matrix \(E\) (\(s_t = E \cdot o_t\), with `<blk>` logit downscaled by \(\log(10^4)\)).
  - On CoVoST 2 (fr→en / de→en / en→de BLEU, Gemma-2B full FT + frozen USM-CTC 300M), `LegoSLM*` achieves **25.8 / 21.1 / 21.1**, beating 10-best AEC (**21.5 / 18.7 / 20.3**) and crushing unaligned linear Speech Prompts (**11.3 / 9.8 / 15.7**), though still 9–11 BLEU below text Oracle (36.5 / 30.1 / 31.8).
  - **Zero-shot encoder swap:** Swapping the speech encoder at test time without retraining Gemma collapses linear Speech Prompts (2.8–4.0 BLEU en→de), whereas LegoSLM retains **20.9 / 22.4 / 18.7 BLEU**.
  - Top-\(K=100\) softmax matches full 256K vocabulary; decode-time temperature \(\tau\) smoothly trades encoder vs LLM trust.

## Frame-rate sweet spot (`liu2025-voxtral`, `abouelenin2025-phi4mini`, `du2026-mcat`)

- **12.5 Hz (80 ms/token, 4×–8× downsampling)** is the empirical sweet spot for general speech understanding + ST: Voxtral shows 4× (50 Hz → 12.5 Hz) preserves ASR and improves 3-shot QA by +1.5%, while 8× (6.25 Hz) degrades French WER by >1%; Phi-4-Multimodal also uses 12.5 Hz (80 ms).
- **Aggressive 1 Hz compression (30 tokens / 30 s)** via Q-Former + pooling (`du2026-mcat`) gives 1.77×–3.37× wall-clock inference speedup over Qwen2.5-Omni-7B on FLEURS ST, but relies on single-pass SRT/CoT and shows high non-English WER/CER.

## Design decision it changes

Invest first in the **speech encoder** (multilingual ST/ASR-pretrained SFM) before tuning adapter topology. Default to a simple **Conv/MLP projector at 12.5 Hz** for end-to-end training; avoid bolted-on CTC compression on frozen SFMs; use **CTC-posterior embedding projection (LegoSLM)** when encoder swappability or tight vocabulary grounding is required.
