# Frontier Map: Model Lineage Detection and Obfuscation

- **Grounding mode:** `grounded` (overlay on [survey.md](survey.md); coverage cutoff 2026-12-04).
- **Depth chosen:** Analysis + ranked capstone voids (a separate research proposal is materialized in the sibling program `research/model-lineage-obfuscation/proposal.md`).

---

## 1. Provisional Claim Inbox

| Claim (source) | Regime & incumbent | Independent check status | Live decision relevance | Cheapest discriminating check | Revisit |
|---|---|---|---|---|---|
| **GhostSpec** survives arbitrary functionality-preserving transforms (`wang2025-ghost-transformer`, `2511.06390`) | 7B Llama/Mistral; beats `REEF`, `PCS` (`F1=0.9867`) | `single-source`; adaptive spectral-evasion FT unquantified | Determines whether exact gauge transforms defeat current SOTA weight detectors | Apply exact **RMSNorm diagonal absorption** ($\gamma \leftarrow \gamma \odot d, W \leftarrow W D^{-1}$) on a 0.6B–1.5B Qwen/Llama model and measure GhostSpec + HuRef + LLM Biometrics drop with 0.00 perplexity change | 2027-02-01 (unscheduled reminder) |
| **SCOUT** retrospective attribution survives RL/DPO/self-play (`jang2026-scout`, `2609.32749`) | 1.5B–8B math/chat; beats `DistillDetect` on R1 descendants (`12/12` vs `0–4/12`) | `single-source`; fragile to $\lambda$ (`0.15 -> 0.25`) and sibling crowding (`1/7`) | Determines whether syntactic teacher traces survive pre-SFT rewriting or ASR/MT distillation | Test pre-SFT paraphrasing (Teacher $A \to$ Rewriter $B \to$ Student SFT) vs. 2nd-stage SFT laundering at matched task accuracy | 2027-02-01 (unscheduled reminder) |
| **Logit Laundering** clears statistical data-use audits (`hu2026-logit-laundering`, `2611.09446`) | 1B–3B LLMs, 70% copyrighted CPT mix; clears `STAMP`/`Radioactive` (`p>0.05`) | `single-source`; authors' own pilot shows negative $z$-score over-suppression | Shapes whether inference-time laundering is viable vs. two-sided / placebo-key audits | Run a two-sided placebo-key differential check on calibrated vs. blind logit subtraction | 2027-02-01 (unscheduled reminder) |
| **Jev** is built on a Qwen backbone (`folklore` / community analysis, Sep 2026) | Closed "System 1" option-scoring API; no public weights | `folklore` (community tokenizer/latency/logit-parity profiling; unconfirmed by TypeSafe AI) | Motivates API/side-channel lineage threat model even for non-generative wrappers | Controlled benchmark of tokenizer-efficiency + latency + option-logit correlation across Qwen vs. Gemma/Llama backbones | 2027-02-01 (unscheduled reminder) |

---

## 2. Void Map

**Axes:** `Lineage Target` (Base Weights / Architecture vs. Teacher Distillation) × `Obfuscation Layer` (Exact Gauge / Reparameterization, Architecture/Tokenizer Surgery, Continued Training / Rewriting, Inference-Time Reshaping) × `Modality / Auditor Access` (White-Box LLM, Black-Box API LLM, Speech/MT Encoders).

