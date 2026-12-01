**Source:** *Exact Quantile Balancing and Load-Error Injection for Mixture-of-Experts* — [PDF](https://arxiv.org/pdf/2609.28053) · [arXiv](https://arxiv.org/abs/2609.28053)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Grounded reading for `concepts/moe-load-balancing.md` in the frontier LLM techniques survey.
- **Coverage read:** Full paper including Abstract, Sections 1–6, and Appendices A–E (`extract/neitemeier2026-eqb/html/2609.28053.md:1-1023`).

### Claims and Verified Numbers

- **Two-scale problem framing:** Separates *global balance* (over all tokens in an optimizer step \(\mathcal{B}_{\mathrm{g}}\), preventing expert under-utilization) from *local balance* (within a rank-local EP microbatch \(\mathcal{B}_{\mathrm{l}}\), governing dispatch/compute skew). Imbalances across microbatches can cancel globally, and a token-independent expert bias \(b \in \mathbb{R}^E\) cannot adapt to per-microbatch routing skew (`extract/neitemeier2026-eqb/html/2609.28053.md:13,17,31,51`).
- **Quantile Balancing (QB) background (`Su, 2026`, *Travels in MoE: 6*, `https://spaces.ac.cn/archives/11619`):** Formulates balanced top-\(K\) assignment as an LP dual over expert biases \(b\); for cutoff \(\tau_t = (z_t + b^{(q)})_{[K+1]}\), sets \(\widehat{b}_e^{(q+1)} = \operatorname{quantile}_{K/E}\{\tau_t - z_{t,e} : t \in \mathcal{B}_{\mathrm{g}}\}\) and centers \(b^{(q+1)} = \widehat{b}^{(q+1)} - \operatorname{mean}(\widehat{b}^{(q+1)})\mathbf{1}\), removing both auxiliary loss and controller step-size \(u\) (`extract/neitemeier2026-eqb/html/2609.28053.md:33-45,344,354,415-437`). Prior distributed implementations either average rank-local quantiles (`Su, 2026`; `Dial, 2026` / MARIN), which is partition-dependent because quantiles do not commute with averaging, or all-reduce a coarse histogram (`Kimi Team, 2026` / Kimi K3), which introduces bin-width error (`extract/neitemeier2026-eqb/html/2609.28053.md:15,47,354`).
- **Exact Quantile Balancing (EQB):** Uses two-pass 8-bit BF16 radix selection (high byte, then low byte restricted to the target high-byte bin) across DP ranks to compute the *exact* global-batch BF16 empirical quantile (`extract/neitemeier2026-eqb/html/2609.28053.md:67-73,475-489`). Communication is \(2E \cdot 256\) int32 counts per layer, independent of token count \(T\): \(0.5\text{ MiB/layer}\) for \(E=256\), or \(24\text{ MiB/step}\) across 48 MoE layers—\(128\times\) smaller than a full \(2^{16}\)-bin BF16 histogram (`extract/neitemeier2026-eqb/html/2609.28053.md:75-77`).
- **Load-Error Injection (LEI):** Derives both GShard auxiliary loss and LEI as straight-through estimators (STEs) of \(\mathcal{L}_{\mathrm{bal}} = \frac{1}{2}\|F - Q\|_2^2\) (`extract/neitemeier2026-eqb/html/2609.28053.md:81-115,491-602`). GShard uses mean normalized probabilities \(P^{\mathrm{G}}\) as the STE surrogate, coupling experts through a probability-dependent Jacobian; LEI uses mean unnormalized scores \(P_e^{\mathrm{L}} = |\mathcal{B}_{\mathrm{l}}|^{-1}\sum_t s_{t,e}\), giving a constant diagonal Jacobian and injecting \(\operatorname{grad}_{s_{t,e}} \mathrel{+}= \eta \rho_e\) where \(\rho_e = f_e(\mathcal{B}_{\mathrm{l}})/\bar{f}(\mathcal{B}_{\mathrm{l}}) - 1\) (`extract/neitemeier2026-eqb/html/2609.28053.md:117-149`).
- **Stability finding (normalized LEI):** Unbounded score-side gradients from *both* GShard and LEI cause runaway SWA attention logit log-sum-exp (LSE) (`extract/neitemeier2026-eqb/html/2609.28053.md:151-163,640`). Bounding the residual via \(\widetilde{\rho} = \rho \cdot \tanh(\xi)/\xi\) with \(\xi = \|\rho\|_\infty / c\) preserves STE direction and zero-centering while keeping attention LSE stable (`extract/neitemeier2026-eqb/html/2609.28053.md:157-163`).
- **Experimental setup:** 7.5B total / 0.5B active decoder-only MoE, 50 layers (2 dense + 48 MoE), 4:1 SWA:full attention, \(E=256\) routed + 1 shared expert, \(K=6\), sigmoid routing with bias on logits, 128k vocab, 16,384 seq len, 64 DP ranks, 576 seqs/global batch (`extract/neitemeier2026-eqb/html/2609.28053.md:167-169,608-610`). MaxVio is reported as the *worst-layer* mean over the final 1,000 steps (`extract/neitemeier2026-eqb/html/2609.28053.md:173,628`).
- **100B-token ablation (Table 1 & Appendix Table 3, 6-benchmark English mean BPB \(\downarrow\)):**
  - Rank-avg. QB: Global MaxVio \(0.92\), Local MaxVio \(5.96\), Mean BPB \(0.6782\).
  - EQB: Global \(0.74\) (\(-19.4\%\)), Local \(5.38\) (\(-9.8\%\)), Mean BPB **\(0.6570\)** (best on all 6 English benchmarks vs. Rank-avg. QB).
  - EQB + GShard loss: Global \(0.71\), Local \(4.71\), Mean BPB \(0.6853\).
  - EQB + LEI: Global \(0.60\), Local \(3.49\), Mean BPB \(0.6758\).
  - EQB + norm. GShard loss: Global \(0.74\), Local \(4.30\), Mean BPB \(0.6758\).
  - EQB + norm. LEI: Global \(0.60\), Local \(3.52\), Mean BPB \(0.6720\) (`extract/neitemeier2026-eqb/html/2609.28053.md:175-273`).
- **500B-token comparison & \(\eta\) sweep (Table 2 & Appendix Tables 4–5, 4-benchmark accuracy \(\uparrow\): MMLU, ARC, HellaSwag, TriviaQA):**
  - EQB (\(\eta=0\)): Global \(0.44\), Local \(5.14\), Avg Acc \(48.25\%\) (MMLU \(41.36\), ARC \(50.05\), HSwag \(63.53\), TriviaQA \(38.06\)).
  - EQB + norm. LEI (\(\eta=5\times 10^{-6}\)): Global \(0.94\), Local \(4.68\), Avg Acc **\(50.53\%\)** (MMLU \(43.53\), ARC \(54.05\), HSwag \(64.85\), TriviaQA \(39.68\)).
  - EQB + norm. LEI (\(\eta=2\times 10^{-5}\), highlighted in Table 2): Global \(0.63\), Local \(4.15\), Avg Acc \(48.56\%\) (MMLU \(41.38\), ARC \(51.49\), HSwag \(63.53\), TriviaQA \(37.83\)).
  - EQB + norm. LEI (\(\eta=8\times 10^{-5}\)): Global \(0.48\), Local **\(3.54\)**, Avg Acc \(48.00\%\) (`extract/neitemeier2026-eqb/html/2609.28053.md:275-312,817-873`).

### Implications for Frontier LLM Architecture Design

- Shows that global-only bias balancing (even exact QB) leaves large microbatch-level skew (Local MaxVio \(5.14\)–\(5.38\), i.e., worst expert getting \(>6\times\) uniform load in the worst layer) in high-expert-count (\(E=256\)), long-context (16K) MoEs.
- EQB is a clean, exact, partition-invariant, step-size-free distributed drop-in for global expert-bias computation with negligible (\(24\text{ MiB/step}\)) communication.
- De-coupling local balance from probability-normalized GShard gradients via bounded STE injection (normalized LEI) offers a cleaner Pareto frontier between local microbatch balance and quality—while flagging that unbounded local router-gradient terms can destabilize SWA attention logits.

### What the Paper Does NOT Show

- **No comparison to `wang2024-lossfree` (DeepSeek-V3 sign-update bias controller):** EQB is compared only against rank-averaged QB, not against the standard \(b_i \leftarrow b_i + u\operatorname{sign}(e_i)\) controller (nor Kimi K3's histogram QB) (`extract/neitemeier2026-eqb/html/2609.28053.md:175-263,352-354`).
- **Single scale, single seed, no variance bars:** Authors explicitly note one 7.5B/0.5B architecture and one seed without variance estimates (`extract/neitemeier2026-eqb/html/2609.28053.md:321-323`).
- **100B vs. 500B quality reversal:** At 100B tokens, *pure* EQB beats every local-balance variant on 6-benchmark English mean BPB (\(0.6570\) vs. \(0.6720\) for EQB + norm. LEI), whereas at 500B tokens \(\eta=5\times 10^{-6}\) jumps +2.28% in accuracy over \(\eta=0\) while *worsening* Global MaxVio from \(0.44\) to \(0.94\)—the mechanism for this non-monotonic \(\eta\) behavior is not explained.
- **No measured EP throughput:** Local MaxVio is used as a proxy; actual wall-clock EP dispatch/compute speedup is not measured (`extract/neitemeier2026-eqb/html/2609.28053.md:323`).
- **Unmatched hyperparameter sweep at 500B:** Normalized GShard is not carried to 500B tokens, so the 500B comparison only contrasts EQB vs. EQB + norm. LEI (`extract/neitemeier2026-eqb/html/2609.28053.md:275-312`).

### Leads Worth Fetching

- Jianlin Su (Feb 2026), *Travels in MoE: 6. Promoting load balance via optimal assignment* (`https://spaces.ac.cn/archives/11619`) — original Quantile Balancing derivation.
- Larry Dial (Apr 2026), *Mixture of experts quantile balancing: Validated at 32B-A5B (1e22 FLOPs) scale* (`https://openathena.ai/blog/quantile-balancing/`) — MARIN implementation and larger-scale QB results.
- Kimi Team (2026), *Kimi K3: Open frontier intelligence* — histogram-based distributed QB and balanced-assignment dual derivation.
