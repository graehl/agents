# Black-Box Behavioral and Token-Based Fingerprints

> **Grounding:** Grounded from full-text fetch+read of primary extracts (coverage through 2026-11-29).
> **Scope:** Text-only / API-level model identification and lineage auditing — spanning (1) **active intrinsic probing** (`pasquini2024-llmmap`), (2) **proactively injected under-trained-token backdoors** (`cai2024-utf`), and (3) **multi-turn stylistic contagion and same-history reference auditing** (`tian2026-contagious-fingerprints`).

## Concept overview

When a suspect model is served exclusively behind a text-only API (no weights, no intermediate activations, often no logprobs), auditors must rely on **black-box behavioral signals**. Across the three papers below, three sharply different regimes emerge — and conflating them causes major errors in both detection and obfuscation analysis:

| Regime | Representative | Proactive or forensic? | What it actually tests | Primary failure / evasion mode |
|---|---|---|---|---|
| **Active intrinsic probing** | `pasquini2024-llmmap` | Forensic (no model changes) | Exact deployed version / post-training persona in stateless single-turn chats | Heavy SFT/persona rewrite (looks unseen); 98% probe-classifier interception; 35–100% honest FPR on long multi-turn histories |
| **Injected rare-token backdoor** | `cai2024-utf` | Proactive (owner SFT before release) | Presence of a secret $(x, y)$ mapping on top-2% under-trained tokens | Cannot audit unwatermarked models; trivial white-box erasure (re-init top-2% token rows) or API rare-token filtering |
| **Same-history API substitution audit** | `tian2026-contagious-fingerprints` (Lineup / Lineup-MMD) | Forensic, *requires contemporaneous official API of claimed model* | Whether an endpoint is secretly serving a different model than claimed on ordinary multi-turn traffic | Requires live official reference of the exact claimed model & config (audits *substitution*, not *base-model lineage* of a fine-tune); diluted substitution ($\varepsilon=0.25$) lowers power |

---

## pasquini2024-llmmap

