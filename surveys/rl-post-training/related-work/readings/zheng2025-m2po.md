**Source:** *Prosperity before Collapse: How Far Can Off-Policy RL Reach with Stale Data on LLMs?* — [PDF](https://arxiv.org/pdf/2510.01161v2) · [arXiv](https://arxiv.org/abs/2510.01161v2)

## 2026-12-17

- **Contributing-model:** 4-neon-high
- **Purpose:** Grounded read for surveys/rl-post-training (concepts/off-policy-stabilizers.md).
- **Coverage read:** `extract/zheng2025-m2po/html/2510.01161v2.md:1-721` (full text including Appendices A–D).

### Core Mechanism and Claims

- **Empirical diagnosis: "Prosperity before Collapse" and pivotal high-entropy token masking under staleness.**
  - Defines **Stale-\(k\) RL training**: each training step performs 4 model updates (mini-batch size 512 out of batch size 256 prompts \(\times\) 8 responses = 2048 responses), so \(s = 0\) has intra-step staleness \(0\)–\(3\) updates and \(s = 256\) uses trajectories from \(256\)–\(259\) model updates earlier (during the initial \(k\) updates, rollouts come from the base model) (`extract/zheng2025-m2po/html/2510.01161v2.md:73,633`).
  - Under standard GRPO (\(\epsilon = 0.2\)) on Qwen2.5-Math-7B, increasing staleness steadily degrades convergence speed and final accuracy (`extract/zheng2025-m2po/html/2510.01161v2.md:75`).
  - Removing the trust region entirely (\(\epsilon = \infty\), "GRPO no TR") at \(s = 256\) reveals **prosperity before collapse**: before collapsing from uncontrolled variance, unclipped off-policy training substantially outperforms clipped GRPO and sometimes matches on-policy (\(s = 0\)) performance, demonstrating that stale trajectories still contain full learning signal (`extract/zheng2025-m2po/html/2510.01161v2.md:18,26,79-87`).
  - Analyzing \(90\text{M}\) training tokens from Qwen2.5-Math-7B at \(s = 256\) (updates 800–1200) shows average token entropy increases monotonically with \(|r - 1|\), and the most frequently \(\epsilon\)-clipped tokens are high-entropy "pivotal" reasoning tokens (e.g., *First, simplify, determine, Thus, verify, break*) and formatting anchors (`extract/zheng2025-m2po/html/2510.01161v2.md:89-107,713`). Under \(s = 256\), GRPO's clipping ratio rises sharply (\(1.22\%\) on Qwen2.5-32B, \(0.66\%\) on Qwen3-Base-1.7B), choking off these pivotal tokens (`extract/zheng2025-m2po/html/2510.01161v2.md:12,30,539`).

- **M2PO (Second-Moment Trust Policy Optimization): batch-level second-moment masking.**
  - Rather than fixed per-token \(\epsilon\)-clipping (too restrictive on high-entropy tokens) or batch-level KL \(\widehat{\mathrm{KL}} = -\frac{1}{N}\sum_i \log r_i\) (suffers sign cancellation and fails to penalize \(r_i > 1\) because \(-\log r_i < 0\)), M2PO measures the batch distribution gap via the **second moment of log importance ratios** (Eq. (4)) (`extract/zheng2025-m2po/html/2510.01161v2.md:123-147`):
    \[
    \hat{M}_2 = \frac{1}{N}\sum_{i=1}^{N} \hat{M}_{2,i} = \frac{1}{N}\sum_{i=1}^{N}\left(\log \frac{\pi_{\theta}(a_i \mid s_i)}{\pi_{\text{behav}}(a_i \mid s_i)}\right)^2.
    \]
  - **Theoretical guarantee (Theorem 5.1, Appendix C):** Assuming bounded ratios \(1/R \le r \le R\), \(M_2\) upper-bounds the Pearson \(\chi^2\) divergence (importance-weight variance) (`extract/zheng2025-m2po/html/2510.01161v2.md:149-180,645-703`):
    \[
    \chi^2(\pi_{\text{new}} \,\|\, \pi_{\text{behav}}) = \mathbb{E}_{\pi_{\text{behav}}}[(r - 1)^2] \le R^2\,M_2.
    \]
  - **Algorithm 1 (M2PO Masking) & objective (Eq. (5)):** Initialize \(\mathbf{M}_i = \texttt{True}\) for all tokens. Restrict the candidate set \(\mathcal{T}\) to PPO-style "trust-region tokens" where \((A > 0 \land r > 1)\) or \((A < 0 \land r < 1)\). While \(\operatorname{mean}_{i \in \mathcal{T}} \hat{M}_{2,i} > \tau_{M_2}\), greedily mask out \(j = \arg\max_{i \in \mathcal{T}} \hat{M}_{2,i}\) (\(\mathbf{M}_j \leftarrow \texttt{False}\), \(\mathcal{T} \leftarrow \mathcal{T} \setminus \{j\}\)) (`extract/zheng2025-m2po/html/2510.01161v2.md:185-207`). Optimize the masked importance-weighted GRPO objective (no KL penalty, loss averaged over all tokens) (`extract/zheng2025-m2po/html/2510.01161v2.md:207-217,633`):
    \[
    \mathcal{J}_{\text{M2PO}}(\theta) = \frac{1}{\sum_{i=1}^{G} |o_i|} \sum_{i=1}^{G} \sum_{t=1}^{|o_i|} \mathbf{M}_{i,t} \frac{\pi_{\theta}(o_i \mid q)}{\pi_{\theta_{\text{behav}}}(o_i \mid q)} A_{i,t}, \qquad \mathbf{M}_{i,t} \in \{0, 1\}.
    \]
    (Note Eq. (5) writes sequence-level notation \(\pi_{\theta}(o_i \mid q)/\pi_{\theta_{\text{behav}}}(o_i \mid q)\) inside the token sum, whereas Section 5.1/5.2 and Algorithm 1 define per-token \(r_i = \pi_{\theta}(a_i \mid s_i)/\pi_{\text{behav}}(a_i \mid s_i)\) and per-token masking (`extract/zheng2025-m2po/html/2510.01161v2.md:128,142,185-213`).)
  - Single threshold \(\tau_{M_2} = 0.04\) is used unchanged across all 6 models and staleness levels; ablation on Llama-3.2-3B-Instruct and Qwen2.5-Math-7B (Figure 8) shows broad insensitivity except at extremely small (over-restrictive) or very large (collapse) values (`extract/zheng2025-m2po/html/2510.01161v2.md:205,537,541,633`).

- **Experimental results and M2PO's tested staleness limit (Section 6, Appendices B & D):**
  - Setup: verl + vLLM, DeepScaleR math training data, 1000 steps, AdamW (\(\text{lr}=10^{-6}\), \(\beta_1=0.9, \beta_2=0.999\), wd \(0.01\)), batch 256 prompts (8 responses/prompt, mini-batch 512), temp 1.0, context 4k (Qwen2.5-Math-7B) or 16k (other 5 models); evaluated every 50 steps across 8 math benchmarks (AIME24/25 avg@16; AMC23/24, Math500, Gaokao, Minerva, Olympiad avg@4), reporting the **best-average checkpoint** (`extract/zheng2025-m2po/html/2510.01161v2.md:230-232,631-635`).
  - **Table 1 — 8-benchmark average accuracy (%) at \(s = 256\) vs. on-policy GRPO (\(s = 0\)):**
    - Llama-3.2-3B-Instruct: GRPO (\(s=0\)) \(25.2\), GRPO (\(s=256\)) \(22.5\), GSPO (\(s=256\)) \(22.6\), **M2PO (\(s=256\)) \(25.3\)** (`extract/zheng2025-m2po/html/2510.01161v2.md:258-298`).
    - Qwen2.5-Math-7B: GRPO (\(s=0\)) \(49.3\), GRPO (\(s=256\)) \(45.7\), GSPO (\(s=256\)) \(44.7\), **M2PO (\(s=256\)) \(48.8\)** (`extract/zheng2025-m2po/html/2510.01161v2.md:300-340`).
    - Qwen3-Base-1.7B: GRPO (\(s=0\)) \(33.0\), GRPO (\(s=256\)) \(30.4\), GSPO (\(s=256\)) \(30.1\), **M2PO (\(s=256\)) \(36.6\)** (`extract/zheng2025-m2po/html/2510.01161v2.md:342-382`).
    - Qwen3-Base-4B: GRPO (\(s=0\)) \(50.7\), GRPO (\(s=256\)) \(40.1\), GSPO (\(s=256\)) \(43.2\), **M2PO (\(s=256\)) \(51.3\)** (\(+11.2\) pts over GRPO \(s=256\)) (`extract/zheng2025-m2po/html/2510.01161v2.md:223,384-424`).
    - Qwen3-Base-8B: GRPO (\(s=0\)) \(53.6\), GRPO (\(s=256\)) \(46.7\), **M2PO (\(s=256\)) \(55.1\)** (GSPO omitted in Table 1 for 8B and 32B) (`extract/zheng2025-m2po/html/2510.01161v2.md:426-456`).
    - Qwen2.5-32B: GRPO (\(s=0\)) \(51.6\), GRPO (\(s=256\)) \(47.0\), **M2PO (\(s=256\)) \(52.6\)** (`extract/zheng2025-m2po/html/2510.01161v2.md:458-488`).
  - **Other baselines at \(s = 256\) (Llama-3.2-3B-Instruct, Figure 6):** AREAL, TOPR, GPPO, and CISPO all fail to maintain stability and break down early at \(s = 256\); only GSPO stays stable (with noticeable degradation) (`extract/zheng2025-m2po/html/2510.01161v2.md:507,513`).
  - **Clipping reduction & stability dynamics (Figures 7 & 9):** Over full training at \(s = 256\), M2PO drops average token clipping ratio by \(> 10\times\): from \(1.22\%\) (GRPO \(s=256\)) to **\(0.06\%\)** on Qwen2.5-32B (vs. \(0.05\%\) for GRPO \(s=0\)), and from \(0.66\%\) to **\(0.02\%\)** on Qwen3-Base-1.7B (vs. \(0.07\%\) for GRPO \(s=0\))—explaining why M2PO (\(s=256\)) beats GRPO (\(s=0\)) on 4/6 models (`extract/zheng2025-m2po/html/2510.01161v2.md:501,509,531,539`). M2PO also suppresses \(\hat{M}_2\) spikes and keeps KL more stable than GRPO (\(s=256\)) despite clipping \(20\times\) fewer tokens (`extract/zheng2025-m2po/html/2510.01161v2.md:555-557`).
  - **Staleness sweep and actual staleness limit (Appendix D, Figure 11):** Tested at \(s \in \{0, 32, 64, 128, 256\}\) on Qwen2.5-Math-7B; higher staleness slightly delays early accuracy gain (due to base-model warmup rollouts) but all curves converge to nearly the same accuracy without collapse (`extract/zheng2025-m2po/html/2510.01161v2.md:719-721`). **Crucial caveat on the "staleness limit":** \(s = 256\) (256–259 model updates, or 64 training iterations of 4 mini-batch updates each at AdamW \(\text{lr} = 10^{-6}\)) is the *maximum staleness tested*—the paper never pushes \(s\) beyond \(256\) to find where M2PO actually breaks (`extract/zheng2025-m2po/html/2510.01161v2.md:12,73,633,721`).

### Relevance to Survey

- Represents a **batch-adaptive variance/second-moment trust-region masking** stabilizer distinct from both fixed per-token ratio clipping (PPO/GRPO/DAPO/CISPO) and additive drift correction (SC/SeqSC) (`extract/zheng2025-m2po/html/2510.01161v2.md:28,137-147,185-205`).
- Documents the **pivotal high-entropy token clipping bottleneck** under staleness: fixed \(\epsilon\)-clipping scales clipping rate up sharply with staleness and selectively kills high-entropy reasoning-fork tokens, whereas budget-based outlier masking (\(0.02\%\)–\(0.06\%\) masked tokens) recovers on-policy accuracy at \(s = 256\) (`extract/zheng2025-m2po/html/2510.01161v2.md:105,539,713`).
- Important comparison point for `concepts/off-policy-stabilizers.md`: M2PO operates in a **low-LR AdamW (\(\text{lr}=10^{-6}\)), moderate-batch (512 seqs/update), pure-staleness** regime where per-update policy movement is small (even 256 updates corresponds to modest KL), and does *not* address numerical/quantization TIM (mismatch between vLLM rollout probabilities and FSDP trainer probabilities) or score-centering drift (`extract/zheng2025-m2po/html/2510.01161v2.md:633`).

### Limitations and What It Does Not Show

- **True staleness breaking point is never located:** Despite the title ("How Far Can Off-Policy RL Reach"), experiments stop at \(s = 256\) model updates (64 steps \(\times\) 4 updates/step); no \(s = 512, 1024,\) or unbounded-age asynchronous runs are reported (`extract/zheng2025-m2po/html/2510.01161v2.md:73,721`).
- **Low effective policy-drift rate per stale update:** With AdamW \(\text{lr} = 10^{-6}\) and batch 512 responses per update, 256 updates may correspond to a much smaller policy KL than 64 steps of high-LR SGD (\(\text{lr} = 10^{-2}\) or \(0.03\)) in `marek2026-score-centering` and `liu2026-drift-distance`; raw update counts are not directly comparable across optimizers/LRs without matching \(\mathrm{KL}(q \,\|\, p)\) (`extract/zheng2025-m2po/html/2510.01161v2.md:633`).
- **Best-checkpoint selection & single-seed reporting:** Table 1 reports the *best* average checkpoint out of evaluations every 50 steps (not final checkpoint) with no multi-seed variance bars or collapse-rate statistics (`extract/zheng2025-m2po/html/2510.01161v2.md:232,635`).
- **No numerical/quantization TIM or MoE evaluation:** Only dense models (1.7B–32B) with standard vLLM rollout precision are tested; quantized samplers (FP8/INT8/FP4 KV), MoE router divergence, and train-inference mismatch (vs. pure checkpoint staleness) are never evaluated—and M2PO's masking introduces residual drift on masked tokens (`extract/zheng2025-m2po/html/2510.01161v2.md:207,230,631`).
- **No M2PO on-policy (\(s=0\)) row or TIS/MIS/SC baselines:** Table 1 omits M2PO at \(s=0\) (only GRPO \(s=0\) is shown, though prose on line 501 accidentally mentions "M2PO with \(s=0\)" before comparing against "GRPO with \(s=0\)"), omits GSPO on 8B and 32B, and does not compare against TIS/MIS/DAPO clip-higher (`extract/zheng2025-m2po/html/2510.01161v2.md:426-488,501,513`).
- **Theorem 5.1 requires a priori bounded \(r \in [1/R, R]\):** The \(\chi^2 \le R^2 M_2\) bound scales quadratically with the worst-case ratio \(R\), which can be huge before extreme tokens are masked (`extract/zheng2025-m2po/html/2510.01161v2.md:153,178`).
- **Unmasked non-trust-region tokens:** Because M2PO only constrains \((A>0, r>1)\) or \((A<0, r<1)\), tokens with \((A>0, r \ll 1)\) or \((A<0, r \gg 1)\) are never masked by Algorithm 1 (unlike dual-clip PPO), which could expose negative-advantage \(r \gg 1\) variance under heavier mismatch (`extract/zheng2025-m2po/html/2510.01161v2.md:207`).

### Leads Worth Fetching

- **Wang et al. (2025a)** — *Beyond the 80/20 rule: High-entropy minority tokens drive effective reinforcement learning for LLM reasoning* (`arXiv:2506.01939`): empirical basis for high-entropy pivotal reasoning tokens clipped by GRPO (`extract/zheng2025-m2po/html/2510.01161v2.md:595,713`).
- **Su et al. (2025)** — *Klear-Reasoner: Advancing reasoning capability via gradient-preserving clipping policy optimization (GPPO)* (`arXiv:2508.07629`): gradient-preserving clipping baseline that collapses under \(s = 256\) here (`extract/zheng2025-m2po/html/2510.01161v2.md:36,513,593`).
- **Arnal et al. (2025)** — *Asymmetric REINFORCE for off-policy reinforcement learning: Balancing positive and negative rewards* (`arXiv:2506.20520`): asymmetric trust-region treatment of positive vs. negative advantages (`extract/zheng2025-m2po/html/2510.01161v2.md:36,565`).
- **Zhong et al. (2025)** — *StreamRL* (`arXiv:2504.15930`) and **He et al. (2025)** — *RhymeRL* (`arXiv:2508.18588`): asynchronous disaggregated RL systems motivating large-staleness tolerance (`extract/zheng2025-m2po/html/2510.01161v2.md:22,574,608`).
- **Noukhovitch et al. (2024)** — *Asynchronous RLHF: Faster and more efficient off-policy RL for language models* (`arXiv:2410.18252`): earlier off-policy staleness characterization in RLHF (`extract/zheng2025-m2po/html/2510.01161v2.md:22,585`).
