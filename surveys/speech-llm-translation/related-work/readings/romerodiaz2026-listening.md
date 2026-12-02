**Source:** *Listening or Reading? Evaluating Speech Awareness in Chain-of-Thought Speech-to-Text Translation* — [PDF](https://www.isca-archive.org/interspeech_2026/romerodiaz26_interspeech.pdf)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Directly tests the core assumption behind CoT Speech-LLM translation — whether the LLM actually attends to speech tokens during translation or merely behaves like a cascade reading its own transcript — and evaluates two training interventions (`DUAL` and `NOISY`).

**Read:** Full paper — Abstract & §1 Introduction (`extract/romerodiaz2026-listening/romerodiaz2026-listening.md:15-30`), §2 Methodology (`:31-76`), §3 Experimental Setup (`:77-115`), §4 Results, Tables 1–2 (`:116-149`), §5 Conclusions (`:150-157`), §6–§8 Disclosure & References (`:162-200`), plus Figures 2 & 3 (`_page_2_Figure_0.jpeg`, `_page_2_Figure_2.jpeg`).

### Claims and evidence

- **Architecture & controlled setup (`extract/romerodiaz2026-listening/romerodiaz2026-listening.md:37-43`, `:81-114`):** `salamandraTA-7B-Instruct` + frozen `mHuBERT-base-25Hz` + 500-centroid k-means DSUs (mapped to PUA Unicode chars); embedding adaptation on speech-only DSUs, then full-LLM SFT (16.7k steps, batch 256, max LR $10^{-5}$). Trained on En→{CA, DE, ES, FR, IT, PT} using >10k h En ASR (CV 21.0 + VoxPopuli + 8k h MLS), ~500h S2TT (CoVoST 2 + Europarl-ST), and 50k T2TT pairs/lang reused from S2TT to avoid data-quality confounds (`:98-102`). Compares three training configurations under `CoT` (multi-turn chatml retaining speech in context) vs. `self-CASCADE` (text-only second pass):
  - `BASE`: 100% CoT S2TT.
  - `DUAL`: 25% CoT + 75% Direct S2TT.
  - `NOISY`: CoT with 25% of training transcripts corrupted via Gemini-2.0-Flash (fluent, length-matched, semantically divergent span replacement; transcript loss excluded on corrupted samples) (`:43`, `:55`).
- **Standard CoT barely attends to speech (Value Zeroing attribution via `inseq`, `:47-49`, `:129`, Fig. 2):** Averaged across all 32 layers during translation, speech-token contribution in `BASE` is **0.0228 ± 0.0005** (~2.3%, near zero outside an unexplained layer-4 spike), meaning CoT overwhelmingly reads its transcript and prior target tokens. `DUAL` increases mean speech attribution to **0.035 ± 0.001** (~1.54×) and `NOISY` to **0.051 ± 0.002** (~2.24×), mostly in mid-late layers (layers 17–28).
- **Standard CoT inherits cascade-level error propagation; `NOISY` recovers from audio (`:53-71`, `:131`, Fig. 3):** Under 2.5%–30% controlled fluent transcript corruption (evaluated via $\Delta$XCOMET-XL vs. GT transcript):
  - `BASE`: CoT degrades at nearly the same rate as `self-CASCADE` (at 30% noise, $\Delta$xCOMET $\approx -45$ for CoT vs. $\approx -51$ for CASCADE).
  - `DUAL`: moderately shallower slope (at 30% noise, $\approx -32$ CoT vs. $\approx -48$ CASCADE).
  - `NOISY`: dramatically smaller drop (at 30% noise, $\approx -15$ CoT vs. $\approx -40$ CASCADE), demonstrating active audio-grounded error recovery while still relying primarily on the transcript (`:131`).
- **Prosody awareness on CONTRAPROST (Global score with 0.5 tie credit, En→{DE, ES}, Table 1, `:75`, `:116-126`, `:133-146`):**
  - `BASE`: CASCADE **15.33** (DE 16.82, ES 13.84) vs. CoT **16.62** (DE 17.76, ES 15.47) (+1.29).
  - `DUAL`: CASCADE **15.37** vs. CoT **16.67** (+1.30 — **null gain** over `BASE-CoT`).
  - `NOISY`: CASCADE **15.42** vs. CoT **17.65** (DE 18.64, ES 16.66) (+2.23 over CASCADE, +1.03 over `BASE-CoT`).
- **General translation quality on FLEURS (XCOMET-XL, En→6 langs, Table 2, `:135-148`):**
  - `BASE`: CASCADE **87.03** vs. CoT **86.72** (standard CoT slightly *underperforms* self-cascade by −0.31).
  - `DUAL`: CASCADE **89.01** vs. CoT **89.02** (**+2.30** over `BASE-CoT`, highest overall quality; ties CASCADE).
  - `NOISY`: CASCADE **87.47** vs. CoT **87.84** (+1.12 over `BASE-CoT`; beats self-cascade by +0.37).

### What it means for our survey

- **Decisive empirical falsification of naive CoT's "free prosody / error-recovery" premise:** Without explicit training interventions, CoT S2TT acts as a single-model cascade — speech attribution is ~2.3%, error propagation matches self-cascade, prosody gains are marginal (+1.29 on CONTRAPROST), and clean FLEURS quality is slightly *worse* than self-cascade (86.72 vs. 87.03).
- **Complementary training interventions:** Mixing Direct + CoT (`DUAL`, 75%/25%) gives the largest clean-quality jump (+2.30 xCOMET) with modest speech-awareness gains, whereas **corrupted-transcript CoT training (`NOISY`, 25% corrupted, ASR loss masked)** is the key mechanism for forcing acoustic fallback, cutting 30%-corruption degradation by ~3× and boosting prosody sensitivity without hurting clean FLEURS quality. Combining `DUAL + NOISY` is an immediate, cheap design recommendation to test.

### What it does not show

- **Discrete k-means bottleneck:** Like `pareras2026-revisiting-direct`, uses frozen `mHuBERT-base-25Hz` quantized into 500 k-means DSUs (`:81`), which likely discards fine-grained prosodic/acoustic cues before the LLM sees them (explaining low absolute CONTRAPROST scores of 15–18%). Whether continuous ASR-encoder embeddings + projector exhibit the same ~2.3% speech attribution under CoT remains untested.
- **No Direct-inference comparison:** `DUAL` is trained with 75% Direct S2TT, yet Direct inference is never evaluated on FLEURS or CONTRAPROST alongside CoT and CASCADE.
- **Uncombined interventions & narrow scope:** `DUAL + NOISY` is left to future work (`:154`); experiments cover only English source (En→6 European languages) with ~500h S2TT; even in `NOISY`, speech attribution is still only 5.1% (0.051).
- **Metadata note:** Extract (`:7`) has 6 authors — **Javier Hernando** and **Cristina España-Bonet** are missing from `papers.yaml`.

### Leads worth fetching

- **Tsiamas et al. (2024)**, *Speech is more than words: Do speech-to-text translation systems leverage prosody?* (WMT 2024, `aclanthology.org/2024.wmt-1.119/`) — introduces the CONTRAPROST prosody-contrastive ST benchmark (`:177`).
- **Ambilduke et al. (2025)**, *From Tower to Spire: Adding the Speech Modality to a Translation-Specialist LLM* (Findings of EMNLP 2025, `aclanthology.org/2025.findings-emnlp.1071/`) — DSU-to-translation-LLM (Tower → Spire) architecture (`:196`).
- **Gállego et al. (2025)**, *Speech-to-Text Translation with Phoneme-Augmented CoT: Enhancing Cross-Lingual Transfer in Low-Resource Scenarios* (Interspeech 2025, pp. 31–35) — phoneme-augmented CoT for low-resource S2TT (`:197`).
- **Mohebbi et al. (2023)**, *Quantifying Context Mixing in Transformers* (EACL 2023) — Value Zeroing attribution method (`:180`).
