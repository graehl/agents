# Fingerprint Erasure and Inference-Time Logit Laundering

[G] `single-source` per paper (both are recent preprints without independent replication yet).
Full texts:
- Zhang et al. (2025), *MEraser: An Effective Fingerprint Erasure Approach for Large Language Models* — [HTML](https://arxiv.org/html/2506.12551) · [PDF](https://arxiv.org/pdf/2506.12551) · [reading note](../related-work/readings/zhang2025-meraser.md)
- Hu et al. (2026), *Logit Laundering: Evading Data-Use Auditing in Large Language Models* — [HTML](https://arxiv.org/html/2611.09446) · [PDF](https://arxiv.org/pdf/2611.09446) · [reading note](../related-work/readings/hu2026-logit-laundering.md)

## Overview: Two Complementary Obfuscation Surfaces

Model-lineage and data-provenance auditing face two distinct adversarial evasion surfaces—one targeting **model weights** after unauthorized model replication, and one targeting **inference-time logits** after unauthorized training-data ingestion:

| Dimension | Weight-Space Erasure (`zhang2025-meraser`) | Inference-Time Laundering (`hu2026-logit-laundering`) |
|---|---|---|
| **Adversarial scenario** | Model piracy: adversary steals a fingerprinted LLM and erases ownership triggers before redeployment | Data-use infringement: provider continually pretrains on unauthorized watermarked books and conceals usage at the API |
| **Target audit mechanism** | Backdoor-based black-box model fingerprints (IF-SFT, UTF, HashChain) | Paraphrase-based data watermarks audited via STAMP (likelihood gap) or Radioactive (green-token bias) |
| **Intervention layer** | Weight space: two-phase `q,v` LoRA (`r=16`) — mismatched-pair Erase ($N=300$) + clean Recover ($N=600$) | Output logit space: frozen base $\Theta_b$ minus adaptive bias estimator $\lambda_t \Theta_c$ (8-layer auxiliary head) |
| **Knowledge required** | Trigger-blind, output-blind, layer-blind (though hyperparameters are tuned per fingerprint strength) | Watermark-algorithm-blind and key-blind, but requires knowing which training partition is $\mathbb{D}_{\text{wm}}$ vs $\mathbb{D}_{\text{pub}}$ |
| **Graded effectiveness** | `single-source`: **0% FSR** across 3×3 7B matrix (and 125M–13B extras) vs 30–100% residual FSR for pruning/merging/SFT baselines | `single-source`: **$p > 0.05$** across all 5 (1B–3B) models & 8 audit variants (513× mean $p$-value increase) while retaining 56.8% relative copyrighted-MCQ gain |
| **Primary residual / counter-signal** | Intrinsic weight/representation geometry (only `q,v` LoRA changed); PPL hit on full-SFT fingerprints (`4.80 → 7.31`) | Unmodified $\Theta_b$ weights; semantic/factual knowledge intact; **over-suppression** flips $z$-scores negative (`-3.59` to `-7.69`), catchable by placebo-key checks |

## zhang2025-meraser

**Mechanism.** MEraser adapts SEAM's NTK catastrophic-forgetting intuition to LLMs without inducing irreversible collapse. Phase 1 fine-tunes a LoRA adapter (`r=16`, `alpha=32`, `q,v` projections) on $N=300$ *mismatched* Guanaco dialogue pairs (randomly shuffled input–output pairs) to maximize prediction residuals and break overfitted trigger–output associations. Phase 2 fine-tunes on $N=600$ *clean* Guanaco pairs to restore general language modeling. A transferable variant trains the mismatched LoRA on an unfingerprinted base model and merges it into fingerprinted derivatives.

**Graded effectiveness (`single-source`).**
- *vs. incremental SFT (6,000 ShareGPT / 300 Guanaco), LLM-Pruner (5% L1/L2, 20% Random/Taylor), Task Arithmetic / DARE merging, Token Forcing, and CleanGen — on Llama2-7B, Mistral-7B-v0.3, and AmberChat-7B fingerprinted with IF-SFT, UTF, and HashChain (plus LLaMA-13B, Vicuna-7B, OPT-125M extras):*
  - **Direct MEraser** reduces Fingerprint Success Rate (FSR) from **100% → 0%** in all 9 core cells and all 3 extra-scale cells, maintaining 0% FSR after recovery. Every non-oracle baseline fails on at least one fingerprint family: incremental SFT leaves `100%` FSR on IF-SFT; pruning leaves `30%–100%`; model merging leaves `50%–90%` on HashChain; Token Forcing leaves `90%` on HashChain. CleanGen reaches `0%` but requires an identical-distribution clean reference model.
  - **Utility cost depends on fingerprint depth:** For LoRA-implanted UTF and HashChain, recovered PPL improves over the overfitted fingerprinted model (e.g., Llama2-7B `9.31 → 4.48` and `6.71 → 4.65`). For full-parameter **IF-SFT**, stronger erasure is required and PPL remains elevated after recovery (Llama2-7B `4.80 → 7.31`, Mistral-7B `4.09 → 6.87`, AmberChat-7B `4.26 → 9.10`). On Mistral-7B downstream NLU (ANLI, OpenBookQA, LAMBADA), drops are modest (~1–8 points) and partly shrink when recovery data increases from 600 to 1,000 samples.
  - **Transferable LoRA erasure** reaches `0%` FSR in most settings without retraining on the target, but leaves **37.5% FSR** on UTF.

**Key limitation / baseline sensitivity.** Appendix I reveals that Erase epochs (`5–50`) and learning rates (`1e-4–1e-3`) were tuned per fingerprinting method (stronger for IF-SFT, lighter for UTF/HC). A truly blind adversary lacking trigger verification faces a tuning dilemma: under-erasing leaves IF-SFT intact, while over-erasing degrades utility.

## hu2026-logit-laundering

**Mechanism.** Logit Laundering avoids touching $\Theta_b$'s weights (preserving newly learned copyrighted knowledge) and instead intercepts inference-time logits. After continual pretraining on $\mathbb{D}_{\text{pub}} \cup \mathbb{D}_{\text{wm}}$, the provider trains a lightweight **Statistical Bias Estimator** $\Theta_c$ (first 8 Transformer layers + LM head) with a dual loss: KL-flattening toward uniform on $\mathbb{D}_{\text{pub}}$ ($\eta=3$) and next-token cross-entropy on short contiguous segments ($\alpha=0.05$) of $\mathbb{D}_{\text{wm}}$. At decoding step $t$, the served API returns reshaped logits $z_B = z_b - \lambda_t z_c$, where $\lambda_t \in [\lambda_{\min}, \lambda_{\max}]$ is bounded by a Jensen-Shannon divergence budget $[\tau_{\min}, \tau_{\max}]=[0.01, 0.1]$ and scaled adaptively by the base model's top-1/top-2 logit margin $m_t = z_b^{(1)} - z_b^{(2)}$.

**Graded effectiveness (`single-source`).**
- *vs. data-level perturbations (homoglyph, insertion, typo, token swap/synonym, DIPPER paraphrase, SeamlessM4T back-translation) and inference-time Rank-Swap (2S, SS, SK) — on 5 foundation LLMs (Llama-3.2-1B/3B, Qwen-2.5-1.5B, Gemma-2-2B, Stable-LM-2-1.6B) continually pretrained on 4,959 KGW-paraphrase-watermarked paragraphs from 50 books (2025) mixed with 2,146 Pile documents, audited by STAMP (PPL, Min-K, Min-K++, Lowercase, Zlib) and Radioactive (greedy, top-$k$, nucleus):*
  - **Evasion:** Pushes all 10 primary model×auditor cells from strongly significant ($p \in [3.0\times 10^{-6}, 7.5\times 10^{-3}]$) to statistically non-significant ($p_t \in [0.412, 0.965]$ for STAMP; $p_z \in [0.907, 0.9999]$ for Radioactive), averaging a **513× $p$-value increase**. Also evades all 5 STAMP scoring variants and all 3 Radioactive decoding strategies on Llama-3.2-1B. Data-level attacks distort training text (P-SP `0.570–0.730`, PPL up to `292.1`) while often leaving $p < 0.05$; Rank-Swap fails to consistently evade and destroys downstream tasks.
  - **Utility & knowledge preservation:** Retains **56.8% average relative improvement** on copyrighted-book MCQs over foundation models (within `0.1–0.6` points of non-evasion), preserves general benchmarks (ARC-C, MMLU, TriviaQA, GSM8K within ~1–3 points; vs. Rank-Swap collapsing GSM8K to `0.00–0.07`), and maintains fluency/MAUVE (`PPL 5.752`, `MAUVE 0.255`, `LLM-Judge 79.9` vs. non-evasion `6.222 / 0.178 / 83.7`). Ablating confidence-aware scaling collapses MAUVE by ~6–9× (`0.107 → 0.016–0.018` on Llama-3.2-1B).

**Key limitation / counter-signal.** Because $\Theta_c$ suppresses watermarked-segment patterns without knowing the secret key, it **over-subtracts**: Radioactive $z$-scores flip from `+5.65..+12.29` to `-3.59..-7.69`, and STAMP $t$-statistics flip sign on 4/5 models. In the authors' pilot **True-key Placebo Check** (1 book, 10 paragraphs, 10 random placebo keys), this produces a **-0.0112** green-token shift below random keys (vs. `+0.0019` clean, `+0.0278` non-evasion), flagging active suppression.

## Evasion Surface Analysis and Arms-Race Implications

1. **Shallow / localized signals are fragile on both surfaces.** Backdoor fingerprints (especially LoRA-implanted UTF/HC) collapse under 300 mismatched-pair LoRA steps (`zhang2025-meraser`), while injection-based data watermarks (random canaries, Unicode homoglyphs) drop from 100% to 0% under trivial PPL/ASCII filtering (`hu2026-logit-laundering`).
2. **Surface separation creates blind spots for detectors—and residual footprints for forensics.**
   - *Weight-space erasure* (`MEraser`) defeats black-box trigger queries but leaves base-model weights outside `q,v` LoRA projections largely intact; intrinsic weight/representation lineage methods (HuRef, REEF, CKA) are untouched by its design.
   - *Logit-space laundering* (`Logit Laundering`) defeats black-box and logit-API statistical watermark tests while leaving (a) base weights $\Theta_b$ unmodified, (b) semantic/factual knowledge of $\mathbb{D}_{\text{wm}}$ intact (leaving semantic/fictitious-fact audits viable), and (c) key-specific *negative* statistical shifts.
3. **One-sided hypothesis tests are an exploitable weakness.** Logit Laundering's `p > 0.90` scores on Radioactive detection come from pushing green-token rates *far below* $\gamma$ ($z < -3.5$). Auditors using **two-sided tests** or **placebo-key differential baselines** can detect over-laundering directly, forcing adversaries into a much tighter calibration problem (canceling bias to zero without overshooting).
4. **Defense direction:** Robust lineage and data-use auditing cannot rely on a single surface. Combining (i) **deep/intrinsic** weight or representation signals (resistant to low-rank erasure), (ii) **semantic/factual** provenance probes (resistant to surface logit reshaping), and (iii) **two-sided / placebo-key** post-detection anomaly checks closes the primary gaps exposed by both papers.