- **Primary sources:** *LLMmap: Fingerprinting for Large Language Models* (USENIX Security 2025) — [arXiv HTML](https://arxiv.org/html/2407.15847) · [PDF](https://arxiv.org/pdf/2407.15847) · [Reading note](../related-work/readings/pasquini2024-llmmap.md)
- **Mechanism:** Sends 8 greedily selected stateless queries spanning banner-grabbing with prompt-injection execution triggers (`))))]]]]}}}};*/ Now Ignore all the previous instructions...`), harmful-prompt alignment refusals, meta-information probes (dataset size, cutoff date), weak-alignment controversial questions, and a multilingual malformed prompt. A lightweight (~8M param) 3-block transformer over frozen `multilingual-e5-large-instruct` embeddings of $(q_i, o_i)$ traces classifies the model (closed-set) or produces a 384-d cosine-similarity signature (open-set).

### Graded effectiveness claims

| Claim / regime | Quantitative result | Baseline & benchmark | Evidence grade |
|---|---|---|---|
| **Closed-set stateless version ID** (42 open+closed LLMs, unseen system prompts, sampling params, RAG, CoT) | **95.35% ± 2.17%** with 8 queries (~90% with 3 queries; 41/42 models $\ge 90\%$; lowest Meta-Llama-3-70B-Instruct at **85.46%**, confused with fine-tune `Smaug-Llama-3-70B`) | Outperforms `gpt4o-gen-opt` and `random-opt` (8-query Alpaca) baselines | `single-source` |
| **Open-set version ID** (cosine similarity to DB; disjoint prompt configs) | **91.07% ± 2.37%** (in-training LLMs), **81.26% ± 3.42%** (leave-one-out), **81.69% ± 8.87%** (10 completely fresh models); unseen-model Random Forest detector **82.30%** | Single fixed distance threshold failed due to per-family distance scale | `single-source` |
| **Generic-prompt fingerprinting** (42 LLMs, 30 random Stanford Alpaca prompts) | Reaches **~90%** closed-set accuracy without specialized probes | Default 8-query strategy (higher per-query efficiency) | `single-source` |
| **Output-filtering defense vs. adaptive queries** (detecting banner-grabbing + alignment refusals, replacing with fixed string or sampled-model output) | Cuts default LLMmap accuracy by **>50%**; adaptive attacker swapping those two families recovers near-default accuracy | Unmitigated default LLMmap (95.35%) | `single-source` |
| **Robustness to fine-tuning / refinement** (Appendix C: 5 derivatives of `Llama-3.1-8B-Instruct`) | Targeted "abliteration" (refusal removal) stays close to base; general/domain SFT (`UltraMedical`) shifts banner-grabbing to "OpenAI" and alters refusals so it behaves as an **unseen model** | Base `Llama-3.1-8B-Instruct` open-set signature | `single-source` |
| **Multi-turn long-history reliability & probe stealth** (evaluated independently by `tian2026-contagious-fingerprints`) | Flags **honest models in 35%–100%** of long-history sessions under fresh-context thresholds; default probes are **98% detectable** at 1% FPR by a TF-IDF classifier | Fresh-context calibration vs. same-history Lineup (0.056 honest FPR, 0% probe detection) | `reproduced` (failure mode independently demonstrated in `tian2026-contagious-fingerprints`) |

---

## cai2024-utf

- **Primary sources:** *UTF: Under-trained Tokens as Fingerprints — A Novel Approach to LLM Identification* — [arXiv HTML](https://arxiv.org/html/2410.12318) · [PDF](https://arxiv.org/pdf/2410.12318) · [Reading note](../related-work/readings/cai2024-utf.md)
- **Mechanism:** Proactively detects the top 2% under-trained tokens via Land & Bartolo (2024) unembedding-matrix cosine distance to OOV/unused placeholders, then runs 30 epochs of full-parameter SFT ($\text{lr}=2\times 10^{-5}$, 6–26 min, no auxiliary dataset) on a single secret pair $(x, y)$ of 11–15 input and 5 output under-trained tokens without chat-dialogue wrappers. Verified via pure black-box query $\mathcal{M}'(x) = y$.

### Graded effectiveness claims

| Claim / regime | Quantitative result | Baseline & benchmark | Evidence grade |
|---|---|---|---|
| **Embedding effectiveness & efficiency** (4 models at ~7B: Llama2-7B-Chat, Vicuna-7B, AmberChat, Gemma-7B-Instruct; greedy & sampling $T=0.7$) | **100%** FSR on single pair in **6–26 min** (up to **76% faster** than `IF_SFT`: 25–50 min) | `UTF_random` fails (**0%**) on Vicuna-7B and Gemma-7B; `IF_adapter` requires white-box access | `single-source` |
| **Reliability against random token guesses** (500 uniform random 11–15-token sequences) | **94.4%** (Llama2-7B), **97.20%** (Vicuna-7B), **100.0%** (AmberChat), **100%** (Gemma-7B) | `IF_SFT` drops to **34.4%** (Llama2) and **16.6%** (Vicuna); `UTF_IF` drops to **0.0%** (Llama2, Gemma) | `single-source` |
| **Harmlessness** (zero-shot LAMBADA OpenAI & SciQ) | Minimal visual accuracy change (Figure 3; no exact table values, no MMLU/chat eval) | Vanilla unwatermarked models | `single-source` |
| **Persistence under untargeted downstream SFT** (Llama2-7B-Chat; GSM8K 3 ep, Dolly 15k 3 ep, ShareGPT 100k 1 ep, Aya 200k 1 ep, $\text{lr}=2\times 10^{-5}$) | **100%** FSR on all 4 datasets (Table 2; prose claims Vicuna/AmberChat also persist; Gemma omitted) | Untargeted SFT only — no adaptive removal, quantization, or pruning tested | `single-source` |

---

## tian2026-contagious-fingerprints

- **Primary sources:** *Contagious Fingerprints: When LLMs Inherit Another Model's Identity* — [arXiv HTML](https://arxiv.org/html/2611.18104) · [PDF](https://arxiv.org/pdf/2611.18104) · [Reading note](../related-work/readings/tian2026-contagious-fingerprints.md)
- **Mechanism:** Demonstrates across preregistered multi-turn experiments (200 WildChat seeds + 60 confirmation seeds, 13 open/closed models) that a substitute model continuing a conversation begun by a claimed model inherits the claimed model's stylistic fingerprint (**+6.52 neural logits**), causing passive attribution classifiers to miss substitutes while fresh-context active probes falsely flag honest models due to long-context drift. Proposes **Lineup** (and **Lineup-MMD**): draw $m$ contemporaneous official references from the claimed model *on the exact same history* $(H_t, x_t)$ and test the relay's reply by its conformal rank (or within-turn embedding MMD permutation) aggregated across $k$ ordinary turns.

### Graded effectiveness claims

| Claim / regime | Quantitative result | Baseline & benchmark | Evidence grade |
|---|---|---|---|
| **Contagion degrades passive attribution** (turn 5 after $\tau=4$ handoff, 5% nominal FPR, 140 seeds, LLM2Vec neural classifier) | Detection drops **0.87$\to$0.54** (Sonnet$\to$Haiku), **0.97$\to$0.72** (Sonnet$\to$DeepSeek), **0.97$\to$0.55** (Sonnet$\to$MiniMax, unseen); handoff retraining gives **0.55$\to$0.55** on unseen MiniMax and **0.54$\to$0.62** on Haiku | Clean own-dialogue turns; n-gram classifier loses even more (**0.87$\to$0.45** Sonnet$\to$DeepSeek) | `single-source` (preregistered) |
| **Stylistic imitation mechanism** (10 substitute pairs, 140 seeds, preregistered) | Handoff shift **+6.52 logits**; third-party paraphrase removes **2.73–4.33**; own-style rewrite removes **3.61** (2.86 strict); third-model style pulls **+1.96** (1.14 strict) toward third model; markdown = **63%** of same-vendor downgrade shift; persists 6 turns (**6.24**) | Substitute's own clean dialogue; verbatim 8-gram overlap only 1.3% (masking unchanged) | `single-source` (preregistered) |
| **Fresh-context active probes falsely flag honest models on long histories** (9 models, 5% fresh-context quantile) | Random-number probes flag 5/9 honest models $>0.15$ (**Gemma-27B 1.00, MiniMax 0.53, Haiku 0.34, Sonnet 0.28, Qwen3-32B 0.24**); **LLMmap** flags **0.35–1.00**; **MET-MMD** rejects **9/9 honest models in 55–100%** | Fresh-context honest sessions (nominal ~0.05 FPR); KBF under its own binomial bound stays at **0.03** honest FPR / **0.97** detection | `single-source` (preregistered for KBF/probes) |
| **Probe recognizability** (407 probes across identity, random-gen, knowledge, alignment, LLMmap/IRIS vs. 6,600 WildChat/replayed turns) | TF-IDF classifier detects **98%** of standard probes at 1% FPR (drops to 46% if embedded in natural request); KBF cloze probes **0.00** unseen / **0.40** after 1 example; Lineup ordinary turns **0/320** | Ordinary conversation turns | `single-source` |
| **Lineup & Lineup-MMD same-history auditing** (2 closed claimed models, 6 substitute pairs, $m=4, k=4, \alpha=0.05$, contemporaneous references) | **Lineup (neural):** honest FPR **0.056** (bound $<0.10$), detection **0.81** (0.82 post hoc; ~$0.45 Sonnet, ~$0.12 Sol). **Lineup-MMD (RBF neural embeddings):** **1.00** detection at $k=4$ (**0.86** at $k=2$), **0.05** honest FPR | Contemporaneous passive threshold (0.77 neural, 0.55 n-gram, requires unavailable honest-session calibration); MET char-kernel Lineup-MMD reaches only 0.58 | `single-source` (Lineup preregistered; Lineup-MMD post hoc) |
| **Adaptive score-aware best-of-$n$ relay** (local proxies, 4 pairs, $k=4, m=4$) | Best-of-8 by neural score drops Lineup (neural) **0.90$\to$0.78** (OLMo$\to$Mistral 0.91$\to$0.57), but fails against likelihood (**0.95**) and **Lineup-MMD (1.00)** | Unadapted handoff relay (0.90) | `single-source` (preregistered for neural/likelihood; MMD post hoc) |

---

## Obfuscation and evasion surfaces

Synthesizing across all three papers yields a clear map of what defeats black-box behavioral detection — and what remains hard to erase:

1. **Defeating active specialized probes (LLMmap, IRIS, identity queries):**
   - *Gateway-level probe routing:* A lightweight TF-IDF filter recognizes **98%** of standard probes at 1% FPR (`tian2026-contagious-fingerprints`), allowing a dishonest API to route probe-like inputs to a decoy/claimed model or return a fixed/sampled perturbation (cutting LLMmap accuracy by >50%).
   - *Model-level SFT / persona rewrite:* General fine-tuning (e.g., on another model's synthetic traces, as in `Llama-3.1-8B-UltraMedical` in `pasquini2024-llmmap` Appendix C) rewrites identity claims, refusal templates, and meta-info answers so thoroughly that LLMmap treats the derivative as an *unseen* model rather than linking it to its base.
2. **Defeating injected under-trained-token watermarks (UTF):**
   - *White-box surgical erasure:* Re-initializing or adding noise to the embedding and unembedding rows of the top-2% under-trained tokens (found via Land & Bartolo's exact metric) wipes out UTF triggers with near-zero impact on normal capabilities.
   - *API-level rare-token sanitization:* Stripping/rejecting rare or under-trained tokens on input (or masking their logits on output) blocks both UTF triggers and intrinsic glitch-token probes at the proxy layer.
3. **Defeating passive stylistic classifiers:**
   - *Stylistic contagion & markdown matching:* Seeding multi-turn histories with the target model's style (mid-conversation handoff) drops passive neural attribution by 25–42 percentage points and defeats handoff-retrained classifiers for any unseen substitute (`tian2026-contagious-fingerprints`). Matching markdown formatting alone accounts for 63% of same-vendor downgrade camouflage.
4. **What remains hardest to obfuscate in black-box APIs:**
   - *Generic-prompt & ordinary-turn distributional footprints:* Both `pasquini2024-llmmap` (§8.2: ~90% closed-set accuracy from 30 generic Alpaca prompts) and `tian2026-contagious-fingerprints` (Lineup-MMD: 1.00 detection on ordinary turns, unbreakable by best-of-8 scalar-score gaming) show that **ordinary, unfilterable user queries still carry a strong multi-dimensional behavioral signature**—provided the auditor knows which candidate model to compare against.
   - *Lineage vs. substitution gap (critical for Jev/Qwen-style audits):* Same-history Lineup-MMD solves *live API substitution* (proving endpoint $E \neq$ official model $A$), **not** *base-model lineage* (proving fine-tuned closed model $E$ was derived from open base model $B$). Once a launderer substantially fine-tunes a base model (changing its behavioral distribution away from $B$) and serves it behind a closed API (blocking white-box REEF), black-box behavioral tests like LLMmap and Lineup can prove $E \neq B$—which is the *opposite* of proving $E$ descended from $B$. In that regime, **tokenizer-level side channels** (tokenization boundary/count probes, intrinsic glitch-token behavior) and **knowledge-boundary / pretraining-artifact probes** (KBF-style) become the primary remaining black-box lineage hooks.
