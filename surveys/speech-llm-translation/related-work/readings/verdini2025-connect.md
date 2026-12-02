**Source:** *How to Connect Speech Foundation Models and Large Language Models? What Matters and What Does Not* — [PDF](https://arxiv.org/pdf/2409.17044) · [arXiv](https://arxiv.org/abs/2409.17044)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Controlled 2×2×5 factorial ablation of SFM encoder, LLM decoder, and length/modality adapter under frozen backbones, directly testing the open component-attribution question from `gaido2024-sfm-llm-st`.  
**Read:** Abstract, §1–§5 (`extract/verdini2025-connect/html/2409.17044.md:1-567`).

### Claims and evidence
- **Controlled factorial setup** (`:55-175`, Tables 1–2 `:107-212`, `:550-553`): Frozen SFM encoder (Whisper large-v3 @ 50 Hz vs SeamlessM4T v2-large @ 6.25 Hz) × frozen LLM (Mistral-7B-Instruct-v0.3 vs Llama-3.1-8B-Instruct) × 5 trainable adapters: **Base** (4 BERT-base Transformer layers, 1:1 compression, 28.35M), **Conv-based** (+2× stride-2 Conv1D, 4:1, 53.55M), **CIF-based** (+CIF with 0.1 CTC + 0.1 quantity loss, 3:1 Seamless / 25:1 Whisper, 56.50M), **CTC-based** (+CTC frame-averaging with 0.1 CTC loss, 2:1 Seamless / 13:1 Whisper, 53.55M), and **WLQ-former** (0.33s window, 1 query, 2:1 Seamless / 16:1 Whisper, 33.09M). Trained for 28K steps (2 epochs, batch 160) on CoVoST 2 + MuST-C; evaluated on CoVoST 2 (5 ST pairs: en-de, de/es/fr/it-en in `wmt22-comet-da`; 5 ASR langs: en, es, fr, it, de in WER) with bootstrap significance ($p < 0.05$). Sanity check (`:558`): Whisper+Base+Llama scores 28.7 BLEU on CoVoST en-de vs Qwen-Audio's 25.1 BLEU.
- **SFM encoder choice is by far the dominant factor** (Table 3 `:214-545`, `:560`): SeamlessM4T outperforms Whisper in **every** (LLM, adapter) pair on both ST and ASR. Best SeamlessM4T (Llama+WLQ-former **85.44** COMET ST; Mistral+Base **7.78** WER ASR) beats best Whisper (Llama+Conv **83.00** COMET ST; Llama+Base **9.02** WER ASR) by **+2.44 COMET** and **-1.24 WER**.
- **LLM choice has minor impact (<0.2 gap)** (`:560`, Table 3): Best Llama 3.1 config (Seamless+WLQ-former: 85.44 COMET, 7.99 WER) vs best Mistral config (Seamless+Base: 85.29 COMET, 7.78 WER) differ by only 0.15 COMET and 0.21 WER—even though Mistral-7B-v0.3 is English-centric and Llama-3.1-8B is multilingual.
- **No one-size-fits-all adapter; optimal choice interacts with SFM × LLM** (Table 3 `:239-543`, `:561`):
  - SeamlessM4T + Mistral: **Base** (85.29 ST / 7.78 ASR) > WLQ-former (85.17 / 7.91) > CIF (84.87 / 8.45) > Conv (84.75 / 9.65) > CTC (83.41 / 10.19).
  - SeamlessM4T + Llama 3.1: **WLQ-former** (85.44 / 7.99) > Conv (85.15 / 8.77) > Base (84.86 / 8.89) > CIF (84.60 / 9.63) > CTC (83.58 / 9.90).
  - Whisper + Mistral: **WLQ-former** (82.00 ST, 12.39 ASR) / **Base** (81.89 ST, 10.55 ASR) > Conv (81.76 / 10.96) > CIF (80.99 / 12.13) > CTC (78.14 / 14.81).
  - Whisper + Llama 3.1: **Conv** (83.00 ST, 9.12 ASR) / **Base** (82.64 ST, 9.02 ASR) > WLQ-former (82.17 / 11.67) > CIF (80.02 / 12.40) > CTC (76.84 / 15.21).
- **Content-based length adapters (CIF, CTC) consistently underperform; length mismatch is not critical for quality** (`:561-562`): CTC-based is the **worst** adapter in all 4 SFM×LLM cells (dropping up to -6.16 COMET and +6.19 WER vs best on Whisper+Llama), and CIF is second-worst in 3 of 4. Conversely, **Base** (zero length compression, 50 Hz on Whisper vs ~2.7 text tok/s) ranks 1st or 2nd in 7 of 8 (SFM, LLM, task) cells, and WLQ-former (16:1 compression on Whisper) is also competitive—showing LLMs tolerate wide input-rate mismatches (2–50 Hz), so length adapters are justified primarily for compute/prefill efficiency rather than quality.

### What it means for our survey
- **Primary empirical pillar for the Modality Adapters section**: Inverts early-2023 intuitions (`wu2023-speechllama`) by showing that once you start from strong pretrained SFMs (Whisper/SeamlessM4T), **encoder choice (+2.4 COMET) swamps adapter architecture (~0.3–0.6 COMET among top adapters) and LLM choice (<0.2 COMET)**.
- **Adapter design takeaway**: Avoid complex content-based length adapters (CIF, jointly-trained CTC compression) in frozen-backbone setups; default to a simple **strided Conv** or **WLQ-former** (or no length compression if utterances are short) depending on the SFM×LLM pair, and never generalize an adapter ablation from one SFM×LLM pair to another.
- **Note on metadata discrepancy**: `papers.yaml` lists the last 3 authors as Sebastiano Brambilla, Matteo Negri, Piotr Żelasko; the arXiv extract (`:3,10`) lists **Sébastien Bratières, Paolo Merialdo, Simone Scardapane**.

### What it does not show
- **Frozen-only regime**: Neither SFM nor LLM is fine-tuned (not even LoRA); adapter rankings (especially CTC/CIF or lightweight linear/MLP projectors) can shift when the LLM or SFM is updated (cf. `wu2023-speechllama`, `ma2025-legoslm`, `chu2024-qwen2audio`).
- **Narrow language/domain scope**: 5 high-resource European languages on short read/TED utterances (CoVoST 2 + MuST-C), evaluated only on CoVoST 2 test sets; long-form prefill latency/memory is not benchmarked (`:556`), where 50 Hz Base adapter would hit context/VRAM walls.
- **Unmatched adapter capacity & CTC training**: Base (28.35M) and WLQ-former (33.09M) have ~20–25M fewer parameters than Conv/CIF/CTC (53.55–56.50M, Table 2), and the CTC/CIF modules were trained jointly with 0.1 auxiliary weight rather than pre-trained on large-scale ASR as in `wu2023-speechllama`.

### Leads worth fetching
- **SLM** (Wang et al., 2023, IEEE ASRU) — cited (`:55`) for frozen SFM+LLM sufficiency.
- **LLaST** (Chen et al., 2024, Findings of ACL) — Whisper+Llama ST with LoRA (`:597`).
- **BLSP-KD** (Wang et al., 2024, arXiv:2405.19041) — knowledge-distillation alignment extension of `wang2023-blsp` (`:586`).
- **Ma et al. (2024)** (*An Embarrassingly Simple Approach for LLM with Strong ASR Capacity*, arXiv:2402.08846) — simple linear projector baseline (`:591`).
