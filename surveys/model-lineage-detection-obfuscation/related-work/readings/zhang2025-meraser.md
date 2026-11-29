**Source:** *MEraser: An Effective Fingerprint Erasure Approach for Large Language Models* — [PDF](https://arxiv.org/pdf/2506.12551) · [arXiv](https://arxiv.org/abs/2506.12551)

# zhang2025-meraser

## 2026-11-29 — Gemini 4 Neon

**Purpose:** Surveying lineage obfuscation, fingerprint erasure, and laundering attacks/defenses.
**Read:** Full paper and all appendices (`extract/zhang2025-meraser/html/2506.12551.md:1-935`), including Tables 1–7, NTK framing (Appendix A), algorithm (Appendix B), transferable erasure (Appendix C), extra models/benchmarks (Appendix E), dataset-size ablations (Appendix F), fingerprint setup (Appendix G), baseline details (Appendix H), and LoRA hyperparameters (Appendix I).

### Claims

MEraser (*Mismatched Eraser*) is a black-box-trigger-blind, weight-level erasure attack against **backdoor-based LLM fingerprints** (models whose ownership is verified via secret trigger-output pairs). Inspired by SEAM's Neural Tangent Kernel (NTK) catastrophic-forgetting analysis (`extract/zhang2025-meraser/html/2506.12551.md:63`, `543-556`), it runs two sequential LoRA fine-tuning phases (`r=16`, `alpha=32`, targeting `q,v` projections; `933-935`) on <1,000 total samples from Guanaco:
1. **Phase 1 (Erase):** LoRA fine-tuning on $N=300$ *mismatched* dialogue pairs (randomly shuffled input-output pairs from Guanaco) to maximize prediction residuals and sever overfitted trigger-output mappings without knowing triggers, target outputs, or fingerprinted layers (`49`, `75`, `85`, `402`, `554`).
2. **Phase 2 (Recover):** LoRA fine-tuning on $N=600$ *clean* Guanaco pairs (5–10 epochs, lr `1e-4`–`2e-4`) to restore language modeling and downstream capability while keeping fingerprints deactivated (`79`, `87`, `402`, `935`).
3. **Transferable Erasure (LoRA-as-Messenger):** Training a single mismatched-data LoRA adapter on the *unfingerprinted* base model and merging it into fingerprinted derivatives (`37`, `91`, `627`).

Quantitative findings:
- **Complete erasure across 3×3 core matrix (Table 1, `95-186`, `414`):** On Llama2-7B, Mistral-7B-v0.3, and AmberChat-7B fingerprinted with IF-SFT (full-parameter SFT), UTF (LoRA), and HashChain/HC (LoRA, 10 samples) (`817`), Fingerprint Success Rate (FSR) drops from **100% → 0%** in all 9 cells after Erase ($N=300$) and stays **0%** after Recover ($N=600$).
- **Perplexity & utility tradeoff (Table 1, `110-184`; Appendix E, `665-736`):**
  - For **IF-SFT** (which requires higher erasure intensity, up to 50 epochs / lr up to `1e-3`; `414`, `935`), PPL spikes sharply after Erase and only partially recovers: Llama2-7B `4.80 → 17.33 → 7.31` (`113-117`), Mistral-7B `4.09 → 15.85 → 6.87` (`138-142`), AmberChat-7B `4.26 → 25.2 → 9.10` (`163-167`).
  - For **UTF** and **HC**, recovered PPL is actually *lower* than the fingerprinted model (e.g., Llama2-7B UTF `9.31 → 4.48`, HC `6.71 → 4.65`; Mistral-7B UTF `5.01 → 4.12`, HC `5.11 → 4.00`; `121-158`), which the authors attribute to regularizing away fingerprint overfitting (`414`).
  - **Additional scales (Table 4, `684-707`):** LLaMA-13B (UTF: FSR `89% → 0%`, PPL `9.12 → 4.07`), Vicuna-7B (UTF: FSR `78% → 0%`, PPL `4.78 → 4.67`), OPT-125M (HC: FSR `100% → 0%`, PPL `37.04 → 14.06`).
  - **Downstream benchmarks (Table 5, `715-723`):** On Mistral-7B, modest drops on ANLI-R1/R2/R3 and OpenBookQA (e.g., UTF ANLI-R1 `0.481 → 0.403`, OpenBookQA `0.468 → 0.424`, LAMBADA `0.695 → 0.634`; HC LAMBADA `0.634 → 0.659`). Expanding recovery data from $N=600$ to $N=1000$ recovers part of the gap on ANLI-R2/R3 and OpenBookQA (Table 6, `729-736`).
  - **Dataset size ablation (Appendix F, `780-784`):** For IF-SFT, $N=100$ leaves FSR $\sim 40\%$, $N=200$ leaves $\sim 14\%$, $N=300$ reaches `0%`; UTF hits `0%` even at $N=100$.
- **Comparison against baselines on Llama2-7B (Tables 2–3, `192-380`, `440-458`):**
  - *Incremental fine-tuning* (6,000 ShareGPT or 300 Guanaco): erases HC (`0%`) but fails on IF-SFT (`100%` FSR for both) and partially fails on UTF (`75%` Guanaco, `3.125%` ShareGPT) (`222-271`, `444`).
  - *Model pruning* (LLM-Pruner: L1/L2 at 5%, Random/Taylor at 20%; `432`): fails to erase consistently (IF-SFT `50%–100%` FSR, HC `30%–70%` FSR, UTF `0%–81.25%`) while raising PPL (`212-271`, `448`).
  - *Model merging* (Task Arithmetic & DARE with WizardMath-7B at 4:6, 5:5, 6:4; `434`): erases IF-SFT and UTF (`0%`), but leaves **50%–90%** FSR on HC (`312-371`, `452`).
  - *Inference-level*: Token Forcing (TF) erases IF-SFT/UTF (`0%`) but leaves **90%** FSR on HC (`314`, `339`, `364`, `456`). CleanGen achieves `0%` FSR across all three (`313`, `338`, `363`) but requires a reference model with an identical training distribution, which is unrealistic against stealth proprietary models (`456`).
- **Transferable erasure (Section 5.4, `462`):** Merging a mismatched-data LoRA adapter trained on the *clean base* model yields `0%` FSR in most cases, except UTF which retains **37.5%** FSR.

### What This Means for Obfuscation and Detection

- **For obfuscation:** Deliberate *mismatched-pair* LoRA fine-tuning is dramatically more data-efficient than benign continual fine-tuning (`300` mismatched vs `6,000` ShareGPT samples) because maximizing residuals forces broad parameter movement that disrupts overfitted backdoor pathways—even many-to-one rare-token triggers (IF-SFT) that resist normal SFT. Crucially, the attacker needs zero knowledge of triggers, target outputs, or fingerprinted layers.
- **What is erased vs untouched:**
  - *Erased:* Training-time **backdoor/trigger-based fingerprints** (IF-SFT, UTF, HashChain) and likely similar backdoor/knowledge-injection watermarks (`468`).
  - *Untouched:* (1) **Intrinsic / white-box / representation-level lineage signals** (e.g., weight geometry, HuRef, REEF, CKA/activation signatures) are never tested—and because MEraser only applies a rank-16 LoRA on `q,v` layers (`933`), base-model weight structure and intrinsic representations almost certainly survive. (2) **Inference-time text watermarks** (e.g., KGW) are explicitly outside scope (`470`). (3) **Rule-based / generalized backdoors** (like Double-II, cited in `29` but not evaluated) are untested.
- **Utility cost & hyperparameter asymmetry:** Full-parameter IF-SFT is notably harder to erase than LoRA-implanted UTF/HC—it requires stronger erasure hyperparameters and leaves a real PPL penalty (`4.80 → 7.31` on Llama2-7B, `4.26 → 9.10` on AmberChat-7B). Because the attacker is blind to the fingerprint type, tuning Erase epochs (`5–50`) and lr (`1e-4–1e-3`) (`935`) without over-destroying utility is a practical vulnerability for the attacker.
- **Arms-race evolution:** Single-mechanism backdoor ownership verification is fragile once an adversary can run <1k-sample mismatched-data LoRA unlearning. Defenders are pushed toward (a) deeper/distributed full-parameter embedding rather than shallow LoRA fingerprints, (b) intrinsic lineage features (weight/representation/behavioral fingerprints) that survive low-rank `q,v` perturbation, or (c) hybrid schemes combining backdoor triggers with intrinsic or cryptographic provenance.

### What the Paper Does Not Show

- **Blind stopping criterion:** Appendix I (`935`) admits epochs (`5–50`) and lr (`1e-4–1e-3`) were adjusted *per fingerprinting method* (stronger for IF-SFT, lighter for UTF/HC). A truly blind attacker does not know which fingerprint (if any) is present and cannot run `Phase3-Verify` (`595-617`) without triggers.
- **Intrinsic/white-box & gray-box lineage detectors:** No evaluation against weight-similarity, HuRef, REEF, or black-box behavioral/stylometric lineage tests.
- **Modern/larger models & chat/reasoning utility:** Only tested up to 13B (mostly 7B Llama2/Mistral/AmberChat) with basic NLU/PPL metrics; no MMLU, GSM8K, coding, or instruction-following judge benchmarks to verify subtle capability loss after a `4.80 → 7.31` PPL jump.
- **Adaptive / rule-based fingerprints:** Double-II (`29`, `504`) is discussed in Related Work but never evaluated.
- **Transferable erasure details:** Figure 3 (`424`) is referenced only in one paragraph (`462`) with minimal numerical breakdown of PPL/utility after merging the transferable adapter.

### Leads Worth Fetching

- **Xu et al. (2024)** — *Instructional Fingerprinting of Large Language Models* (`arXiv:2401.12255`; IF-SFT, strongest target here).
- **Russinovich & Salem (2024)** — *Hey, That's My Model! Introducing Chain & Hash* (`arXiv:2407.10887`; HashChain).
- **Cai et al. (2024)** — *UTF: Undertrained Tokens as Fingerprints* (`arXiv:2410.12318`).
- **Cong et al. (2024)** — *Have You Merged My Model?* (`arXiv:2404.05188`; model merging vs IP protection).
- **Zhang et al. (2024)** — *REEF: Representation Encoding Fingerprints* (`arXiv:2410.14273`) & **Zeng et al. (2023)** — *HuRef* (`arXiv:2312.04828`) — intrinsic fingerprints untouched by MEraser's threat model.
- **Li et al. (2024b)** — *CleanGen* (`arXiv:2406.12257`) & **Zhu et al. (2023)** — *SEAM* (NTK blind backdoor unlearning).
