**Source:** *Logit Laundering: Evading Data-Use Auditing in Large Language Models* — [PDF](https://arxiv.org/pdf/2611.09446) · [arXiv](https://arxiv.org/abs/2611.09446)

# hu2026-logit-laundering

## 2026-11-29 — Gemini 4 Neon

**Purpose:** Surveying lineage obfuscation, fingerprint erasure, and laundering attacks/defenses.
**Read:** Full main text (Sections 1–7, Tables 1–12), References, and Appendices A–D.1 (`extract/hu2026-logit-laundering/html/2611.09446.md:1-1931`), covering threat model, data-level & Rank-Swap preliminary studies, Logit Laundering algorithm, main STAMP/Radioactive/utility tables, ablations, and the True-key Placebo Check defense.

### Claims

Logit Laundering is an **inference-time, parameter-preserving evasion framework** for a non-compliant LLM provider ("Bob") who continually pretrains on unauthorized watermarked copyrighted data ($\mathbb{D}_{\text{wm}}$) mixed with public data ($\mathbb{D}_{\text{pub}}$) and wants to evade **data-use auditing** (both likelihood-based STAMP and generation-based Radioactive watermark detectors) without knowing the watermark algorithm or secret key (`extract/hu2026-logit-laundering/html/2611.09446.md:14`, `114-148`, `224`).

Mechanism (`224-358`, `732`, `1666-1695`):
1. **Standard Continual Pretraining:** Train base model $\Theta_b$ on $\mathbb{D}_{\text{pub}} \cup \mathbb{D}_{\text{wm}}$ (500 arXiv + 1,000 Pile-CC + 646 Hacker News + 4,959 watermarked paragraphs from 50 books published in 2025; `368`, `374-377`).
2. **Statistical Bias Estimator ($\Theta_c$):** Repurpose the first 8 Transformer layers + LM head of the foundation model (`244`, `732`) and train it with a dual objective (`254-286`):
   - *Flattening* on public data: $\mathcal{L}_{\text{flat}} = \mathbb{E}_{x\sim\mathbb{D}_{\text{pub}}}[D_{\text{KL}}(\mathcal{U} \| P_{\theta_c}(\cdot|x))]$ (weight $\eta=3$; `259`, `732`) so $\Theta_c$ is non-discriminative on public text.
   - *Local segment fitting* on copyrighted data: $\mathcal{L}_{\text{fit}} = \mathbb{E}_{(x_{ws},y_{ws})\sim\mathbb{D}_{\text{wm}}}[-\log P_{\theta_c}(y_{ws}|x_{ws})]$ on contiguous segments of ratio $\alpha=0.05$ (`271`, `276`, `732`).
3. **Inference-time Logit Reshaping + Confidence-Aware Scaling:** At each step $t$, subtract the estimated bias from base logits: $z_B(\cdot|x_{<t}) = z_b(\cdot|x_{<t}) - \lambda_t z_c(\cdot|x_{<t})$ (`295`, `353`). Bounds $[\lambda_{\min}, \lambda_{\max}]$ are calibrated by constraining Jensen-Shannon divergence over dominant tokens to $[\tau_{\min}, \tau_{\max}] = [0.01, 0.1]$ (`311`, `321`, `732`, `1641-1658`), and $\lambda_t$ scales monotonically with the top-1/top-2 logit margin $m_t = z_b^{(1)} - z_b^{(2)}$ via $\lambda_t = \lambda_{\min} + (\lambda_{\max}-\lambda_{\min})\frac{m_t}{m_t + S}$ ($S=1$; `333`, `343`, `732`)—applying stronger suppression on confident tokens and conservative suppression on uncertain tokens.

Quantitative findings:
- **Why simpler evasions fail (Section 4, `156-218`):**
  - *Injection-based watermarks* (40-char random canaries, Unicode homoglyphs) are trivially defeated: sliding-window PPL>100 filtering + ASCII normalization drops hit rates from **100% → 0%** (Table 2, `158-167`).
  - *Data-level perturbations* on paraphrase-watermarked text (homoglyph, insertion, typo, paraphrase, synonym, back-translation) severely distort text (P-SP `0.570–0.730`, PPL `36.8–292.1`) while leaving statistically significant watermarks ($p \in [7.15\times 10^{-5}, 6.32\times 10^{-3}] < 0.05$; Table 3, `175-182`).
  - *Rank-Swap Obfuscation* (2S/SS/SK at $r=0.3$) fails to consistently evade STAMP/Radioactive and severely harms utility (e.g., GSM8K collapses from `0.260–0.680` to `0.000–0.070`; Table 10, `1093-1241`).
- **Evasion across 5 foundation LLMs (1B–3B) (Table 5, `385-722`):** Watermarked with KGW ($\gamma=0.25, \delta=4.0, w=1$; `1537`). Logit Laundering raises detection $p$-values **513× on average** (`44`), pushing all 10 model×detector cells well above $\alpha=0.05$:
  - *STAMP (PPL paired t-test):* Non-evasion $p_t \in [1.25\times 10^{-5}, 4.08\times 10^{-3}]$ ($t \in [-10.42, -4.21]$; `407-417`) → Logit Laundering $p_t \in [0.4117, 0.9645]$ (`543-553`). Notably, $t$ flips sign to positive on 4/5 models (`+0.798` to `+2.593`).
  - *Radioactive (greedy argmax):* Non-evasion $p_z \in [2.97\times 10^{-6}, 7.53\times 10^{-3}]$ ($z \in [+5.65, +12.29]$; `574-584`) → Logit Laundering $p_z \in [0.9074, 0.9999]$ (`710-720`). Crucially, $z$-scores flip strongly negative (`-3.588` to `-7.687`).
  - *Extended variants on Llama-3.2-1B:* Evades all 5 STAMP scoring variants (PPL `0.748`, Min-K `0.664`, Min-K++ `0.122`, Lowercase `0.889`, Zlib `0.168`; Table 6, `829-834`) and all 3 Radioactive decoding strategies (Greedy `0.9948`, Top-$k$ `0.9907`, Nucleus `0.9862`; Table 7, `917-920`).
- **Knowledge retention & general utility (Tables 8–11, `942-1346`):**
  - *Copyrighted-book MCQs* (2,000 questions from Claude-Sonnet-4.6 + GPT-5.4; `1562`): Logit Laundering preserves a **56.8% average relative improvement** over foundation models (`44`), staying within 0.1–0.6 points of Non-Evasion (e.g., LA-1B `31.8% → 73.4%` non-evasion vs `72.8%` laundered; Ge-2B `56.2% → 83.6%` vs `83.3%`; Table 8, `952-1045`).
  - *Generation quality* (500-sample benchmark; Table 9, `1057-1063`): Fluency PPL `6.222 → 5.752`, MAUVE `0.178 → 0.255`, LLM-Judge `83.7 → 79.9` (vs Rank-Swap SS: PPL `36.48`, MAUVE `0.055`, Judge `43.9`).
  - *General tasks* (ARC-C, MMLU, TriviaQA, GSM8K, 5-shot, 100 samples/task; `1639`, Table 10 `1088-1241`): Virtually unchanged from Non-Evasion across all 5 models (e.g., Qwen2.5-1.5B MMLU `0.612 → 0.612`, GSM8K `0.560 → 0.590`).
  - *Ablation of confidence scaling* (Table 11, `1293-1346`): Removing adaptive scaling collapses MAUVE on Llama-3.2-1B from `0.107` to `0.016–0.018` and on Qwen2.5-1.5B from `0.151` to `0.017–0.019`.
- **Exploratory counter-defense — True-key Placebo Check (Section 6.4, Table 12, `1354-1367`, `1662`):** Pilot on 10 paragraphs from 1 book ($\gamma=0.25, \delta=3.5$). Comparing the real watermark key's green-token ratio against 10 random placebo keys yields: Clean `+0.0019` (`0.2496` vs `0.2476`), Non-evasion `+0.0278` (`0.2781` vs `0.2503`), Laundered **`-0.0112`** (`0.2400` vs `0.2513`). The *negative shift* flags active key-correlated suppression as a suspicious false negative.

### What This Means for Obfuscation and Detection

- **For obfuscation:** Inference-time contrastive logit subtraction ($\Theta_b - \lambda_t \Theta_c$) decouples *internal knowledge acquisition* from *API-visible statistical artifacts*. Unlike weight editing or data corruption, Bob keeps full value from unauthorized training data while laundering both likelihood-ratio (STAMP) and generation-bias (Radioactive) signals—even when the auditor has API access to logits and tokenizer (`140-142`).
- **What is erased vs untouched:**
  - *Erased (at the API surface):* Paraphrase-based data watermarks (STAMP PPL/Min-K/Min-K++/Zlib and KGW Radioactive green-token bias) and, via simple preprocessing, canary/Unicode injections.
  - *Untouched:* (1) **Base model weights $\Theta_b$** are completely unmodified—white-box weight/representation audits or court-ordered weight inspection would immediately expose the watermarked training signal. (2) **Semantic / factual knowledge** of the copyrighted books is preserved (`+8.3` to `+41.0` MCQ points over foundation; `1041-1045`), so **fictitious-knowledge watermarks** (e.g., Cui et al. 2025, cited in `88`, `1394`) or semantic/QA-based copyright audits remain exposed. (3) **Over-suppression / anti-correlation artifacts:** Subtracting $\lambda_t z_c$ pushes the model *below* the null distribution ($z \in [-3.59, -7.69]$ in Table 5; `-0.0112` shift in Table 12).
- **Arms-race evolution:** Logit Laundering breaks the core assumption of black-box/gray-box auditing—that API logits faithfully reflect $\Theta_b$'s training distribution. However, because $\Theta_c$ is trained blind to the secret key, it tends to **over-subtract** the true-key signal relative to random keys. Thus, switching auditors from **one-sided** ("is green rate > $\gamma$?") to **two-sided / placebo-key differential tests** ("does the real key deviate from random keys in *either* direction?") immediately turns over-laundering into a forensic signal. The next round of the arms race is calibrated laundering (matching random-key baselines without overshooting) vs. multi-key/semantic/fictitious-fact auditing and regulatory weight-access escrow.

### What the Paper Does Not Show

- **Scale & realistic pretraining dilution:** Only 1B–3B models trained for 1 epoch on a tiny corpus (~7,100 documents where copyrighted books are ~70% of the continual-pretraining mix; Table 4, `374-377`). Unclear how $\Theta_c$ performs when $\mathbb{D}_{\text{wm}}$ is a small fraction of a trillion-token pretraining run, or when the provider does not cleanly know which crawled subsets are watermarked.
- **Requires provider-side provenance separation:** Training $\Theta_c$ explicitly requires Bob to partition its own training data into $\mathbb{D}_{\text{pub}}$ vs $\mathbb{D}_{\text{wm}}$ (`246`, `259`, `271`). If unauthorized data is mixed unlabeled into a web crawl, $\Theta_c$ cannot be trained cleanly.
- **Inference latency / serving overhead:** Running an 8-layer auxiliary Transformer + LM head alongside a 1B–3B base model adds substantial serving FLOPs/latency (especially for a 1B model, where 8 layers is ~50% of model depth), which is not benchmarked.
- **Non-paraphrase semantic audits:** No evaluation against fictitious-knowledge injection (Cui et al. 2025), QA-based copyright detection, or two-sided/placebo-calibrated detectors at scale (Table 12 is only 10 paragraphs from 1 book).
- **White-box / model-lineage audits:** Does not address model-stealing lineage (model-to-model derivation), only data-use auditing.

### Leads Worth Fetching

- **Sander et al. (2024)** — *Watermarking Makes Language Models Radioactive* (`[67]`/`[68]`; Radioactive detection).
- **Rastogi / STAMP (`[65]`)** — paired public/private watermark perplexity auditing.
- **Cui et al. (2025)** — *Robust Data Watermarking in Language Models by Injecting Fictitious Knowledge* (ACL 2025 Findings; `[11]`, `1394`) — semantic watermarks that may resist logit laundering.
- **Maini et al. (2024)** — *LLM Dataset Inference* (NeurIPS 2024; `[50]`, `1433`).
- **Meeus et al. (2024)** — *Copyright Traps for Large Language Models* (ICML 2024; `[51]`, `1434`).
- **Ji et al. (2024)** — *Reversing the Forget-Retain Objectives: An Efficient LLM Unlearning Framework from Logit Difference* (NeurIPS 2024; `[34]`, `1417`) — conceptual precursor to contrastive logit subtraction.
