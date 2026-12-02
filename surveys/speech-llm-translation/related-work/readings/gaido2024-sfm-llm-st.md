**Source:** *Speech Translation with Speech Foundation Models and Large Language Models: What is There and What is Missing?* — [PDF](https://arxiv.org/pdf/2402.12025) · [arXiv](https://arxiv.org/abs/2402.12025)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Establish the architectural taxonomy and early-2024 baseline of SFM+LLM speech-to-text translation.  
**Read:** Abstract, §1, §2.1–2.2, §3 (`extract/gaido2024-sfm-llm-st/html/2402.12025.md:1-140`).

### Claims and evidence
- **5-block architectural abstraction** (`:53`, Table 1 `:33-45`): Every surveyed SFM+LLM ST system (9 papers through early 2024: LST, SALM, Speech-LLaMa, COSMIC, SLM, SALMONN, LLM-ST, Qwen-Audio, Conformer-LLaMa) decomposes into: (1) SFM encoder, (2) Length Adapter (LA) compressing temporal frames, (3) Modality Adapter (MA) projecting into the LLM embedding space, (4) Prompt-Speech Mixer (PSMix) combining prompt and speech embeddings, and (5) LLM decoder.
- **No controlled component comparisons existed in early 2024** (`:57`, `:61`, `:65`, `:69`, `:73`): Almost every paper swapped SFM, LA, MA, LLM, data, and tasks simultaneously; 4 of 9 used private SFMs and 4 used private/mixed training data (`:57`, `:97`).
- **Length adapters observed** (`:61`, Table 1): Conv1D downsampling (LST), 2×Conformer 4× downsample (SALM), CTC compression vs blank filtering (Speech-LLaMa — CTC compression beat blank filtering), random 75% vector dropping (SLM), window-level Q-Former (SALMONN), stacking 4 consecutive frames (Conformer-LLaMa).
- **Modality adapter vs LLM finetuning tradeoff** (`:65`): When the LLM is full-finetuned (LLM-ST, Qwen-Audio), an explicit MA can be omitted; when SFM and LLM are frozen, MA is necessary.
- **LLM adaptation helps, but confounded** (`:105`): 6/9 adapt the LLM (2 full FT, 4 LoRA); Wu et al. (2023) report ~1.5 BLEU average gain from LoRA across 13 CoVoST2 pairs, though in-domain data confounds adaptation with domain shift.
- **Evaluation and language blind spots** (`:109`, `:113`, `:125`): Every early paper was English-centric (either X→En or En→X, mostly de/zh), evaluated mainly on BLEU (only 1/9 reported COMET), despite BLEU penalizing less-literal LLM translations.

### What it means for our survey
Supplies the canonical 5-block vocabulary (`SFM`, `LA`, `MA`, `PSMix`, `LLM`) and the 2024 baseline of open questions that 2025–2026 work (`verdini2025-connect`, `papi2026-hearing`, `pareras2026-revisiting-direct`, `du2026-mcat`) directly tests.

### What it does not show
No new experiments; predates 2024–2026 controlled ablations, CoT-vs-direct scaling studies, omni/native multimodal LLMs, and many-to-many SpeechLLMs.

### Leads worth fetching
Already in our manifest: `wu2023-speechllama`, `huang2023-industrial`, `verdini2025-connect`, `papi2026-hearing`.