| Cell (Target × Obfuscation × Modality/Access) | Status | Evidence / Why unexplored |
|---|---|---|
| Base × Exact gauge (perm/ortho) × White-box LLM | `filled` | Countered by `HuRef`, `GhostSpec`, `REEF`. |
| Base × **RMSNorm diagonal absorption + auditor norm-folding** × White-box LLM | `untried` (**void**) | `HuRef`, `GhostSpec`, `LLM Biometrics` omit norm-gain folding; exact zero-loss transform breaks all three until canonicalized. |
| Base × **Anisotropic residual scaling / invertible basis $M$** × White-box LLM (`REEF` CKA) | `untried` (**void**) | `REEF` Theorem 1 only proves invariance to orthogonal transforms & uniform scaling; non-isotropic scaling breaks linear CKA unless whitened. |
| Base × Width/depth surgery + healing FT × White-box LLM | `filled` (partial) | `Sheared-LLaMA` & `Camelidae` tested by `GhostSpec`/`REEF`, but **adversarially optimized** architecture morphing + anti-spectral/anti-CKA healing is `untried`. |
| Base × **Heavy CPT / MP-edge subspace persistence** × White-box LLM | `untried` (**void**) | `kallel2026-spectral-forgetting` (`2611.38717`) shows downstream updates concentrate in $\Delta_{EE}$ (shifting singular values) while upper-edge subspaces $(U_E, V_E)$ persist at `0.77–0.89`; testing per-layer MP-edge rank/subspace alignment as a heavy-CPT lineage probe is `untried`. |
| Base × **Tokenizer swap + embedding re-training** × Black-box API LLM (Jev-class) | `untried` (**void**) | Community Jev/Qwen profiling relies on tokenizer/latency/logit side channels; systematic study of tokenizer-agnostic API lineage & obfuscation is missing. |
| Base × **Weight/activation lineage & obfuscation for ASR / MT encoders** (Conformer, w2v-BERT, Whisper) | `untried` (**void**) | 100% of grounded lineage-detection papers target decoder-only text LLMs; Conformer/speech encoders (convolution + BatchNorm/LayerNorm + relative pos enc + CTC/TDT heads) have no lineage-detection or obfuscation benchmark. |
| Teacher × 2nd-stage SFT style laundering × Black-box LLM | `filled` | `jang2026-scout` shows 36/36 SCOUT redirection & chance (`6/18`) recovery of $A$, at `10.5–13.6` pt cost if $B$ is weaker. |
| Teacher × **Pre-SFT paraphrasing / multi-teacher mixing** × Black-box LLM | `untried` (**void**) | Explicitly flagged as open by both `rawat2026-ref-distillation` and `jang2026-scout`; plausible zero-cost way to launder teacher syntax while keeping reasoning quality. |
| Teacher × **Teacher attribution in ASR / MT distillation** (transcript & logit distillation) | `untried` (**void**) | ASR teachers imprint punctuation/orthography/hallucination/silence-bias patterns (directly observed in our speech program's teacher-QE work), yet no formal attribution/obfuscation study exists. |
| Proactive backdoor × LoRA erasure (`MEraser`) × White-box LLM | `filled` | `zhang2025-meraser` drives FSR `100% -> 0%`, though blind stopping without knowing trigger family is open. |
| Data-use audit × Inference-time `Logit Laundering` × Black-box LLM | `filled` (with flaw) | `hu2026-logit-laundering` clears one-sided tests (`p>0.05`) but fails two-sided placebo-key checks due to negative $z$-score over-suppression. |
| Base / Teacher × **Calibrated (zero-over-suppression) laundering** vs. **functional error-geometry auditing** | `untried` (**void**) | Represents Rung 3 of the arms race: the information-theoretic floor where only shared functional errors remain. |

---

## 3. Falsification Gate & Ranked Capstone Candidates

### Candidate 1: Exact Gauge-Invariant Canonicalization vs. Non-Orthogonal Basis Obfuscation (White-Box Base Lineage Arms Race)
- **Grid coordinates:** `Base × {RMSNorm diagonal absorption, Anisotropic basis transform, Width/depth morphing + healing} × White-Box {LLM, ASR Encoder}`
- **Prior-art-checked:** Queried OpenAlex forward citers of `HuRef` (`2312.04828`), `REEF` (`2410.14273`), and `GhostSpec` (`2511.06390`) plus web search for `"RMSNorm" OR "LayerNorm" diagonal absorption lineage fingerprint bypass` and `"non-orthogonal" OR "anisotropic" CKA fingerprint evasion`. Found SmoothQuant/SliceGPT using norm-folding for quantization/pruning, and `HuRef`/`GhostSpec`/`REEF` claiming permutation/orthogonal invariance, but **zero** papers testing RMSNorm diagonal absorption against `GhostSpec`/`HuRef`/`LLM Biometrics` or anisotropic residual transforms against `REEF`, and zero papers testing auditor-side norm-canonicalization + whitened-CKA counters.
- **Impact (High):** Immediately exposes a zero-loss vulnerability in the 2024–2026 white-box lineage SOTA (`HuRef`, `GhostSpec`, `LLM Biometrics`, `Witness Overlap`), supplies the exact mathematical counter (canonical norm-folding + whitened/affine-invariant CKA), and maps where exact gauge obfuscation ends and lossy functional obfuscation begins.
- **Tractability (High):** 100% executable on a single local GPU using 0.6B–1.5B open checkpoints (`Qwen3-0.6B`, `Llama-3.2-1B`, `w2v-BERT 2.0` / `FastConformer`) with zero new pretraining required for Rung 1–2 probes.
- **Novelty-confidence (High):** Verified by direct inspection of the invariance proofs in `zeng2024-huref`, `wang2025-ghost-transformer`, `chen2026-spectral-lineage`, and `zhang2025-reef`.

### Candidate 2: Pre-SFT Rewriting & Multi-Teacher Mixing vs. Retrospective Teacher Attribution (`DistillDetect` + `SCOUT`)
- **Grid coordinates:** `Teacher × {Pre-SFT rewriting, Multi-teacher mixing, Answer-only + format shift} × Black-Box {LLM, ASR/MT}`
- **Prior-art-checked:** Checked full text of `rawat2026-ref-distillation` (`2607.09692`) and `jang2026-scout` (`2609.32749`) plus `li2026-data-laundering` (`2604.01904`). Both attribution papers explicitly leave pre-SFT paraphrasing and blind multi-teacher mixing untested; `li2026-data-laundering` studies copyrighted-text data laundering for MIA, not teacher-lineage attribution under `SCOUT`/`DistillDetect`.
- **Impact (High):** Directly tests whether realistic commercial distillation pipelines (which routinely rewrite, filter, or mix multiple teachers) already erase `SCOUT`/`DistillDetect`, and measures the utility–obfuscation Pareto frontier (can pre-SFT rewriting beat 2nd-stage SFT's `10.5–13.6` pt utility drop?).
- **Tractability (High):** Reproducible with small 0.6B–3B students and existing open teacher traces (plus directly testable in our ASR teacher-distillation pipeline).
- **Novelty-confidence (High):** Explicitly named as unaddressed limitations in both 2026 primary sources.

### Candidate 3: Speech-Encoder & Multimodal Lineage Detection and Obfuscation (ASR Conformer / w2v-BERT)
- **Grid coordinates:** `Base & Teacher × {Weight/Spectral, Activation CKA, Transcript-error correlation} × ASR Encoders`
- **Prior-art-checked:** Searched OpenAlex and web for `"speech recognition" OR "ASR" OR "Conformer" OR "Whisper" model lineage fingerprint detection obfuscation`. Found audio watermarking (deepfake detection) and speaker-verification anti-spoofing, but **no** white-box or black-box model-lineage detection/obfuscation benchmark for ASR encoders or CTC/TDT/AED speech recognizers.
- **Impact (Medium–High):** Bridges directly to `research/speech-recognition/` (where open-weight Chinese ASR models may be used as teachers/comparators under strict deployment rules, and where `future-training-compatible-asr` already studies weight-space retention under downstream fine-tuning).
- **Tractability (High):** All models (`w2v-BERT 2.0`, `FastConformer`/`Parakeet`, `Whisper`, `Qwen3-ASR`) and corpora are already local.
- **Novelty-confidence (High):** Unoccupied modality in the 2024–2026 lineage literature.

### Candidate 4: Black-Box Functional & Side-Channel Lineage Under Wrapper/Tokenizer Obfuscation (Jev/Qwen Threat Model)
- **Grid coordinates:** `Base × {Tokenizer swap, Wrapper/option-scoring head, Latency/logit calibration} × Black-Box API LLM`
- **Prior-art-checked:** Checked `pasquini2024-llmmap`, `tian2026-contagious-fingerprints`, and web search for `"Jev" "Qwen" lineage detection` and `"tokenizer" fingerprint model lineage`. Found `UTF` (`2410.12318`) and community Jev/Qwen profiling, plus `SetPrint`/`DistDNA` (Nov 2026), but no systematic study of lineage leakage vs. obfuscation in non-generative / restricted-logit API wrappers (Jev-class models).
- **Impact (Medium–High):** Directly addresses the real-world 2026 commercial threat model where proprietary APIs wrap open base models behind restricted interfaces.
- **Tractability (Medium):** Requires controlled wrapper training/adapter comparisons across multiple base families (`Qwen3`, `Gemma`, `Llama-3.2`).
- **Novelty-confidence (Medium–High):** Fast-moving Nov 2026 API-auditing space (`DistDNA`, `SetPrint`, `CertClaim`); re-check before writing a standalone paper.
