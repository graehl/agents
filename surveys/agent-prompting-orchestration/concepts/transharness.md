# TransHarness — execution-context triggers and cross-task replay for transferable harness evolution

Read method: full-text extract read (method, experiments, ablations, analysis), 2026-11-29 (4-neon).
Full text: [HTML](https://arxiv.org/html/2611.33757v1) ·
[PDF](https://arxiv.org/pdf/2611.33757) ·
[local extract](../related-work/extract/xia2026transharness/html/2611.33757.md).
arXiv 2611.33757v1 (2026-11-25). Xia, Wang, Tong, Liu, Lian, Huang, Liu, Wei, Wang.

**What it is.** Evolves selective intervention policies $u = (s, g, c)$ — harness location $s$, executable execution-context trigger $g(h_t, e_t)$, and diagnostic reassessment guidance $c$ — from **same-task success–failure trajectory pairs** $\rho = (\tau^+, \tau^-)$ under a base harness $H_0$ (`2611.33757.md:71-112`). Candidate policies go through three cheap gates before target deployment:
1. **Authoring review + optional rework** against the motivating pair to keep guidance grounded in current-task evidence rather than unconditional repair obligations (`:160-162`).
2. **Cross-task replay gate on archived histories** (zero fresh candidate rollouts): $G(\mathbf{n}(u)) = \mathbb{I}[n_\pm / N < 0.9] \cdot \mathbb{I}[n_- \ge n_+]$, rejecting indiscriminate triggers and triggers that single out already-succeeding runs more often than failures (`:172-182`).
3. **Independent semantic selection** ($v_d, v_s, v_a$): supported diagnosis, independence from source solution, and corrective action grounded in failed checks or explicit task requirements (`:182-188`).

**Core analytical result (exposure $\times$ conditional value).** For a strong baseline with success rate $p_0$, rescue rate $r$, and regression rate $q$, net gain is $\Delta = (1 - p_0)r - p_0 q$, so positive transfer requires $q < \frac{1-p_0}{p_0} r$ (`:138-158`). As frontier models improve ($p_0 \uparrow$), disruption to already-succeeding runs dominates; indiscriminate always-on instructions lose value rapidly.

**Evidence and regime** (`single-source`, $N=3$ independent evaluation runs per config):
- *Independent evolution set:* 100 difficulty-ranked tasks from SWE-bench Pro across 11 repositories (disjoint from DeepSWE's 91 repos; 3 runs each = 300 archived trajectories; domain $D_{\mathrm{TV}} = 0.70$ to DeepSWE, $0.64$ to Terminal-Bench) (`:608, 636, 648`).
- *Main transfer results:* Improves DeepSeek V4.1 Flash, GLM-5.3 Flash, and Qwen3.8-Flash-Next across both lightweight (Mini-SWE, Terminus 2) and native harnesses (DeepSeek Harness, ZCode, Qwen Code). DeepSeek reaches **76.4%** on DeepSWE v1.1 (paired 95% CI $[-2.4, 8.8]$) and **95.5%** on Terminal-Bench 2.1 (CI $[-1.1, 12.4]$), +2.4 and +5.6 pp over GPT-6 Astra (`:646`). Qwen Code gains +7.9 pp on DeepSWE (`:646`).
- *Head-to-head on DeepSWE v1.1 (Mini-SWE + DeepSeek):* Meta-Harness +2.0 evolve / **−4.1** DeepSWE; Self-Harness +0.3 net (+13.3 rec / −13.0 reg); RRSI +0.3 net (+11.5 rec / −11.2 reg; no RRSI candidate passed its acceptance rule); TransHarness **+3.2 net** (+13.0 rec / −9.7 reg) at the lowest evolution cost (**132.7M tokens** vs >99% fresh-execution cost in Meta-Harness/Self-Harness) (`:640, 652, 686`).
- *Ablations on DeepSWE v1.1 (Table 4, `:656-672`):*
  - Full TransHarness: **76.4%** (+13.0 rec, −9.7 reg)
  - w/o learned triggers (deliver at first eligible event ≈ always-on boot): **72.6% (−3.8)** (reg jumps to −13.3)
  - w/o reassessment (prescribed rigid fix instead of evidence-based reassessment): **65.5% (−10.9)** (rec drops to +8.8, reg jumps to −16.5)
  - w/o construction review (14 unreviewed vs 7 reviewed policies): **67.3% (−9.1)**

**Limitations / what it does not show.** Main paired CIs for DeepSeek on DeepSWE and Terminal-Bench still straddle zero (`:646`); source budget <75 tasks (25 or 50 tasks) regressed below base due to higher regression rate (17.1 vs 9.7 at 50 vs 100 tasks, `:684`). Tested on coding/terminal tasks with verifiable tests, not open-ended ML/UI domains.

**Relevance to `~/agents` boot triage & harness evolution.** Direct empirical validation of two core principles: (1) relocating always-on boot rules to selective execution-context triggers cuts regressions on already-succeeding runs; (2) phrasing rules as *diagnostic reassessment against current requirements/evidence* beats rigid checklists by >10 pp; (3) **archived-trace replay gating** ($n_- \ge n_+, n_\pm / N < 0.9$) eliminates >99% of candidate verification cost while filtering over-triggering rules.
