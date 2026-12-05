**Source:** *Revisiting Direct Speech-to-Text Translation with Speech LLMs: Better Scaling than CoT Prompting?* — [PDF](https://arxiv.org/pdf/2510.03093) · [arXiv](https://arxiv.org/abs/2510.03093)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Tests whether CoT's advantage over Direct S2TT persists as pseudo-labeled S2TT data scales, finding that CoT saturates early and degrades ASR while Direct scales monotonically; the authors also claim, without measuring it, roughly half the computational resources.

**Read:** Full paper — Abstract & §1 Introduction (`extract/pareras2026-revisiting-direct/html/2510.03093.md:7-36`), §2 Methodology (`:37-68`), §3 Experimental Setup & Table 1 (`:69-190`), §4 Results & Table 2 (`:191-265`), §5 Conclusions (`:266-273`), References (`:278-305`), plus prompt templates extracted from Figure 2 SVGs (`html/figures/028a5832...svg`, `00d31a88...svg`).

### Claims and evidence

- **Architecture & 2-stage training (`extract/pareras2026-revisiting-direct/html/2510.03093.md:47-51`, `:183-189`):** Uses **discrete speech units (DSUs)** from `mHuBERT-base-25Hz` (11th layer, 500 k-means centroids) appended to the vocabulary of `salamandraTA-7B-Instruct` (a 7B translation-specialist LLM for 35 European languages). Stage 1 (1 epoch, seq len 1024 packed, LR $7\times 10^{-5}$) freezes the LLM and trains only the expanded embedding layer on ASR speech tokens; Stage 2 (1 epoch, seq len 2048 unpacked, LR $4\times 10^{-5}$) fine-tunes the entire LLM on ASR + T2TT + S2TT + scaled `S2TT_pl`.
- **Pseudo-labeled scaling setup (Table 1, `:43`, `:73-157`):** 6 languages (`ca, de, en, es, fr, it`; 30 directions). Base training has ~54.9k h ASR (CV 21.0 ~6k h + MLS ~48.9k h, of which 46,422h is `en`; 610M tgt tokens), Wikimedia T2TT (134M tgt tokens), and ~2.23k h real S2TT (Europarl-ST + CoVoST 2; 48M tgt tokens). Pseudo-labeled `S2TT_pl` translates all CV 21.0 utterances into the other 5 languages using `salamandraTA-7B-Instruct`, filtered with BLASER 2.0 QE $\ge 3.75$ and GlotLID v3 $p_e \ge 0.5$ (~30.1k repeated hours, 384M tgt tokens). Independent runs at 0%, 20%, 40%, 60%, 80%, 100% of `S2TT_pl` compare `Direct_augXX`, `CoT_augXX` (transcription loss masked on `S2TT_pl`), and `CoT†_augXX` (transcription loss included on `S2TT_pl`).
- **Baseline (0% `S2TT_pl`) confirms large initial CoT advantage (Table 2, FLEURS, `:193-230`):** `CoT_Base` beats `Direct_Base` by ~5 BLEU / ~7 XCOMET-XL on average:
  - `x→x`: **26.39 vs 21.04 BLEU** (+5.35), **88.0 vs 80.6 xCOMET** (+7.4)
  - `x→en`: **29.76 vs 22.80 BLEU** (+6.96), **87.2 vs 79.7 xCOMET** (+7.5)
  - `en→x`: **33.24 vs 30.32 BLEU** (+2.92), **88.6 vs 86.0 xCOMET** (+2.6) — narrowest gap because `en` has 46.4k h ASR (`:264`).
- **Direct scales monotonically; CoT peaks at 20% and degrades (Figs. 3a & 4, `:234`, `:262-265`):** Both `CoT_aug` and `CoT†_aug` peak at **20% `S2TT_pl`** and then steadily decline through 100%, whereas `Direct_aug` improves monotonically up to `Direct_aug100`. However, **negative/nuanced result:** even at 100% `S2TT_pl`, `CoT_aug20` and `CoT†_aug20` peaks remain higher than `Direct_aug100` on average; only on `ca→x` (largest `S2TT_pl` source at 8,875h) does `Direct_aug100` nearly match `CoT_aug20` (`:234`, `:264`).
- **Mechanism — CoT degrades ASR WER as pseudo-ST scales (Fig. 3b, `:236`, `:260`):** `Direct_aug` maintains stable ASR WER across all scales, whereas `CoT_aug` degrades WER by up to **+7.4% relative** and `CoT†_aug` by up to **+13% relative** vs. their baselines, mirroring the S2TT drop. Masking transcription loss (`CoT_aug`) reduces but does not fix the WER regression (authors hypothesize it reduces the effective ASR task ratio by turning `S2TT_pl` into speech-conditioned T2TT). T2TT stays stable (~ +2 xCOMET) for all three, with Direct slightly lower (`:238`).
- **Efficiency (`:270`):** The authors state that Direct "requires roughly half the computational resources of CoT" and is simpler to implement; the paper reports no token counts or timings. That the saving comes from skipping the intermediate transcript is our inference.

### What it means for our survey

- **Data-regime crossover hypothesis:** CoT's standard +5 BLEU / +7 xCOMET advantage over Direct is largely a **low-S2TT-data** effect (exploiting abundant ASR + T2TT). When pseudo-labeled S2TT scales up (especially for high-volume source languages like `ca` here), Direct closes most of the gap with half the inference tokens and without destabilizing ASR.
- **Training-mixture fragility of CoT:** Naively scaling multi-target pseudo-ST with CoT hurts ASR (+7.4% to +13% relative WER) and drags down S2TT, whether or not the intermediate transcript receives loss. Any CoT recipe at scale must actively manage task/utterance repetition and ASR/T2TT ratios.

### What it does not show

- **Discrete tokens, not continuous ASR encoders:** Uses frozen `mHuBERT-base-25Hz` + 500-centroid k-means DSUs (`:51`). Whether continuous speech encoders + projectors (Whisper/Conformer → MLP/Q-Former → LLM) exhibit the same CoT saturation or ASR degradation under scaling is untested.
- **Direct never actually surpasses CoT:** Even at 100% `S2TT_pl` (384M tokens), `Direct_aug100` remains below `CoT_aug20` on average (`:234`, `:268`); the crossover is extrapolated, not observed.
- **Repetition confound:** Each Common Voice utterance is repeated 5× across target languages in `S2TT_pl` (text `:157` says "six times", Table 1 `:75` says "five target languages") within a fixed 1-epoch schedule and un-rebalanced ASR/T2TT mixture. CoT's post-20% degradation could stem from utterance repetition and task-ratio drift rather than an intrinsic scaling ceiling of CoT.
- **Missing numbers & unreported benchmark:** Main scaling curves (Figs. 3–4) lack a companion numerical table, and CoVoST 2 is listed as an evaluation benchmark in §3.1 (`:73`) but omitted from §4 results.
- **Metadata note:** Extract (`:5`) lists the 5th author as **Javier Hernando** (not Javier Iranzo-Sánchez).

### Leads worth fetching

- **Du et al. (2025)**, *Making LLMs Better Many-to-Many Speech-to-Text Translators with Curriculum Learning* (ACL 2025, `10.18653/v1/2025.acl-long.610`) — cited for E2E surpassing cascade and curriculum schedules (`:285`).
- **Chen et al. (2024)**, *LLaST: Improved End-to-End Speech Translation System Leveraged by Large Language Models* (Findings of ACL 2024) — cited for adapting translation-tuned LLMs to speech (`:281`).
- **Du et al. (2024)**, *CoT-ST: Enhancing LLM-based Speech Translation with Multimodal Chain-of-Thought* (arXiv:2409.19510) — cited for CoT S2TT (`:284`).

## 2026-12-04 — fable-5.2 (correction to the entry above)

**Read:** §5 Conclusions only (`extract/pareras2026-revisiting-direct/html/2510.03093.md:266-273`).

The entry's **Purpose** line and its **Efficiency** bullet were reworded in this correction, so their text is not 4-neon's: the original presented the halved cost as a finding, while the paper only asserts "roughly half the computational resources of CoT" (`:270`) and reports no token counts or timings. "Our inference" in that bullet is this correction's. "Half the inference tokens" under *What it means for our survey* is 4-neon's wording and restates the same unmeasured claim.
