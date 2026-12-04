**Source:** *MCAT: Scaling Many-to-Many Speech-to-Text Translation With MLLMs to 70 Languages* — [PDF](https://arxiv.org/pdf/2512.01512) · [arXiv](https://arxiv.org/abs/2512.01512)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Evaluate a parameter- and data-efficient many-to-many S2TT MLLM (frozen Whisper-large-v3 + Q-Former/Pooling/MLP compressing 30 s to 30 tokens + GemmaX2-9B / Gemma3-27B with LoRA) using ASR→SMT→SRT curriculum learning and single-pass transcribe-then-translate (CoT/SRT) decoding across 70 languages.

**Read:** Full paper — Abstract, Sections I–VI, Limitations, Appendix A–C (Tables I–XVI, Figures 1–7) (`extract/du2026-mcat/html/2512.01512.md:1-685,751-1025,1070-1864`; skipped only middle rows of the 70-language inventory Table V).

### Claims and evidence

- **Architecture and extreme 25× compression:** Frozen Whisper-large-v3 encoder (~635M, 30 s padded mel → 1500×1280) → trainable Speech Adapter (~80.6M for 9B / ~85.2M for 27B) consisting of Q-Former (150 queries, `D_q=768`) + 5× average pooling (**30 tokens** per 30 s clip, i.e., **1 Hz**, 25× shorter than Qwen-Audio's 750 tokens) + MLP → frozen LLM (GemmaX2-9B or Gemma3-27B-it) with LoRA (`r=16, \alpha=32`, 8.9M / 18.7M params) trained only in the SRT stage (`extract/du2026-mcat/html/2512.01512.md:157-285,485,499-558`). Total trainable parameters: **89.5M** (MCAT-Small-9B, 28 langs) and **103.9M** (MCAT-Large-27B, 70 langs) (`extract/du2026-mcat/html/2512.01512.md:542-551`).
- **Four-phase curriculum & data balancing (single-pass SRT / CoT decoding):** Uses minimalist tags (`<|eng|><|deu|>`) so the model outputs `transcription <|src|><|tgt|> translation` in one autoregressive pass (`extract/du2026-mcat/html/2512.01512.md:66,322-377`). Training sequence (`extract/du2026-mcat/html/2512.01512.md:395-475,1610-1658`):
  1. Progressive ASR pretraining (`2 → 28 → 44 → 70` languages; ~3500 h Common Voice 22 + ~617.7 h FLEURS train).
  2. Balanced ASR fine-tuning (capped at 10,000 samples/language).
  3. SMT (audio + gold transcript → translation, 617.7 h FLEURS) then SRT (audio → transcript + translation, 617.7 h FLEURS; <10 h S2TT/lang avg).
  4. Balanced SRT fine-tuning (capped at 100 samples/direction).
  Training takes 3 days (9B) or 7 days (27B) on 8× A100 GPUs (`extract/du2026-mcat/html/2512.01512.md:489`).
- **Many-to-Many FLEURS results (Table VI COMET ↑; Table XVI spBLEU ↑):** Evaluated on 9 representative source languages (`ara, cmn, eng, ind, jpn, kor, tha, tur, vie`) × 27 or 69 targets (`extract/du2026-mcat/html/2512.01512.md:1086-1237,1715-1862`):
  - **9×27 COMET avg:** MCAT-Large-27B **81.3**, MCAT-Small-9B **80.8**, vs. cascaded Whisper-Large-V3 + NLLB-200-3.3B **80.3**, Whisper + LLaMAX3-8B **78.5**, and E2E SeamlessM4T-V2-Large **72.4** (`extract/du2026-mcat/html/2512.01512.md:1107-1167`).
  - **9×69 COMET avg:** MCAT-Large-27B **81.5** vs. cascaded Whisper + NLLB-200-3.3B **80.5**, Whisper + LLaMAX3-8B **77.6**, SeamlessM4T-V2-Large **73.2** (`extract/du2026-mcat/html/2512.01512.md:1183-1231`).
  - **Important metric divergence (COMET vs. spBLEU, Appendix B & Table XVI):** On 9×69 **spBLEU**, cascaded Whisper + NLLB-200-3.3B **beats** MCAT-Large-27B (**21.0 vs. 20.1**, winning 8/9 source languages, losing only `eng` 30.1 vs. 30.3) (`extract/du2026-mcat/html/2512.01512.md:1594,1812-1860`). On 9×27 spBLEU, MCAT-Small-9B is 21.7 vs. Whisper+NLLB 21.6 and MCAT-Large-27B 21.3 (`extract/du2026-mcat/html/2512.01512.md:1736-1796`). Authors attribute NLLB's higher spBLEU / lower COMET to literal n-gram alignment vs. LLM paraphrasing (`extract/du2026-mcat/html/2512.01512.md:1594`).
  - **Authors' no-forgetting claim on language expansion (different direction sets, no before/after on the original directions):** MCAT-Large-27B averages 81.3 COMET on 9×27 and 81.5 on 9×69 (`extract/du2026-mcat/html/2512.01512.md:1284`). Across all 4,830 (`70×69`) directions, 4,037 pairs exceed 70 COMET (2,203 ≥ 80; 793 < 70) vs. SeamlessM4T-V2-Large's 215 ≥ 80 and 1,896 < 70 (Table IX, `extract/du2026-mcat/html/2512.01512.md:1342-1346,1362`).
- **Eng→27 & Eng→69 FLEURS vs. MLLMs (Table VIII & Fig. 5):**
  - **Eng→27 COMET avg:** MCAT-Large-27B **86.3**, MCAT-Small-9B **85.9**, beating Qwen3-Omni-30B-A3B-Instruct **85.0**, SeamlessM4T-V2-Large **84.3**, ZeroSwot-Large **80.2**, Qwen2.5-Omni-7B **73.8**, Step-Audio-2-mini **67.8** (`extract/du2026-mcat/html/2512.01512.md:1290-1306`). Note: Qwen3-Omni still beats MCAT-Large on several high-resource targets (`ara` 86.6 vs 86.1, `cmn` 88.3 vs 87.2, `fra` 87.3 vs 86.3, `ind` 90.9 vs 90.2, `jpn` 90.8 vs 90.4, `kor` 89.7 vs 88.5, `tha` 88.8 vs 87.7, `vie` 88.5 vs 87.8), while MCAT wins the average primarily on low-resource targets where Qwen3-Omni drops (`heb` 87.2 vs 73.9, `mya` 85.0 vs 71.9, `lao` 83.1 vs 80.2, `tgl` 83.3 vs 80.1) (`extract/du2026-mcat/html/2512.01512.md:1296-1306,1324`).
  - **Eng→69:** MCAT-Large beats SeamlessM4T-V2-Large in **55/69** directions, lagging on low-resource targets weak in Gemma3-27B (e.g., `amh`, `cym`) (`extract/du2026-mcat/html/2512.01512.md:1328`).
- **Ablation study on FLEURS `eng→11` COMET (MCAT-Small-9B, Table X):** Baseline **86.6** (`extract/du2026-mcat/html/2512.01512.md:1374-1406`):
  - `w/o ASR`: **49.1 (-37.5)** — catastrophic collapse; ASR pretraining is load-bearing.
  - `w/o SRT`: **76.7 (-9.9)** — SRT activation is essential.
  - `w/o Balance`: **86.1 (-0.5)** — modest but consistent gain.
  - `w/o SMT`: **86.4 (-0.2)** — very small quality delta (authors note faster convergence).
  - `w/o LLM LoRA` (frozen LLM + adapter only): **86.5 (-0.1)** — nearly full performance from adapter-only training.
  - `+ Beam Search 5` (vs. greedy): **87.6 (+1.0)** — larger than SMT, Balance, or LoRA.
- **Bottleneck analyses (ASR & MT ceilings, source-target asymmetry):**
  - MCAT-Small-9B's ASR WER/CER on FLEURS is still quite high on non-English languages (e.g., `eng` 14.7, `kor` 19.5, `ind` 22.5, `jpn` 29.6, `vie` 29.6, `tha` 32.0, `tur` 32.2, `cmn` 32.3, `ara` 45.2; Table VII, `extract/du2026-mcat/html/2512.01512.md:1255-1263`).
  - Low-resource languages (`mya`, `amh`, `khm`) score high as *target* languages but very poorly as *source* languages because ASR data scarcity limits speech decoding (`extract/du2026-mcat/html/2512.01512.md:1370-1372`).
  - S2TT COMET correlates strongly with the underlying LLM's text MT COMET (Figure 4, `extract/du2026-mcat/html/2512.01512.md:1270-1276`).
- **Data scaling on CoVoST-2 (`eng→7` COMET, Table XI):** Scaling English S2TT data ~57× from FLEURS (7.5 h) to CoVoST-2 (429.6 h) raises MCAT-Small-9B from **81.7 → 85.6** (+3.9 COMET) (`extract/du2026-mcat/html/2512.01512.md:1418-1466`).
- **Inference speed (Table XII, 1,000 samples, single A100 BF16, vLLM dynamic batching, beam=1):** MCAT-Small-9B **96 s** (**3.37× faster** than Qwen2.5-Omni-7B's **323 s**); MCAT-Large-27B **182 s** (**1.77× faster** than Qwen2.5-Omni-7B despite 4× more params) (`extract/du2026-mcat/html/2512.01512.md:1471-1530`). Beam 5 with HuggingFace Transformers slows MCAT-Small-9B from 154 s → 226 s and MCAT-Large-27B from 304 s → 415 s (`extract/du2026-mcat/html/2512.01512.md:1495-1525`).

### What it means for our survey

- **Q-Former + pooling enables 1 Hz (30 tokens / 30 s) speech compression** — 12.5× fewer tokens than Voxtral and 25× fewer than Qwen2-Audio/Qwen2.5-Omni — yielding 1.77×–3.37× wall-clock vLLM speedups even while generating *both* transcript and translation (CoT/SRT) in one pass.
- **Frozen encoder + frozen LLM (or tiny LoRA) suffices when the LLM already has strong MT:** Adapter-only (`w/o LLM LoRA`) loses just 0.1 COMET (86.5 vs. 86.6), showing that unlocking an LLM's latent multilingual MT via ASR-first alignment requires ~85–104M trainable params and <10 h S2TT/language.
- **SRT (single-pass CoT) is the dominant operational mechanism, not direct S2TT:** MCAT generates `transcript <|src|><|tgt|> translation`, which leverages the LLM's text-MT pathway. Its failure modes split cleanly into **source-side ASR bottleneck** (high non-English WER, low-resource source collapse) and **target-side LLM MT ceiling** (languages where Gemma3-27B < 70 COMET on FLORES).
- **Metric sensitivity in E2E vs. Cascade:** On 9×69 FLEURS, MCAT beats Whisper+NLLB on COMET (+1.0) while *losing* on spBLEU (-0.9), reinforcing that neural vs. lexical metrics can flip the E2E-vs-cascade ranking.

### What it does not show

- **No matched-backbone cascade baseline:** Never compares MCAT-Small/Large against `Whisper-large-v3 (full ASR) + GemmaX2-9B / Gemma3-27B (text MT)`. Given MCAT's relatively high non-English ASR WER (Table VII: e.g., 14.7% En, 32.3% Zh, 45.2% Ar), a cascade with full Whisper-large-v3 ASR + Gemma3-27B might substantially beat MCAT!
- **No direct (non-CoT) S2TT ablation or compression-ratio ablation:** Does not test whether 30 tokens hurts *direct* S2TT vs. SRT, nor compare 30 vs. 150 vs. 375 vs. 750 tokens (Q-Former/pooling ablation is absent), nor test whether 30 tokens causes information loss on dense 25–30 s utterances (FLEURS averages 12.3 s, Table XIII).
- **Train-test domain overlap:** MCAT trains on FLEURS `train` (all 70 languages) and evaluates primarily on FLEURS `test`, whereas baselines (SeamlessM4T, Qwen3-Omni, Whisper+NLLB) are not fine-tuned on FLEURS train — a substantial in-domain advantage.
- **Hard 30 s utterance limit:** Fixed Whisper 30 s window with no chunking strategy for long-form audio.
- **Ablations only on `eng→11`:** Table X ablations (ASR, SMT, SRT, Balance, LoRA, Beam) do not test non-English source languages (`X→Y`) where ASR and data balancing matter most.

### Leads worth fetching

- `du2025-llmsrt` (Du et al., ACL 2025, *Making LLMs Better Many-to-Many Speech-to-Text Translators with Curriculum Learning*) — the 15-language ACL 2025 predecessor to MCAT.
- `xu2025-qwen3omni` (Xu et al., 2025, arXiv:2509.17765, *Qwen3-Omni Technical Report*) — strongest competing open multimodal LLM baseline in Table VIII (85.0 COMET on Eng→27).
- `tsiamas2024-zeroswot` (Tsiamas et al., Findings of ACL 2024, *Pushing the Limits of Zero-shot End-to-End Speech Translation*) — zero-shot E2E S2TT baseline.
- `cui2025-gemmax2` (Cui et al., 2025, arXiv:2502.02481, *Multilingual Machine Translation with Open Large Language Models at Practical Scale*) — GemmaX2-9B MT backbone.
