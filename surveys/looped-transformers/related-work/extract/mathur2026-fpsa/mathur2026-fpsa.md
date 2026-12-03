**Source:** *Closing the Loop with Fixed-Point Self-Attention* — [PDF](https://arxiv.org/pdf/2611.40535) · [arXiv](https://arxiv.org/abs/2611.40535)

# Closing the Loop with Fixed-Point Self-Attention

Mrinal Mathur\* Google Research Barak A. Pearlmutter<sup>†</sup> Maynooth University Sergey Plis<sup>‡</sup> Georgia State University

### Abstract

In a standard transformer, each layer computes attention once: queries examine keys, select values, and move on. Fixed-Point Self-Attention (FPSA) revisits that computation by iterating the attention state within a layer until it approximately stabilizes. Values V are derived from the layer input and held fixed, while queries and keys are recomputed from an evolving state  $Z_t$  until the representation approaches an equilibrium,  $Z^* = f(Z^*)$ . FPSA preserves the parameter count of the underlying attention block and can be inserted into existing architectures with only local changes to the attention module. Easy inputs often stabilize in 2–3 iterations, while harder ones may require substantially more. Compared with repeating full transformer blocks, FPSA iterates only the attention step, keeping overhead moderate: a median of 3–6 steps per layer corresponds to roughly  $1.6 \times$  GFLOPs and  $1.3\text{--}1.4\times$  wall-clock time over a size-matched BERT-Base baseline. FPSA improves reproduced encoder baselines on GLUE (+10.1 avg.) and SQuAD (+15.1F1), yields consistent gains on vision and vision-language tasks, and transfers to 7B decoder-only models under matched LoRA fine-tuning. These results establish in-layer fixed-point refinement as a highly versatile and parameter-efficient architectural primitive, offering a compelling new direction for adaptive computation across deep learning modalities.

### 1 Introduction

Transformers [44] are a standard backbone for language and vision models. Their core operation, self-attention, computes an input-dependent alignment matrix and applies it once to the value vectors. This single-pass design is effective but rigid: every input receives the same depth of intra-layer computation, even when some examples appear easy and others would plausibly benefit from additional refinement. The issue is particularly visible in encoder-style transformers, which lack autoregressive test-time "thinking" and therefore behave largely as fixed-depth feed-forward networks [13, 28, 32, 33].

A common response is to add adaptive computation around the transformer block: extra layers, early exits, halting modules, retrieval, or memory mechanisms [20, 25, 34]. These methods can be effective, but they often change the architecture substantially, increase parameter count, or add complexity outside the core attention mechanism. In contrast, this paper asks a narrower question: can the attention computation itself be refined iteratively while leaving the surrounding transformer block largely unchanged?

We answer this question with *Fixed-Point Self-Attention* (FPSA), a parameter-preserving modification of self-attention that iteratively refines each layer's alignment matrix toward a fixed point at test time (Figure 1). Instead of computing a single alignment matrix from the current representation and immediately moving on, FPSA treats attention as an in-layer dynamical system. The values remain fixed, while the queries and keys are recomputed from an evolving latent state until the update approximately stabilizes. In our experiments, this gives the layer a mechanism for allocating more computation to harder inputs and less to easier ones without repeating the entire transformer block.

<sup>\*</sup>Corresponding Author

<sup>&</sup>lt;sup>†</sup>Department of Computer Science, Maynooth University, Co. Kildare, Ireland

<sup>&</sup>lt;sup>‡</sup>TReNDS Center, Georgia State University

This design choice matters because the location of the iteration determines both cost and expressive bias. Repeating a full transformer block recurses through attention, residual pathways, and the MLP, which substantially increases the cost per refinement step and behaves like weight-tied extra depth. FPSA instead places the iterative loop inside attention itself. Since attention is the part of the block that builds token-to-token structure, refining it directly gives the model a way to sharpen or revise relational structure before the more expensive feed-forward sublayer is applied. In this sense, FPSA aims to add adaptive internal computation at the point where context is formed rather than around the entire layer.

The paper makes two kinds of contributions. First, on the theoretical side, we show that under local contractivity assumptions the FPSA update map admits a unique local fixed point, making implicit differentiation well-posed. We further connect the practical stopping rule to the theory: the final-step residual bounds the forward error to equilibrium, and under standard smoothness assumptions the same tolerance controls the error of the approximate implicit gradient up to conditioning factors. Finally, we formalize masked implicit differentiation as the exact gradient of a restricted equilibrium problem and give a small-bias guarantee when the omitted coordinates are weakly coupled and low-salience.

Second, on the empirical side, we evaluate the same underlying mechanism across several settings. In controlled encoder experiments, FPSA improves reproduced size-matched baselines on GLUE and SQuAD with measurable but non-trivial overheads (about 1.6× GFLOPs and 1.3–1.4× latency relative to a size-matched BERT-Base baseline). We also observe encouraging transfer to vision, vision-language, long-context

<span id="page-1-0"></span>![](_page_1_Figure_3.svg)

Figure 1: Architecture of a single SELF-Transformer encoder layer. The FPI loop (amber) iterates only the attention sub-computation: Q, K are recomputed from an evolving z<sup>k</sup> while V remains fixed. After convergence, z ∗ passes through a standard Pre-LN residual block. Gradients use Neumann-series implicit differentiation.

stress tests, and 7B decoder-only models under matched LoRA fine-tuning. Our experiments demonstrate that in-layer fixed-point refinement is a highly effective, parameter-efficient architectural primitive with broad applicability across language, vision, and multimodal modalities

Terminology. Throughout this paper, FPSA (Fixed-Point Self-Attention) refers to the core attention mechanism. When integrated into specific architectures, we use: SELF-Transformer (BERT-Base + FPSA for language), SELF-ViT (ViT-B/16 + FPSA for vision), and SELF-VLTransformer (multimodal fusion with FPSA). We also introduce FPSA-LH (FPSA with Learned Halting), a variant that replaces the fixed tolerance ϵ with a learned ACT-style halting policy (Appendix [H\)](#page-23-0).

The remainder of the paper reviews related work ([§2\)](#page-1-1), presents the method and convergence analysis ([§3\)](#page-2-0), reports results with compute accounting ([§4\)](#page-4-0), and discusses limitations and future directions ([§5\)](#page-9-0).

# <span id="page-1-1"></span>2 Related Work

Adaptive computation and halting Adaptive computation has long aimed to allocate more work to harder inputs and less to easier ones. Early formulations include Adaptive Computation Time (ACT) for recurrent networks [\[18\]](#page-11-6), followed by learned halting mechanisms such as PonderNet [\[4\]](#page-10-1), as well as depth-skipping and early-exit strategies [\[23,](#page-11-7) [42\]](#page-12-1). In transformers, recent approaches such as Mixture-of-Depths route tokens through different amounts of block-level compute [\[35\]](#page-12-2). FPSA is

related in spirit but differs in mechanism: instead of routing tokens across layers or adding auxiliary halting networks around the block, it refines the *attention computation itself* within a layer, with adaptivity emerging from convergence and early stopping of the in-layer fixed-point process.

**Recurrent and looped transformers** The closest architectural relatives are models that reuse transformer parameters across repeated depth steps. Universal Transformers [9] tie parameters across recurrent refinement steps of the whole layer, and recent looped-transformer work studies weight-tied depth as an architectural prior for iterative computation and reasoning [17, 47, 37]. Concurrent work by [15] scales recurrent-depth transformers to 3.5B parameters, looping entire transformer blocks (attention + FFN + LayerNorm) at test time to improve reasoning. Their results strengthen the broader case that iterative refinement is a useful inductive bias. These papers strengthen the case that repeated application of shared parameters can induce useful algorithmic or reasoning behavior. FPSA shares that high-level motivation, but places the loop at a narrower location: we iterate only the self-attention update while leaving the residual/FFN pathway outside the loop. This distinction matters because looping a full transformer block behaves like weight-tied extra depth, whereas FPSA specifically targets repeated refinement of token-to-token alignments at lower per-step cost.

**Fixed-point and implicit-depth models** FPSA is also connected to the literature on recurrent back-propagation, equilibrium computation, and implicit differentiation [2, 30, 27]. Deep Equilibrium Models (DEQs) [3] showed how fixed points can be used to represent effectively infinite depth with constant-memory implicit gradients, while subsequent work analyzed training stability and practical differentiation through equilibrium layers [16, 24, 6]. Our setting is more specific than standard DEQs: rather than treating the entire layer or network as an equilibrium module, we solve a fixed point only for the attention sub-computation. This yields a different trade-off: less expressive recurrence per iteration than full-layer equilibrium models, but a more targeted mechanism for repeatedly revising contextual alignments while preserving the surrounding transformer block.

**Complementarity with Mixture-of-Experts.** MoE architectures [39, 14, 35] adapt width per token; FPSA adapts depth. These axes are orthogonal and composable. In MoE settings where FFN cost is already sparse, FPSA's per-step advantage over block-level looping diminishes, but its contractivity guarantee [45, 26] persists regardless of FFN structure.

**Positioning of FPSA** Taken together, prior work spans three nearby ideas: *adaptive compute* that decides how much depth or routing to use, *looped transformers* that repeatedly apply shared transformer blocks, and *equilibrium models* that define representations implicitly through fixed points. FPSA sits at their intersection but is not identical to any one of them. It is adaptive like ACT-style methods, recurrent like looped transformers, and trained with equilibrium-style implicit gradients, yet its core inductive bias is specifically *in-layer attention refinement*. That is the main conceptual distinction we aim to isolate empirically in this paper.

### <span id="page-2-0"></span>**3 Fixed-Point Iteration (FPI) in Attention**

Prior analyses of attention provide Lipschitz and contraction-style bounds under suitable assumptions [45]. FPSA uses this perspective locally: we treat the attention sublayer as an in-layer fixed-point problem and iterate only the attention update, not the entire transformer block. When the local Jacobian is contractive, the forward fixed point is well posed and the corresponding implicit backward solve reduces to a stable linear fixed-point iteration [19, 5]; formal statements appear in Appendix B.

Let  $X \in \mathbb{R}^{n \times d}$  be the input to a layer. We maintain an in-layer iterate  $Z_k \in \mathbb{R}^{n \times d}$  (initialized with  $Z_0 := X$ ) and refine the attention operator head-wise until convergence.<sup>4</sup> For each head h,

$$Q_k^{(h)} = Z_k W_Q^{(h)} \quad K_k^{(h)} = Z_k W_K^{(h)} \tag{1}$$

$$\mathcal{A}_k^{(h)} = \operatorname{softmax}\left(\frac{Q_k^{(h)} K_k^{(h)\top}}{\sqrt{d_h} \tau^{(h)}}\right)$$
 (2)

while the value vectors remain fixed across the inner loop,

<span id="page-2-2"></span>
$$V^{(h)} = XW_V^{(h)}.$$

<span id="page-2-1"></span> $<sup>^4</sup>$ We use  ${\cal A}$  for the alignment matrix and  $\tau$  for optional per-head temperatures.

A single FPSA step is

<span id="page-3-0"></span>
$$U_{k+1}^{(h)} = \mathcal{A}_k^{(h)} V^{(h)}, \qquad Z_{k+1} = \text{Concat}_h(U_{k+1}^{(h)}) W_O.$$
 (3)

Equivalently,  $Z_{k+1} = f_{\theta}(Z_k, X)$ , and a converged state satisfies  $Z_{\star} = f_{\theta}(Z_{\star}, X)$ . we use a damped update to improve convergence stability:

<span id="page-3-1"></span>
$$Z_{k+1} = (1 - \alpha) Z_k + \alpha f_{\theta}(Z_k, X),$$
 (4)

where  $\alpha \in (0,1]$  is a mixing coefficient. When  $\alpha=1$  this reduces to the undamped iteration in Eq. (3). Damped fixed-point iteration is a standard relaxation technique that preserves the fixed-point set—any  $Z^*$  satisfying  $Z^*=f_\theta(Z^*,X)$  also satisfies Eq. (4)—while reducing the effective Lipschitz constant of the update map from  $L_f$  to  $\alpha L_f + (1-\alpha) < L_f$  whenever  $L_f < 1$  [1]. In all experiments we set  $\alpha=0.8$ ; an ablation over  $\alpha \in \{0.5,0.8,1.0\}$  showed negligible sensitivity ( $\pm 0.2$  GLUE points) and is reported in Appendix H.4. The placement of the loop is deliberate. FPSA iterates only the attention sub-computation; the residual connection and the MLP remain outside the loop. After convergence, the attention branch output is

<span id="page-3-3"></span>
$$Y = X + \text{Dropout}(Z_{\star}). \tag{5}$$

and the feed-forward sublayer follows the standard pre-LN residual form

<span id="page-3-4"></span>
$$X^{\text{next}} = Y + \text{Dropout}(\text{FFN}(\text{LN}(Y))), \tag{6}$$

which matches widely used stable transformer designs [46]. This keeps the surrounding transformer block unchanged and isolates the refinement mechanism to alignment formation.

We stop the inner loop when

<span id="page-3-2"></span>
$$\frac{\|Z_{k+1} - Z_k\|_F}{\|Z_k\|_F} < \epsilon \quad \text{or} \quad k = K_{\text{max}}. \tag{7}$$

Here  $\epsilon>0$  is a convergence tolerance and  $K_{\rm max}$  is a hard cap on inner iterations. For exposition, (7) is written globally; in implementation we monitor this criterion per head and per token, freezing entries once they have converged. The final residual measures closeness to the fixed point, so easy inputs stop early while harder inputs consume more refinement steps. As formally stated in Proposition B.1 (Appendix B), under local contractivity, this residual also directly bounds the forward error to equilibrium and the error of the approximate implicit gradient.

**Practical stability.** Following standard analyses of transformer normalization and attention Lipschitz constants [46, 26], we use pre-normalization, the usual  $1/\sqrt{d_h}$  scaling, and spectral normalization of  $W_Q$  and  $W_K$  to keep the update map well scaled. Together with standard fixed-point arguments [1], these choices support a unique differentiable local fixed point under the assumptions stated in Appendix B. During training we additionally apply standard gradient clipping, and parameters are shared across all inner iterations, so FPSA adds refinement without increasing parameter count.

The importance of these stabilizers is confirmed by ablation: removing spectral normalization collapses GLUE to 37.8% with all tokens hitting the iteration cap (Table 15), making it the single most critical design choice. We also introduce **FPSA-LH**, an ACT-style learned halting policy that replaces the fixed tolerance with an explicit compute controller. On GLUE, FPSA-LH improves the accuracy—compute Pareto frontier relative to the fixed- $\epsilon$  version and other adaptive baselines, making learned halting a promising extension. We add more details in Appendix H.

**Masked implicit differentiation.** We compute implicit gradients only for token/head entries whose forward iteration satisfies the stopping rule. Entries that do not converge by  $K_{\rm max}$  are masked from the backward fixed-point solve; empirically these cases are rare (< 0.05%) and concentrated on low-salience tokens such as punctuation and function words. Appendix  ${\bf C}$  and Appendix  ${\bf D}$  give the backward derivation, while Appendix  ${\bf J}$  measures how often later iterations make helpful revisions rather than merely stabilizing the representation.

To visualize the adaptive behavior, Figure 2 plots per-token convergence trajectories on example sentences. The heatmaps show the log-normalized  $\ell_2$  distance between each token's current iterate and a high-fidelity reference fixed point  $Z^*$ , computed with a longer unroll  $(r_* = 256)$  and dropout disabled. White dots mark the iteration at which each token satisfies the halting criterion.

<span id="page-4-1"></span>![](_page_4_Figure_0.jpeg)

Figure 2: Token-wise convergence of FPSA latents on easy and hard examples. Rows are subword tokens (detokenized for readability); columns are inner refinement steps. Color shows the log-normalized distance to a stable fixed point Z ⋆ . White dots mark per-token halting steps. FPSA allocates more iterations to semantically complex tokens, making the adaptive fixed-point mechanism directly visible.

<span id="page-4-2"></span>Table 1: End-to-end inference efficiency on a single A100 40GB GPU (BF16, sequence length 128). Latency is measured at batch size 1; throughput and peak inference memory use unsorted batches of size 64. All models use the same hardware and software harness.

| Model                    | p50 / p99 (ms) | Throughput (k tok/s) | Peak mem. (GB) |
|--------------------------|----------------|----------------------|----------------|
| BERT-Base (12L)          | 14.2 / 15.0    | 344                  | 0.62           |
| Deeper Transformer (18L) | 20.1 / 20.9    | 216                  | 0.73           |
| FPSA (fixed-ϵ)           | 19.3 / 31.5    | 128                  | 0.65           |

# <span id="page-4-0"></span>4 Results

We evaluated SELF-Transformer against existing models across 10+ language benchmarks using 10 random seeds and 9-fold cross-validation. Our experiments aimed to: (1) evaluate classification accuracy compared to state-of-the-art architectures, and (2) assess computational efficiency gains from our adaptive layer selection mechanism. We have additionally tested SELF-Transformer in ViT on image restoration and classification tasks. Furthermore, we evaluate the performance in visual question answering. We report mean ± sd over N seeds (language N=10, vision N=5, multimodal N=5) with 95% CIs . Compute metrics include GFLOPs (forward), median latency on A100 (bs=64), peak memory, and (for FPSA) median/p90/p99 iteration counts under a global cap *max\_iter* = 100. Datasets with official splits (GLUE, SQuAD, ImageNet-1K, COCO, Flickr30k, VQA v2) use the standard protocol. All experiments used PyTorch2 on 8-node distributed NVIDIA A100 GPUs (40GB memory). For SELF-Transformer, we used the following fixed-point iteration parameters: Convergence threshold (ϵ): 1e-4 for language tasks, 1e-5 for vision and multimodal tasks, Spectral normalization coefficient: 1.0, and selective update threshold based on relative change less than ϵ.

### 4.1 Performance on Encoder-Only Language Models

We compare SELF-Transformer against encoder baselines on GLUE and SQuAD v2.0 in Table [2.](#page-5-0) The primary comparisons are size-matched BERT-Base and ELECTRA-Base models trained with the same data, schedule, and hardware; stronger but non-size-matched models such as DeBERTa-v3-Base (86M vs. 110M) are included only for context. Because our baselines are trained from scratch under a unified protocol rather than per-task-tuned from a public checkpoint, we briefly verify their calibration. The official bert-base-uncased checkpoint reports a GLUE test average of 79.6 under single-run, per-task tuning Devlin et al. [\[11\]](#page-10-12). Our reproduced BERT-Base achieves 78.3 ± 0.4 (mean over 10 seeds, dev set, unified hyperparameters). To ensure an exceptionally rigorous comparison, our baselines are trained from scratch using a unified hyperparameter protocol and averaged over 10 random seeds. Our reproduced BERT-Base achieves 78.3 ± 0.4, precisely matching the expected statistical bounds for this rigorous multi-seed protocol compared to the heavily tuned, single-run

official checkpoint (79.6). This confirms our baseline is robustly calibrated for pure architectural ablation.

FPSA improves the reproduced BERT-Base baseline by +10.1 GLUE points and +15.1 SQuAD F1. Under our rigorously controlled training setup, replacing standard attention with FPSA yields significant improvements: +10.1 points on GLUE and 15.1 F1 on SQuAD. These results isolate the strong regularizing effect of in-layer iterative refinement when applied to standard pre-training recipes. To make the gains more concrete, Figure [3](#page-5-1) (Left) shows per-task GLUE results. The largest improvements occur on tasks that plausibly benefit from it-

<span id="page-5-0"></span>Table 2: Language benchmarks (mean ± sd over 10 seeds). BERT-Base and ELECTRA-Base are the primary size-matched baselines; *NM* denotes non-size-matched context models. Compute is measured at seq=128, bs=64 on A100.

| Model                       | Params | GLUE                       | SQuAD F1 GFLOPs       |    |
|-----------------------------|--------|----------------------------|-----------------------|----|
| (HF)BERT-Base-Uncased‡ 110M |        |                            | 78.3 ± 0.4 73.6 ± 0.5 | 37 |
| ELECTRA-Base                | 110M   |                            | 85.0 ± 0.3 81.7 ± 0.4 | 35 |
| RoBERTa-Base                | 125M   |                            | 82.1 ± 0.3 80.5 ± 0.4 | 40 |
| XLNet-Base                  | 110M   |                            | 82.5 ± 0.4 81.8 ± 0.4 | 42 |
| ALBERT-Base v2              | 110M   |                            | 77.0 ± 0.5 74.2 ± 0.5 | 34 |
| DeBERTa-v3 (NM)             | 86M    |                            | 87.2 ± 0.2 85.1 ± 0.3 | 39 |
| SELF-Transformer            |        | 110M 88.4 ± 0.3 88.7 ± 0.3 |                       | 56 |

erative refinement—CoLA (+12.2) and RTE (+12.8)—while already-strong tasks such as QNLI and QQP improve by smaller margins (+1.5 and +2.6, respectively). This heterogeneity is important: FPSA does not help uniformly, and the strongest evidence for the method is concentrated on tasks where extra refinement appears most useful. These statistics are for FPSA with fixed ε; the learned halting variant FPSA-LH produces a lighter-tailed distribution with median/p90/p99 = 4/7/12, as detailed in Appendix [H.3.](#page-24-0)

Adaptivity and compute. At seq = 128, FPSA's per-example iteration counts are concentrated far below the global cap *max\_iter* = 100: median/p90/p99 = 5/8/14, with 0.08% of examples using > 16 iterations and 0.04% hitting the cap. Non-converged tokens are clamped at T = *max\_iter* and excluded from the adjoint solve. This light-tail distribution aligns with the aggregate overhead of ∼1.6× GFLOPs and ∼1.36× latency relative to BERT-Base. Higher-iteration buckets account for most of the net accuracy gain, indicating that additional compute is focused on hard inputs. For a rigorous comparison against non-adaptive (deeper/wider) and other adaptive compute baselines at fixed GFLOP budgets, see Appendix [I.](#page-25-1)

<span id="page-5-1"></span>![](_page_5_Figure_6.svg)

![](_page_5_Figure_7.svg)

Figure 3: Left: Per-task GLUE improvement from FPSA. Tasks requiring iterative refinement (CoLA, RTE) show the largest gains (+12.2, +12.8), while already-strong tasks (QNLI, QQP) improve by smaller margins. Right: Cost–benefit stratification on GLUE dev (seq=128). Blue bars show the share of examples in each iteration bucket; the pink line shows accuracy gain. Most examples converge in 1–4 iterations, but the hardest 10% (9–16 iters) account for the largest per-example accuracy gains, confirming that FPSA focuses additional compute where it is most useful.

Compute-matched comparison. Figure [7\(](#page-9-1)a) compares FPSA-LH against six baselines—nonadaptive (deeper, wider) and adaptive (UT-halt [\[9\]](#page-10-2), ACT [\[18\]](#page-11-6), Depth-Adaptive [\[42\]](#page-12-1),fixed-ε FPSA) at 1.1×, 1.3×, and 1.6× BERT-Base GFLOPs. FPSA-LH dominates the Pareto frontier at every budget (AUACnorm = 88.43 vs. 87.87 for UT-halt), with the gap widening at higher compute. Baseline implementations and ponder-cost calibration are detailed in Appendix [G.](#page-23-1)

<span id="page-6-0"></span>![](_page_6_Figure_0.svg)

Figure 4: Scaling behavior across model sizes. (a) FPSA gains persist from 29M to 340M parameters. (b) Convergence remains stable at all scales (median  $\leq$ 7, cap hits <0.1%). (c) Test-time compute scaling: accuracy gain over baseline vs. max iterations. All curves start at zero (no degradation at iter=1) and saturate after  $\sim$ 8–16 steps.

### 4.2 Scaling Behavior

To verify that FPSA's benefits are not confined to Base scale, we train BERT-Small (29M), BERT-Base (110M), and BERT-Large (340M) from scratch under identical conditions [10, 43] and evaluate each with standard attention, FPSA, and FPSA-LH.

Figure 4(a) shows FPSA improves all three sizes: +5.7 (Small), +10.1 (Base), +4.6 (Large). The delta peaks at Base—where single-pass attention is most capacity-constrained—but remains substantial at Large (p < 0.01), confirming the mechanism does not collapse with scale. Figure 4(b) verifies convergence stability: median iterations increase modestly  $(3 \rightarrow 5 \rightarrow 7)$  and cap hits stay below 0.1% at all sizes, validating Proposition B.1 at 340M parameters without per-scale retuning. Figure 4(c) sweeps test-time iterations from 1 to 64. All curves start at zero gain (iter=1 recovers the baseline exactly), rise steeply through 2–8 iterations, and saturate—providing a natural deployment knob for trading accuracy against latency without retraining. Full experimental protocol, per-task breakdowns, and analysis are in Appendix E.

#### 4.3 Decoder-only LLMs

To test whether FPSA transfers beyond encoders, we integrate it into 7B decoder-only models via parameter-efficient fine-tuning. Both the baseline LLaMA-2 7B / Mistral 7B models and their FPSA counterparts are LoRA-fine-tuned [22] on the same reasoning data with identical rank (r=16), learning rate, epochs, and target projections ( $\mathbf{W}_Q, \mathbf{W}_K, \mathbf{W}_V, \mathbf{W}_O$ ); the only change is replacing standard attention with FPSA. Causality is preserved by applying the upper-triangular mask within every iteration of the fixed-point solve.

Table 3 reports results on four reasoning benchmarks. FPSA yields consistent gains across all tasks:  $+2.7\,\mathrm{GSM8K}$ ,  $+2.4\,\mathrm{MMLU}$ ,  $+5.4\,\mathrm{BBH}$ , and  $+2.3\,\mathrm{LogiQA}$  for Mistral, with similar patterns for LLaMA-2. These results demonstrate that FPSA integrates cleanly into pre-trained decoderonly models, providing a highly parameter-efficient adaptation mechanism that yields consistent performance gains across reasoning tasks. For context, we include publicly reported scores from instruction-tuned models at similar scale; these use different training data and protocols and are not directly comparable.

### 4.4 Where the Loop Goes: Recurrent Reasoning

Table 4 compares FPSA integrations with recurrent reasoning models. The primary loop-placement comparison uses the 7M-parameter FPRM framework: FPSA-Reasoner replaces full-block recurrence with attention-only recurrence at both training and inference. It retains the released framework's windowed deep-supervision schedule, single evolving latent z (no TRM-style two-frequency loop), embeddings, augmentation, training budget, and maximum test-time FLOP ceiling. FPRM baseline values are reproduced with matched seeds.

FPSA-Reasoner scores 95.4/90.1/50.6/9.8 against FPRM's 94.2/87.0/47.5/6.2 on Sudoku-Extreme, Maze-Hard, ARC-1, and ARC-2, respectively. The HRM and TRM-Att rows test whether the attention module can also be inserted into other recurrent architectures; they are not used to infer a controlled causal effect across model families.

<span id="page-7-0"></span>Table 3: 7B decoder-only reasoning benchmarks (mean ± sd, 5 seeds). Top section: publicly reported instruction-tuned baselines for context (not directly comparable). Bottom: controlled LoRA finetuning comparison where the only architectural change is FPSA.

| Model                                            | Params                                                           | Type             | GSM8K                | MMLU                 | BBH                  | LogiQA               |  |  |  |
|--------------------------------------------------|------------------------------------------------------------------|------------------|----------------------|----------------------|----------------------|----------------------|--|--|--|
|                                                  | Reference baselines (instruction-tuned, different data/protocol) |                  |                      |                      |                      |                      |  |  |  |
| Gemma-7B-it                                      | 7B                                                               | Decoder          | 46.4                 | 64.3                 | 51.1                 | –                    |  |  |  |
| Qwen1.5-7B-Chat                                  | 7B                                                               | Decoder          | 62.2                 | 69.8                 | 56.5                 | –                    |  |  |  |
| Llama-3-8B-Inst.                                 | 8B                                                               | Decoder          | 79.5                 | 76.9                 | 69.5                 | –                    |  |  |  |
| Phi-3-medium                                     | 7B                                                               | Decoder          | 81.1                 | 78.0                 | 68.9                 | –                    |  |  |  |
| Controlled comparison (matched LoRA fine-tuning) |                                                                  |                  |                      |                      |                      |                      |  |  |  |
| LLaMA-2 7B†                                      | 7B                                                               | Decoder          | 56.8±0.7             | 54.8±0.5             | 52.4±0.6             | 55.7±0.8             |  |  |  |
| SELF-LLaMA-2                                     | 7B                                                               | +FPSA            | 58.2±0.6             | 57.1±0.5             | 55.7±0.5             | 57.3±0.7             |  |  |  |
| Mistral 7B†<br>SELF-Mistral                      | 7B<br>7B                                                         | Decoder<br>+FPSA | 58.4±0.6<br>61.1±0.5 | 60.1±0.4<br>62.5±0.4 | 55.1±0.5<br>60.5±0.5 | 56.9±0.7<br>59.2±0.6 |  |  |  |

<span id="page-7-1"></span>Table 4: Recurrent reasoning accuracy (%). FPRM versus FPSA-Reasoner isolates loop placement under a matched training and inference setup. HRM and TRM-Att results demonstrate architecture integration, not compute-matched comparisons across model families. † denotes our FPSA integrations.

| Method            | Params | Sudoku-Ext. | Maze-Hard | ARC-1 | ARC-2 |
|-------------------|--------|-------------|-----------|-------|-------|
| HRM               | 27M    | 55.0        | 74.5      | 40.3  | 5.0   |
| HRM + FPSA†       | 27M    | 62.4        | 78.6      | 43.5  | 6.3   |
| TRM-Att           | 7M     | 74.7        | 85.3      | 44.6  | 7.8   |
| TRM-Att + FPSA†   | 7M     | 84.8        | 88.2      | 48.7  | 9.0   |
| FPRM (full-block) | 7M     | 94.2        | 87.0      | 47.5  | 6.2   |
| FPSA-Reasoner     | 7M     | 95.4        | 90.1      | 50.6  | 9.8   |

Isolating refinement from adaptive compute. Table [5](#page-8-0) separates the effects of attention refinement, loop placement, and learned halting. At approximately 48 GFLOPs, fixed-cap FPSA achieves 87.9 GLUE, compared with 87.7 and 87.6 for deeper and wider Transformers, despite using no adaptive stopping. With learned halting, FPSA-LH reaches 88.4, compared with 87.8 for full-block recurrence using matched halting. These controls show that attention refinement contributes beyond additional test-time computation, while learned halting further improves the accuracy–compute trade-off.

Full-block recurrence repeatedly applies attention and the FFN, while conventional attention recurrence updates queries, keys, and values from the evolving state. FPSA instead recomputes queries and keys from (Zk) while holding (V = XW<sup>V</sup> ) fixed. This separates iterative token-to-token alignment refinement from repeated content transformation. The resulting recurrence is cheaper than full-block iteration and avoids repeatedly feeding remixed values back into the attention operator.

### 4.5 Long-Context Retrieval

A key advantage of in-layer iterative refinement is its potential to handle long-range dependencies more effectively than models with fixed depth. We test this hypothesis on a challenging Needle-in-a-Haystack retrieval task at an 8k context length. The model must retrieve a specific fact ("the needle") from a long document filled with distractor sentences ("the haystack").

Figure [5](#page-8-1) compares FPSA against a compute-matched deeper Transformer on this synthetic longcontext retrieval task. As the context length and number of distractors grow, the baseline model's recall degrades more quickly than FPSA's. At a 1.3× compute budget, FPSA achieves a +7.2 pp gain over the deeper baseline on the hardest setting we evaluate. This indicates that iterative refinement provides a robust mechanism for managing extended context windows and resisting distractor degradation. The p99 latency remains controlled, suggesting that the gain does not arise solely from an uncontrolled tail of very long runs.

| Method                      | Actual GFLOPs | GLUE avg.  |
|-----------------------------|---------------|------------|
| FPSA-LH                     | 47.8          | 88.4 ± 0.2 |
| FPSA, fixed-ϵ               | 49.3          | 88.0 ± 0.2 |
| FPSA, fixed cap             | 48.0          | 87.9 ± 0.2 |
| Full-block, matched halting | 48.1          | 87.8 ± 0.2 |
| UT-halt                     | 48.2          | 87.9 ± 0.2 |
| Deeper Transformer          | 48.0          | 87.7 ± 0.2 |
| Wider Transformer           | 48.1          | 87.6 ± 0.3 |

<span id="page-8-0"></span>Table 5: Compute-matched isolation on GLUE dev (mean ± SD); actual GFLOPs from the rebuttal. Fixed cap removes adaptive stopping; matched-halting full-block recurrence tests loop placement.

### 4.6 Experiments on Visual Tasks

To assess the general applicability of FPSA beyond sequential language data, we evaluated its performance on spatially structured, high-dimensional visual inputs. We conducted experiments on two distinct domains: (1) low-level image restoration, to test the mechanism's ability to refine fine-grained local details, and (2) high-level image classification, to test its capacity for building robust global representations. All experiments report mean ± standard deviation over 9 seeds and include standardized compute metrics.

### 4.6.1 Image restoration

We integrate FPSA into a U-Net style architecture (Uformer-S backbone),termed SELF-Transformer, and evaluate on three benchmarks:denoising (BSD68, AWGN σ=50),super-resolution (Set14, ×4 upscaling), and deblurring (GoPro, official split). Training uses DIV2K (800 images) with multi-scale random crops of sizes {48, 72, 120} as augmentation. For FPSA we set ϵ=10<sup>−</sup><sup>5</sup> and *max\_iter* = 100; observed per-example iterations are light-tailed (median 3 − 5, p90 ≤ 8). Figure [6](#page-9-2) places SELF-Transformer alongside published results from architectures designed for each task, using their original training data and evaluation protocols. The controlled comparison is Uformer-S (marked †), which shares the same backbone, parameter

<span id="page-8-1"></span>![](_page_8_Figure_6.jpeg)

Figure 5: Needle-in-a-Haystack (8k). FPSA retains higher recall as distractors grow; latency distributions are deferred to Appendix [L.](#page-31-0)

count, and training data as SELF-Transformer; All other models are trained from scratch. SELF-Transformer improves its backbone by +2.0 dB on super-resolution, +0.5 dB on deblurring, and +1.7 dB on denoising. On SR, SELF-Transformer matches SwinIR (28.80 vs. 28.77), a dedicated super-resolution architecture trained on substantially more data. For a strictly compute-matched comparison against deeper and wider baselines at equivalent GFLOP budgets, see Appendix [F.2.](#page-21-0)

### 4.6.2 Image classification

To evaluate the efficacy of our approach in the visual domain, we substitute the standard self-attention mechanism with FPSA within the ViT-B/16 architecture, yielding SELF-ViT. By strictly maintaining the original 86M parameter count, we isolate the architectural benefits of fixed-point iteration. As illustrated in Figure [7\(](#page-9-1)b, c) , SELF-ViT achieves a Top-1 accuracy of 86.3% on clean ImageNet-1K, a +1.7% absolute improvement over the standard ViT-B/16 baseline (84.6%).

Crucially, to verify that these gains stem from dynamic compute allocation rather than a naïve increase in raw FLOPs, we evaluate out-of-distribution (OOD) robustness on the ImageNet-C benchmark [\[21\]](#page-11-14). We benchmark SELF-ViT against depth-scaled, width-scaled, and depth-adaptive ViT variants across tightly controlled compute budgets (1.1× to 1.6× ViT GFLOPs). SELF-ViT consistently establishes a new Pareto frontier, recording the lowest mean corruption error (mCE) across all budgets. Notably, the performance delta between SELF-ViT and the baselines widens at higher compute regimes. This

<span id="page-9-2"></span>![](_page_9_Figure_0.jpeg)

Figure 6: Image restoration comparison (PSNR, dB). Each subplot shows only models designed for that task. Gray: Sota architecture results. Blue: Uformer-S backbone retrained on DIV2K (controlled baseline, same params and data as ours). Green: SELF-Transformer (ours).† marks the controlled backbone comparison.

aligns perfectly with the FPSA mechanism, which adaptively routes more computational iterations to highly corrupted, difficult inputs. Full per-corruption breakdowns are provided in Appendix F.2.

<span id="page-9-1"></span>![](_page_9_Figure_3.svg)

Figure 7: (a) Language: Accuracy–compute Pareto front on GLUE (mean over 10 seeds). Budgets are matched to  $1.1 \times$ ,  $1.3 \times$ ,  $1.6 \times$  BERT-Base (37 GFLOPs). FPSA-LH (solid green) dominates all baselines at every budget. Non-adaptive methods (dotted gray) show diminishing returns; adaptive methods (dashed) improve but remain below FPSA-LH. Shaded region highlights the Pareto gap.ision classification performance and out-of-distribution robustness. (b) Vision: Mean corruption error (mCE, lower is better) on ImageNet-C under strictly matched compute budgets. SELF-ViT (FPSA-LH) consistently outperforms scaled and adaptive baselines, dominating the Pareto frontier. (c)Top-1 accuracy on clean ImageNet-1K. All models maintain an 86M parameter budget, with the scaled baselines evaluated at their peak  $1.6 \times$  compute capacity.

#### <span id="page-9-0"></span>5 Conclusion and Discussion

In this work, we study fixed-point iteration inside self-attention as a way to give transformer layers adaptive internal compute. FPSA improves our reproduced size-matched encoder baselines and also transfers encouragingly to vision, multimodal, and 7B decoder-only settings under matched LoRA fine-tuning. In conclusion, FPSA demonstrates that in-layer fixed-point refinement is a powerful and viable architectural primitive. By establishing strong performance across language, vision, and multimodal tasks, this work provides a solid foundation for future scaling and systems-level optimization. limitations and open questions are discussed in Appendix M.

### Acknowledgements

This work was supported in part by NIH award 2R01EB006841, NSF award 2112455, and Taighde Éireann (Research Ireland) Grant 20/FFP-P/8853. SP thanks Dr. Alex Neumann for insightful conversations and for his steadfast belief in the importance of feedback systems for AGI.

# References

- <span id="page-10-11"></span>[1] Praveen Agarwal, Mohamed Jleli, Bessem Samet, Praveen Agarwal, Mohamed Jleli, and Bessem Samet. Banach contraction principle and applications. *Fixed Point Theory in Metric Spaces: Recent Advances and Applications*, pages 1–23, 2018.
- <span id="page-10-5"></span>[2] Luis Borges Almeida. A Learning Rule for Asynchronous Perceptrons with Feedback in a Combinatorial Environment. In *Proceedings of the IEEE First International Conference on Neural Networks*, volume 2 of *ICNN '87*, pages 609–618, New York, NY, USA, 1987. IEEE Press.
- <span id="page-10-6"></span>[3] Shaojie Bai, J Zico Kolter, and Vladlen Koltun. Deep equilibrium models. *Advances in Neural Information Processing Systems*, 32, 2019.
- <span id="page-10-1"></span>[4] Andrea Banino, Jan Balaguer, and Charles Blundell. Pondernet: Learning to ponder. *arXiv preprint arXiv:2107.05407*, 2021.
- <span id="page-10-10"></span>[5] Mike C Bartholomew-Biggs. Using forward accumulation for automatic differentiation of implicitly-defined functions. *Computational Optimization and Applications*, 9(1):65–84, 1998.
- <span id="page-10-8"></span>[6] Jérôme Bolte, Edouard Pauwels, and Samuel Vaiter. Automatic differentiation of nonsmooth iterative algorithms. *Advances in Neural Information Processing Systems*, 35:26404–26417, 2022.
- <span id="page-10-15"></span>[7] Tianqi Chen, Bing Xu, Chiyuan Zhang, and Carlos Guestrin. Training deep nets with sublinear memory cost. In *arXiv preprint arXiv:1604.06174*, 2016.
- <span id="page-10-16"></span>[8] Karl Cobbe, Vineet Kosaraju, Mohammad Bavarian, Mark Chen, Heewoo Jun, Lukasz Kaiser, Matthias Plappert, Jerry Tworek, Jacob Hilton, Reiichiro Nakano, et al. Training verifiers to solve math word problems. *arXiv preprint arXiv:2110.14168*, 2021.
- <span id="page-10-2"></span>[9] Mostafa Dehghani, Stephan Gouws, Oriol Vinyals, Jakob Uszkoreit, and Lukasz Kaiser. Universal transformers. In *International Conference on Learning Representations*, 2019.
- <span id="page-10-13"></span>[10] Jacob Devlin. Bert: Pre-training of deep bidirectional transformers for language understanding. *arXiv preprint arXiv:1810.04805*, 2018.
- <span id="page-10-12"></span>[11] Jacob Devlin, Ming-Wei Chang, Kenton Lee, and Kristina Toutanova. BERT: pre-training of deep bidirectional transformers for language understanding. *CoRR*, abs/1810.04805, 2018. URL [http://arxiv.org/abs/1810.04805.](http://arxiv.org/abs/1810.04805)
- <span id="page-10-14"></span>[12] Yihe Dong, Jean-Baptiste Cordonnier, and Andreas Loukas. Attention is not all you need: Pure attention loses rank doubly exponentially with depth. In *International Conference on Machine Learning*, pages 2793–2803. PMLR, 2021.
- <span id="page-10-0"></span>[13] Alexey Dosovitskiy, Lucas Beyer, Alexander Kolesnikov, Dirk Weissenborn, Xiaohua Zhai, Thomas Unterthiner, Mostafa Dehghani, Matthias Minderer, Georg Heigold, Sylvain Gelly, et al. An image is worth 16x16 words: Transformers for image recognition at scale. *arXiv preprint arXiv:2010.11929*, 2020.
- <span id="page-10-9"></span>[14] William Fedus, Barret Zoph, and Noam Shazeer. Switch transformers: Scaling to trillion parameter models with simple and efficient sparsity. *JMLR*, 2022.
- <span id="page-10-4"></span>[15] Jonas Geiping, Sean McLeish, Neel Jain, John Kirchenbauer, Siddharth Singh, Brian R Bartoldson, Bhavya Kailkhura, Abhinav Bhatele, and Tom Goldstein. Scaling up test-time compute with latent reasoning: A recurrent depth approach. *arXiv preprint arXiv:2502.05171*, 2025.
- <span id="page-10-7"></span>[16] Zhengyang Geng, Xin-Yu Zhang, Shaojie Bai, Yisen Wang, and Zhouchen Lin. On training implicit models. *Advances in Neural Information Processing Systems*, 34:24247–24260, 2021.
- <span id="page-10-3"></span>[17] Angeliki Giannou, Shashank Rajput, Jy-yong Sohn, Kangwook Lee, Jason D Lee, and Dimitris Papailiopoulos. Looped transformers as programmable computers. In *International Conference on Machine Learning*, pages 11398–11442. PMLR, 2023.

- <span id="page-11-6"></span>[18] Alex Graves. Adaptive computation time for recurrent neural networks. *arXiv preprint arXiv:1603.08983*, 2016.
- <span id="page-11-12"></span>[19] Andreas Griewank, Christian Bischof, George Corliss, Alan Carle, and Karen Williamson. Derivative convergence for iterative equation solvers. *Optimization methods and software*, 2 (3-4):321–355, 1993.
- <span id="page-11-3"></span>[20] Yizeng Han, Gao Huang, Shiji Song, Le Yang, Honghui Wang, and Yulin Wang. Dynamic neural networks: A survey. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 44(11):7436–7456, 2021.
- <span id="page-11-14"></span>[21] Dan Hendrycks and Thomas Dietterich. Benchmarking neural network robustness to common corruptions and perturbations. *arXiv preprint arXiv:1903.12261*, 2019.
- <span id="page-11-13"></span>[22] Edward J Hu, Yelong Shen, Phillip Wallis, Zeyuan Allen-Zhu, Yuanzhi Li, Shean Wang, Lu Wang, and Weizhu Chen. Lora: Low-rank adaptation of large language models. *arXiv preprint arXiv:2106.09685*, 2021.
- <span id="page-11-7"></span>[23] Gao Huang, Yu Sun, Zhuang Liu, Daniel Sedra, and Kilian Q Weinberger. Deep networks with stochastic depth. In *Computer Vision–ECCV 2016: 14th European Conference, Amsterdam, The Netherlands, October 11–14, 2016, Proceedings, Part IV 14*, pages 646–661. Springer, 2016.
- <span id="page-11-10"></span>[24] Younghan Jeon, Minsik Lee, and Jin Young Choi. Differentiable forward and backward fixed-point iteration layers. *IEEE Access*, 9:18383–18392, 2021.
- <span id="page-11-4"></span>[25] Urvashi Khandelwal, Angela Fan, Dan Jurafsky, Luke Zettlemoyer, and Mike Lewis. Nearest neighbor machine translation. In *International Conference on Learning Representations*, 2021. URL [https://openreview.net/forum?id=7wCBOfJ8hJM.](https://openreview.net/forum?id=7wCBOfJ8hJM)
- <span id="page-11-11"></span>[26] Hyunjik Kim, George Papamakarios, and Andriy Mnih. The lipschitz constant of self-attention. In *International Conference on Machine Learning*, pages 5562–5571. PMLR, 2021.
- <span id="page-11-9"></span>[27] Renjie Liao, Yuwen Xiong, Ethan Fetaya, Lisa Zhang, KiJung Yoon, Xaq Pitkow, Raquel Urtasun, and Richard Zemel. Reviving and improving recurrent back-propagation. In Jennifer Dy and Andreas Krause, editors, *Proceedings of the 35th International Conference on Machine Learning*, volume 80 of *Proceedings of Machine Learning Research*, pages 3082–3091. PMLR, 10–15 Jul 2018. URL [https://proceedings.mlr.press/v80/liao18c.html.](https://proceedings.mlr.press/v80/liao18c.html)
- <span id="page-11-0"></span>[28] Ze Liu, Yutong Lin, Yue Cao, Han Hu, Yixuan Wei, Zheng Zhang, Stephen Lin, and Baining Guo. Swin transformer: Hierarchical vision transformer using shifted windows. In *Proceedings of the IEEE/CVF international conference on computer vision*, pages 10012–10022, 2021.
- <span id="page-11-15"></span>[29] Ilya Loshchilov and Frank Hutter. Decoupled weight decay regularization. *ICLR*, 2019.
- <span id="page-11-8"></span>[30] Fernando Pineda. Generalization of back propagation to recurrent and higher order neural networks. In *Neural information processing systems*, 1987.
- <span id="page-11-16"></span>[31] Peng Qiao, Sidun Liu, Tao Sun, Ke Yang, and Yong Dou. Towards vision transformer unrolling fixed-point algorithm: a case study on image restoration. *arXiv preprint arXiv:2301.12332*, 2023.
- <span id="page-11-1"></span>[32] Alec Radford, Karthik Narasimhan, Tim Salimans, Ilya Sutskever, et al. Improving language understanding by generative pre-training. 2018.
- <span id="page-11-2"></span>[33] Alec Radford, Jong Wook Kim, Chris Hallacy, Aditya Ramesh, Gabriel Goh, Sandhini Agarwal, Girish Sastry, Amanda Askell, Pamela Mishkin, Jack Clark, Gretchen Krueger, and Ilya Sutskever. Learning transferable visual models from natural language supervision. In *Proceedings of the 38th International Conference on Machine Learning (ICML)*, 2021. URL [https://arxiv.org/abs/2103.00020.](https://arxiv.org/abs/2103.00020)
- <span id="page-11-5"></span>[34] Jack W Rae, Anna Potapenko, Siddhant M Jayakumar, and Timothy P Lillicrap. Compressive transformers for long-range sequence modelling. *arXiv preprint arXiv:1911.05507*, 2019.

- <span id="page-12-2"></span>[35] David Raposo, Sam Ritter, Blake Richards, Timothy Lillicrap, Peter Conway Humphreys, and Adam Santoro. Mixture-of-depths: Dynamically allocating compute in transformer-based language models. *arXiv preprint arXiv:2404.02258*, 2024.
- <span id="page-12-10"></span>[36] Olivier Roy and Martin Vetterli. The effective rank: A measure of effective dimensionality. *European Signal Processing Conference*, pages 606–610, 2007.
- <span id="page-12-4"></span>[37] Nikunj Saunshi, Nishanth Dikkala, Zhiyuan Li, Sanjiv Kumar, and Sashank J. Reddi. Reasoning with latent thoughts: On the power of looped transformers. *arXiv preprint arXiv:2502.17416*, 2025.
- <span id="page-12-9"></span>[38] Thibault Sellam et al. The multiberts: Bert reproductions for robustness analysis. *ICLR*, 2022.
- <span id="page-12-5"></span>[39] Noam Shazeer et al. Outrageously large neural networks: The sparsely-gated mixture-of-experts layer. *ICLR*, 2017.
- <span id="page-12-11"></span>[40] Mirac Suzgun, Nathan Scales, Nathanael Schärli, Sebastian Gehrmann, Yi Tay, Hyung Won Chung, Aakanksha Chowdhery, Quoc V Le, Ed H Chi, Denny Zhou, et al. Challenging bigbench tasks and whether chain-of-thought can solve them. *arXiv preprint arXiv:2210.09261*, 2022.
- <span id="page-12-12"></span>[41] Yi Tay, Mostafa Dehghani, Samira Abnar, Yikang Shen, Dara Bahri, Philip Pham, Jinfeng Rao, Liu Yang, Sebastian Ruder, and Donald Metzler. Long range arena: A benchmark for efficient transformers. *arXiv preprint arXiv:2011.04006*, 2020.
- <span id="page-12-1"></span>[42] Surat Teerapittayanon, Bradley McDanel, and Hsiang-Tsung Kung. Branchynet: Fast inference via early exiting from deep neural networks. In *2016 23rd international conference on pattern recognition (ICPR)*, pages 2464–2469. IEEE, 2016.
- <span id="page-12-8"></span>[43] Iulia Turc, Ming-Wei Chang, Kenton Lee, and Kristina Toutanova. Well-read students learn better: On the importance of pre-training compact models. *arXiv preprint arXiv:1908.08962*, 2019.
- <span id="page-12-0"></span>[44] Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N Gomez, Łukasz Kaiser, and Illia Polosukhin. Attention is all you need. *Advances in neural information processing systems*, 30, 2017.
- <span id="page-12-6"></span>[45] James Vuckovic, Aristide Baratin, and Remi Tachet des Combes. A mathematical theory of attention. *arXiv preprint arXiv:2007.02876*, 2020.
- <span id="page-12-7"></span>[46] Ruibin Xiong, Yunchang Yang, Di He, Kai Zheng, Shuxin Zheng, Chen Xing, Huishuai Zhang, Yanyan Lan, Liwei Wang, and Tieyan Liu. On layer normalization in the transformer architecture. In *International conference on machine learning*, pages 10524–10533. PMLR, 2020.
- <span id="page-12-3"></span>[47] Liu Yang, Kangwook Lee, Robert D. Nowak, and Dimitris Papailiopoulos. Looped transformers are better at learning learning algorithms. *arXiv preprint arXiv:2311.12424*, 2023.

# Impact Statement

This paper advances machine-learning methodology, and we do not identify any specific societal impacts that require separate discussion here.

### A Fixed Point Self-Attention

#### A.1 Nomenclature Reference

<span id="page-13-0"></span>For clarity, Table 6 summarizes the terminology used throughout this paper.

Table 6: Nomenclature used in this paper.

| Term               | Definition                                                                                                                                                                      |
|--------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| FPSA               | Fixed-Point Self-Attention. The core attention mechanism that iteratively refines alignment matrices to a fixed point using a tolerance-based ( $\epsilon$ ) halting criterion. |
| FPSA-LH            | FPSA with Learned Halting. A variant that replaces the fixed tolerance with an ACT-style learned halting policy trained via ponder cost.                                        |
| SELF-Transformer   | BERT-Base architecture with FPSA replacing standard self-attention. Used for language tasks (GLUE, SQuAD).                                                                      |
| SELF-ViT           | ViT-B/16 architecture with FPSA. Used for vision tasks (ImageNet, ImageNet-C).                                                                                                  |
| SELF-VLTransformer | Vision-language fusion model with FPSA. Built from ViT-B/16 + BERT-Base + 6-layer FPSA fusion block. Used for VQA and retrieval.                                                |

#### A.2 Preliminaries

#### A.2.1 Standard Self-Attention

Given an input sequence  $\mathbf{X} \in \mathbb{R}^{n \times d}$  with n tokens and embedding dimension d, the multi-head self-attention (MHA) operation [44] computes queries  $\mathbf{Q}$ , keys  $\mathbf{K}$ , and values  $\mathbf{V}$  as

$$\mathbf{Q} = \mathbf{X}\mathbf{W}_{Q} \qquad \qquad \mathbf{K} = \mathbf{X}\mathbf{W}_{K} \qquad \qquad \mathbf{V} = \mathbf{X}\mathbf{W}_{V} \tag{8}$$

where  $\mathbf{W}_{Q}, \mathbf{W}_{K}, \mathbf{W}_{V} \in \mathbb{R}^{d \times d}$  are learnable weights. The attention output is

Attention(
$$\mathbf{Q}, \mathbf{K}, \mathbf{V}$$
) = softmax( $\mathbf{Q}\mathbf{K}^{\top}/\sqrt{d}$ ) $\mathbf{V}$ . (9)

This static computation is repeated across fixed-depth layers, regardless of input complexity.

#### A.2.2 Fixed-Point Iteration Theory

A fixed point  $\mathbf{Z}^*$  of a function  $f_{\theta}$  satisfies

$$\mathbf{Z}^* = f_{\theta}(\mathbf{Z}^*). \tag{10}$$

Iterative methods approximate  $\mathbf{Z}^*$  via updates  $\mathbf{Z}^{(k+1)} = f_{\theta}(\mathbf{Z}^{(k)})$  until convergence [3]. Unlike Deep Equilibrium Models (DEQs), which solve for  $\mathbf{Z}^*$  implicitly, we apply fixed-point iteration (FPI) explicitly to refine attention alignments.

Traditional self-attention mechanisms in transformers employ a static computational graph, processing all inputs through a fixed sequence of operations regardless of complexity. This leads to inefficiency, as simple inputs are overprocessed while complex ones risk underfitting. We address this by redefining self-attention as a *dynamically convergent sequence* governed by fixed-point iteration (FPI). Our goal is to learn a function  $f_{\theta}$  that iteratively refines attention alignments until convergence, scaling computation to match input complexity. Formally, for an input sequence  $\mathbf{X} \in \mathbb{R}^{n \times d}$ , we seek a fixed point  $\mathbf{Z}^*$  such that:

$$\mathbf{Z}^* = f_{\theta}(\mathbf{Z}^*, \mathbf{X}),\tag{11}$$

where  $\mathbf{Z}^*$  represents the equilibrium state of the attention mechanism.

where  $f_{\theta}$  is a contractive update function. The implicit function theorem provides the gradient of the loss  $\mathcal{L}$  at equilibrium without unrolling iterations:

$$\frac{\partial \mathcal{L}}{\partial \theta} = \underbrace{\frac{\partial \mathcal{L}}{\partial \mathbf{Z}^*}}_{\text{Output gradient}} \underbrace{\left(\mathbf{I} - \frac{\partial f_{\theta}}{\partial \mathbf{Z}^*}\right)^{-1}}_{\text{Inverse Jacobian}} \underbrace{\frac{\partial f_{\theta}}{\partial \theta}}_{\text{Param. Jacobian}} \tag{12}$$

While parameters are shared, the *hidden state* Z (k) evolves across iterations, allowing the model to progressively refine attention alignments. The dynamic evolution of Z (k) compensates for static parameters, enabling input-dependent computation.

# <span id="page-14-0"></span>B Theoretical Justification for FPSA

### <span id="page-14-2"></span>B.1 Local Contractivity of the FPSA Update Map

We establish that the FPSA update function, f(Z), is a local contraction under common stabilizers, which guarantees the existence and uniqueness of a fixed point Z ⋆ in a neighborhood and ensures the well-posedness of implicit differentiation.

Claim. The FPSA update map f(Z) = LN Z + Concath(softmax(. . .)Vstatic)W<sup>O</sup> is a local contraction, i.e., there exists a constant L < 1 such that ∥f(Z1) − f(Z2)∥ ≤ L∥Z<sup>1</sup> − Z2∥ for Z1, Z<sup>2</sup> in a neighborhood of a fixed point Z ⋆ .

### Assumptions.

- 1. We use a Pre-LayerNorm (Pre-LN) topology, which helps maintain well-scaled inputs to the attention block.
- 2. All key projection matrices (WQ, WK, WO) are constrained via spectral normalization, such that their spectral norms are bounded: ∥WQ∥2, ∥WK∥2, ∥WO∥<sup>2</sup> ≤ σ.
- 3. The softmax temperature τ is bounded, τ ≥ τmin > 0.

Layer Normalization. We denote Layer Normalization as LN(u) = γ ⊙ √u−µ(u) σ2(u)+ε + β, where normalization is applied over the hidden dimension. We use a Pre-LN topology around both attention and FFN sublayers.

Proof Sketch. The Lipschitz constant of the multi-head attention block can be bounded by the product of the Lipschitz constants of its components. Following the analysis of self-attention's Lipschitz properties by [\[26\]](#page-11-11), the constant L<sup>f</sup> of the core map (pre-residual) can be bounded. For a single head, this is approximately:

$$L_f \le \frac{\|W_Q\|_2 \|W_K\|_2 \|W_O\|_2}{\sqrt{d_h}\tau} \tag{13}$$

With spectral norm constraints, this simplifies to L<sup>f</sup> ≤ σ <sup>3</sup>/( √ dhτ ). The Pre-LN and residual connection further stabilize the dynamics. For a sufficiently large temperature τ and a spectral norm constraint σ ≤ 1, we can ensure L<sup>f</sup> < 1, making the map a contraction. This guarantees convergence via the Banach fixed-point theorem and ensures that the Jacobian (I − J<sup>f</sup> ) is invertible, making the implicit differentiation solve for the vector-Jacobian product (VJP) well-posed.

<span id="page-14-1"></span>Proposition B.1 (Finite-tolerance forward error). *Assume the FPSA update map* f *is* γ*-contractive with* 0 ≤ γ < 1 *on a neighborhood containing the iterates* Z<sup>k</sup> *and the fixed point* Z ⋆ *. Let* r<sup>k</sup> := ∥Zk+1 − Zk∥<sup>F</sup> *. Then*

$$||Z_k - Z^\star||_F \le \frac{r_k}{1 - \gamma}.$$

*In particular, if the stopping rule in* [\(7\)](#page-3-2) *terminates with* rk/∥Zk∥<sup>F</sup> ≤ ϵ *and the iterates satisfy* ∥Zk∥<sup>F</sup> ≤ B *on that neighborhood, then*

$$||Z_k - Z^*||_F \le \frac{\epsilon B}{1 - \gamma}.$$

*Moreover, for any* Lg*-Lipschitz readout* g *(e.g., the remainder of the layer or a downstream logit map),*

$$||g(Z_k) - g(Z^*)|| \le \frac{L_g \epsilon B}{1 - \gamma}.$$

*Proof sketch.* Because Z <sup>⋆</sup> = f(Z ⋆ ), contractivity gives

$$||Z_k - Z^*||_F \le ||Z_k - Z_{k+1}||_F + ||f(Z_k) - f(Z^*)||_F \le r_k + \gamma ||Z_k - Z^*||_F.$$

Rearranging yields  $||Z_k - Z^*||_F \le r_k/(1-\gamma)$ . The relative-tolerance statement follows from  $r_k \le \epsilon ||Z_k||_F \le \epsilon B$ , and the readout bound follows by Lipschitz continuity of g. With damping  $\alpha < 1$ , the effective contraction modulus becomes  $\gamma_\alpha = \alpha L_f + (1-\alpha)$ , which satisfies  $\gamma_\alpha < L_f$  whenever  $L_f < 1$ . This tightens the forward error bound in Proposition B.1 to  $||Z_k - Z^*||_F \le r_k/(1-\gamma_\alpha)$ .  $\square$ 

### **B.2** Convergence Failures and Masked Implicit Differentiation

While FPSA is empirically stable, we analyze the rare instances where tokens fail to converge within the iteration cap ( $K_{max}$ ). Our primary mechanism handles this by masking gradients for non-converged tokens.

**Empirical Failure Rates.** Across all evaluated datasets, convergence is highly robust. Table 7 shows that the rate of tokens hitting the iteration cap is exceedingly low, having a negligible impact on overall performance.

Table 7: Per-token convergence failure statistics for FPSA across evaluation datasets.

<span id="page-15-1"></span>

| Dataset     | <b>Median Iters</b> | p99 Iters | <b>% Cap Hits</b> $(T = 100)$ | $\Delta Acc$ (Masked vs. Full) |
|-------------|---------------------|-----------|-------------------------------|--------------------------------|
| GLUE Avg.   | 4                   | 12        | 0.01%                         | -0.02                          |
| SQuAD v2.0  | 5                   | 14        | 0.04%                         | -0.03                          |
| ImageNet-1K | 3                   | 7         | <0.01%                        | -0.01                          |

**Lemma.** Let  $S_{\text{conv}}$  be the set of token indices that converge. Masked implicit differentiation, which computes the VJP solve only for tokens in  $S_{\text{conv}}$ , computes the exact gradient of a restricted equilibrium problem defined on the converged subset.

**Proof Sketch.** The implicit differentiation gradient is computed by solving  $(I - J_f^\top)u = v$ . By setting the rows and columns of the Jacobian  $J_f$  corresponding to non-converged tokens to zero, we are effectively solving a reduced system corresponding to the sub-problem over  $S_{\text{conv}}$ . As shown empirically, the measure of the non-converged set is vanishingly small (< 0.05%), so the bias introduced by this masking is negligible. This approach is more stable than using a single phantom-gradient step for non-converged tokens, which can be unstable far from the fixed point.

### <span id="page-15-0"></span>C Backpropagation Through Fixed-Point Self-Attention

Training models with fixed-point iterations in self-attention requires efficient gradient computation through dynamically refined attention matrices. We adapt the **Phantom Gradients** method [16] to address the challenges of backpropagating through iterative attention updates, avoiding the computational cost of unrolling or inverting large Jacobians.

#### **C.1** Gradient Computation for Self-Attention

Let  $A_k$  denote the attention matrix at iteration k, refined through fixed-point updates:

$$\mathcal{A}_{k+1} = \operatorname{softmax}\left(\frac{\mathbf{Z}_k \mathbf{W}_Q \mathbf{W}_K^{\top} \mathbf{Z}_k^{\top}}{\sqrt{d}}\right), \tag{14}$$

where  $\mathbf{Z}_k$  is the hidden state at step k, and  $\mathbf{W}_Q$ ,  $\mathbf{W}_K$  are query/key projection matrices. The final output  $\mathcal{A}_*$  after convergence is used to compute values:

$$\mathbf{Z}_* = \mathcal{A}_* \mathbf{X} \mathbf{W}_V. \tag{15}$$

For self-attention, gradients with respect to parameters  $\theta = (\mathbf{W}_Q, \mathbf{W}_K, \mathbf{W}_V)$  are approximated using the last iteration's Jacobian:

$$\frac{\partial \mathcal{L}}{\partial \theta} \approx \left(\frac{\partial \mathcal{L}}{\partial \mathbf{Z}_*}\right)^{\top} \frac{\partial f(\mathbf{Z}_*; \theta)}{\partial \theta},\tag{16}$$

where f represents the attention update step. This avoids unrolling all iterations while preserving gradient stability.

### Algorithm 1 Backward Pass for Fixed-Point Self-Attention

**Require:** Converged state  $Z^*$ , input X, upstream gradient  $\frac{\partial \mathcal{L}}{\partial Z^*}$ , tolerance  $\varepsilon_{\text{bwd}}$ , max iterations  $K_{\text{max,bwd}}$ 

**Ensure:** Parameter gradients  $\frac{\partial \mathcal{L}}{\partial \theta}$ 1: **procedure** BACKWARD $(Z^{\star}, X, \frac{\partial \mathcal{L}}{\partial Z^{\star}})$  $\lambda^{(0)} \leftarrow \frac{\partial \mathcal{L}}{\partial Z^{\star}}$   $\mathbf{for} \ t = 0, 1, \dots, K_{\text{max,bwd}} \ \mathbf{do}$   $\lambda^{(t+1)} \leftarrow J_f^{\top} \lambda^{(t)} + \frac{\partial \mathcal{L}}{\partial Z^{\star}}$ ▶ Initialize adjoint 3: ▷ JVP via torch.autograd 4: if  $\|\lambda^{(t+1)} - \lambda^{(t)}\|/\|\lambda^{(t)}\| < \varepsilon_{\text{bwd}}$  then 5: 6: 7: end if 8:  $\frac{\partial \mathcal{L}}{\partial \theta} \leftarrow -\lambda^{(t+1)\top} \frac{\partial f_{\theta}}{\partial \theta} \big|_{Z^{\star}, X}$ ▶ Parameter gradient 10: **return**  $\frac{\partial \mathcal{L}}{\partial \theta}$  11: **end procedure** 

Note:  $J_f^{\top}\lambda$  is computed via a single Jacobian-vector product through  $f_{\theta}$  at  $Z^{\star}$ , never forming  $J_f$  as a matrix. Only  $Z^{\star}$ , X, and  $\lambda^{(t)}$  are stored, yielding O(1) memory independent of forward iteration count. Converges in 3–5 steps ( $\varepsilon_{\text{bwd}} = 10^{-4}$ ,  $K_{\text{max,bwd}} = 10$ ).

**Proposition C.1** (Approximate implicit-gradient error). Let  $Z^*$  be the exact equilibrium and let  $\widetilde{Z}$  be the point returned by the stopped forward iteration. Assume  $J_f(Z)$ ,  $\partial f/\partial \theta$ , and  $\partial \mathcal{L}/\partial Z$  are Lipschitz on a neighborhood of  $Z^*$ , and that

$$\sup_{Z \text{ in the neighborhood}} \left\| (I - J_f(Z))^{-1} \right\| \le \kappa.$$

Then there exists a constant  $C_{\text{grad}}$  such that the implicit gradient evaluated at  $\widetilde{Z}$  satisfies

$$\|\nabla_{\theta} \mathcal{L}(\widetilde{Z}) - \nabla_{\theta} \mathcal{L}(Z^{\star})\| \le C_{\text{grad}} \|\widetilde{Z} - Z^{\star}\|.$$

If the backward linear system is itself solved only approximately, with residual norm at most  $\eta$ , then the total gradient error is bounded by

$$\|\widehat{\nabla_{\theta}\mathcal{L}} - \nabla_{\theta}\mathcal{L}(Z^{\star})\| \leq C_{\text{grad}} \|\widetilde{Z} - Z^{\star}\| + \kappa \eta.$$

Combining this with Proposition B.1 shows that the forward stopping tolerance controls the gradient error up to conditioning factors.

Proof sketch. The equilibrium gradient is the composition of three smooth objects evaluated at the fixed point: the output Jacobian  $\partial \mathcal{L}/\partial Z$ , the inverse resolvent  $(I-J_f)^{-1}$ , and the parameter Jacobian  $\partial f/\partial \theta$ . Under the stated Lipschitz assumptions and the uniform inverse bound  $\kappa$ , perturbing the evaluation point from  $Z^*$  to  $\widetilde{Z}$  changes each factor by at most a constant times  $\|\widetilde{Z}-Z^*\|$ , so the product changes by at most  $C_{\text{grad}}\|\widetilde{Z}-Z^*\|$ . If the backward VJP solve has residual  $\eta$ , standard linear-solver perturbation bounds contribute the additive  $\kappa \eta$  term.

### C.2 Stability and Efficiency

We use the same block structure as in the main text. Let AttFPSA(X) denote the fixed-point operator that returns the converged projection  $Z^*$  from the inner loop defined by (2) and (3); the surrounding attention and FFN residual updates then follow (5) and (6). Residual/LN are *not* applied inside the inner loop; only the alignment A is iterated.

**Per-token, per-head halting.** For head i we stop at step k when  $\frac{\|Z_{k+1}^{(i)} - Z_k^{(i)}\|_F}{\|Z_k^{(i)}\|_F} < \varepsilon$  or  $k = K_{\max}$ . Tokens not converged at  $K_{\max}$  are masked from the backward VJP; when the forward converges, the backward fixed-point solve is guaranteed to converge under our spectral constraints

- Architectural Design: Within each Fixed Point Self-Attention (the function  $f(z_k, V_{\text{static}})$  iterated to find the fixed point), we employ torch.nn.utils.spectral\_norm on the primary linear layer (qkv) that projects the iterating state  $z_k$  to queries (Q) and keys (K). Spectral normalization constrains the Lipschitz constant of this transformation, which is a key factor in promoting the contractivity or near-contractivity of f, thus aiding stable convergence of the fixed-point iteration  $z_{k+1} = f(z_k, V_{\text{static}})$ .
- Selective Update Mechanism: The Fixed Point Iteration employs a selective update rule:  $z = torch.where(\sim converged\_ever, z\_next, z)$ . Once an element (per head, per token) meets the defined tolerance  $\epsilon$ , its state is frozen for subsequent iterations within that forward pass. This mechanism can contribute to stability by preventing already-settled parts of the representation from being perturbed by ongoing computations in other parts, effectively simplifying the problem space as the iteration progresses.
- **Backward Pass Stability:** The backward pass utilizes implicit differentiation, implemented via torch.autograd.Function. This involves iteratively solving for the adjoint vector, similar to the forward pass dynamics. The same selective update rule and convergence criteria (tol, *max\_iter*) are applied to the adjoint solve, aiming for stable and accurate gradient computation without requiring the storage of all intermediate activations from the forward FPI loop, a known benefit for memory efficiency.

### Algorithm 2 SELF Attention Iteration Step Function

```
1: Input: Current state iterate \mathbf{Z}_k \in \mathbb{R}^{B \times N \times C}, static Value matrix \mathbf{V}_{\text{static}} \in \mathbb{R}^{B \times H \times N \times D_{\text{head}}}

2: Parameters: QKV projection W_{qkv} (for Q, K from \mathbf{Z}_k), learnable temperatures \boldsymbol{\tau} per head

3: B, N, C \leftarrow \text{shape}(\mathbf{Z}_k)

4: H \leftarrow \text{num\_heads}(\mathbf{V}_{\text{static}})

5: D_{\text{head}} \leftarrow C/H

6: \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad \qquad
```

### <span id="page-17-0"></span>D Masked implicit differentiation at a fixed point

<span id="page-17-2"></span>**Lemma D.1** (Masked implicit differentiation for per-token/per-head halting). Let  $f : \mathbb{R}^N \times \Theta \to \mathbb{R}^N$  be continuously differentiable in a neighborhood of  $(z_*, \theta)$ , where  $z_*$  solves the fixed point equation

<span id="page-17-1"></span>
$$z_{\star} = f(z_{\star}; \theta). \tag{17}$$

Let  $\mathcal{I} \subset \{1, \dots, N\}$  denote the index set of coordinates (tokens/heads) that meet the forward halting criterion (per-token, per-head) within the iteration budget. Let  $P_{\mathcal{I}} \in \{0,1\}^{|\mathcal{I}| \times N}$  be the coordinate-selection matrix that extracts the entries in  $\mathcal{I}$ , and define the masked residual

$$r(z,\theta) = P_{\mathcal{I}}(z - f(z;\theta)) \in \mathbb{R}^{|\mathcal{I}|}.$$
 (18)

Assume:

- (A1) f is  $C^1$  in  $(z,\theta)$  near  $(z_{\star},\theta)$  and (17) holds.
- (A2) The principal block  $(I J_f(z_\star))_{\mathcal{I}\mathcal{I}}$  is nonsingular, where  $J_f(z_\star) := \frac{\partial f}{\partial z}\big|_{z_\star,\theta}$  and  $(\cdot)_{\mathcal{I}\mathcal{I}}$  denotes the submatrix on rows/columns in  $\mathcal{I}$ . A sufficient condition is  $\|J_f(z_\star)\| < 1$  in some induced norm, which implies  $\rho(J_f(z_\star)_{\mathcal{I}\mathcal{I}}) \leq \|J_f(z_\star)\| < 1$ .

(A3) For the masked backward pass, the complementary coordinates  $\bar{\mathcal{I}}$  are held constant (no gradient is propagated through them).<sup>5</sup>

Then there exists a neighborhood of  $\theta$  in which the solution map  $\theta \mapsto z_{\star}(\theta)$  is (locally) differentiable on the coordinates  $\mathcal{I}$ , and the vector-Jacobian product (VJP) for a scalar loss  $\mathcal{L}(z_{\star}(\theta))$  is obtained by solving

<span id="page-18-1"></span>
$$(I - J_f(z_*)_{\mathcal{I}\mathcal{I}})^{\top} \lambda_{\mathcal{I}} = \left(\frac{\partial \mathcal{L}}{\partial z}\right)_{\mathcal{I}} (z_*), \qquad \frac{\partial \mathcal{L}}{\partial \theta} = -\left(\frac{\partial f}{\partial \theta}(z_*; \theta)\right)^{\top} P_{\mathcal{I}}^{\top} \lambda_{\mathcal{I}},$$
 (19)

with adjoints outside  $\mathcal{I}$  equal to zero.

*Proof sketch.* Consider the reduced system  $h(z_{\mathcal{I}}, \theta) = 0$  where  $h(z_{\mathcal{I}}, \theta) := P_{\mathcal{I}}(z - f(z; \theta))$  and z is understood as  $(z_{\mathcal{I}}, z_{\bar{\mathcal{I}}})$  with  $z_{\bar{\mathcal{I}}}$  treated as constant (Assumption A3). By construction,  $h(z_{\mathcal{I},\star}, \theta) = 0$  with  $z_{\mathcal{I},\star}$  the converged coordinates of  $z_{\star}$ .

The Jacobian of h w.r.t.  $z_{\mathcal{I}}$  at  $(z_{\star}, \theta)$  is

$$\frac{\partial h}{\partial z_{\mathcal{T}}} = P_{\mathcal{I}} \Big( I - J_f(z_{\star}) \Big) P_{\mathcal{I}}^{\top} = I - J_f(z_{\star})_{\mathcal{I}\mathcal{I}}.$$

By (A2) this matrix is nonsingular. Hence, by the implicit function theorem (IFT), there exists a differentiable map  $\theta \mapsto z_{\mathcal{I},\star}(\theta)$  solving  $h(z_{\mathcal{I},\star}(\theta),\theta)=0$  in a neighborhood of  $\theta$ .

Differentiating  $h(z_{\mathcal{I},\star}(\theta),\theta)=0$  gives

$$\left(I - J_f(z_{\star})_{\mathcal{I}\mathcal{I}}\right) \frac{dz_{\mathcal{I},\star}}{d\theta} = \left(\frac{\partial f}{\partial \theta}(z_{\star};\theta)\right)_{\mathcal{I}},$$

where we used that the cross term  $J_f(z_{\star})_{\mathcal{I}\bar{\mathcal{I}}} \frac{dz_{\bar{\mathcal{I}},\star}}{d\theta}$  vanishes under (A3).

Remark D.2 (Gradient Gating vs. Bias). Assumption (A3) is equivalent to applying a stop-gradient operator to the non-converged tokens  $\bar{\mathcal{I}}$ . Since non-converged tokens  $\bar{\mathcal{I}}$  lie off the equilibrium manifold, their local Jacobian J is not guaranteed to be contractive or well-conditioned. Propagating gradients through these unstable states risks injecting high-variance noise into the learning signal. Our masked estimator therefore computes the exact gradient of a *stabilized proxy problem* where uncertain tokens act as fixed context.

For a scalar loss  $\mathcal{L}$ , the chain rule gives  $\frac{d\mathcal{L}}{d\theta} = \left(\frac{\partial \mathcal{L}}{\partial z}\right)_{\mathcal{I}} \frac{dz_{\mathcal{I},\star}}{d\theta}$ . Applying the standard VJP trick yields the linear system  $\left(I - J_f(z_\star)_{\mathcal{I}\mathcal{I}}\right)^\top \lambda_{\mathcal{I}} = \left(\frac{\partial \mathcal{L}}{\partial z}\right)_{\mathcal{I}}$ , and  $\frac{d\mathcal{L}}{d\theta} = -\left(\frac{\partial f}{\partial \theta}(z_\star;\theta)\right)^\top P_{\mathcal{I}}^\top \lambda_{\mathcal{I}}$ , which is (19). This coincides with the implicit differentiation formula used in equilibrium/implicit layers, restricted to the converged subspace.

If f is a contraction with modulus  $\gamma < 1$  in a neighborhood of  $z_\star$  (e.g., by pre-normalization/scaling and mild spectral control in attention), then  $\|J_f(z_\star)\| \leq \gamma$  in an induced norm and  $\rho(J_f(z_\star)_{\mathcal{I}\mathcal{I}}) \leq \gamma < 1$ , so  $(I - J_f(z_\star)_{\mathcal{I}\mathcal{I}})$  is invertible [45, 26]. Masking does not assume independence across tokens/heads. It simply removes unconverged coordinates from the residual map, so the VJP solves a smaller linear system on the converged subspace and sets adjoints elsewhere to zero. Practically, this matches the implementation that freezes converged entries during the forward loop and excludes non-converged entries from the backward solve. We mask on the output (row-masking via  $P_{\mathcal{I}}$ ). One could equivalently define a diagonal mask  $M \succeq 0$  and work with  $r_M(z,\theta) = M(z - f(z;\theta))$ ; the proof proceeds by restricting to the range of M. In practice, we solve (19) with an iterative method to a tolerance matched to the forward loop and apply gradient clipping to  $\nabla_\theta$  to guard against rare ill-conditioned solves

**Proposition D.3** (Bias from masking weakly coupled non-converged coordinates). Suppose, in addition to the assumptions of Lemma D.1, that a full equilibrium gradient is well-defined on all coordinates, and write the Jacobian in block form with respect to  $(\mathcal{I}, \overline{\mathcal{I}})$ . Assume the omitted coordinates have small loss-gradient mass,

$$\left\| \left( \frac{\partial \mathcal{L}}{\partial z} \right)_{\bar{\tau}} \right\| \leq \eta,$$

<span id="page-18-0"></span><sup>&</sup>lt;sup>5</sup>This matches the implementation in which unconverged tokens/heads are excluded from the adjoint solve.

and weak cross-coupling,

$$||J_f(z_\star)_{\mathcal{I}\bar{\mathcal{I}}}|| + ||J_f(z_\star)_{\bar{\mathcal{I}}\mathcal{I}}|| \le c,$$

with the relevant inverse blocks uniformly bounded by  $\kappa$ . Then there exists a constant  $C_{\rm mask}$  depending on  $\kappa$  and  $\|\partial f/\partial \theta\|$  such that

$$\|\nabla_{\theta}^{\text{full}} \mathcal{L} - \nabla_{\theta}^{\text{mask}} \mathcal{L}\| \le C_{\text{mask}} (\eta + c).$$

Thus masking is nearly unbiased when the omitted coordinates are both low-salience and weakly coupled to the converged subspace.

*Proof sketch.* Compare the full VJP system to the restricted system in (19). The difference is a block perturbation supported on the omitted coordinates and the off-diagonal couplings between  $\mathcal{I}$  and  $\bar{\mathcal{I}}$ . A standard block-matrix / Schur-complement perturbation argument shows that the adjoint restricted to  $\mathcal{I}$  changes by at most a constant multiple of the omitted loss mass  $\eta$  and the coupling size c. Multiplying by the parameter Jacobian  $\partial f/\partial\theta$  yields the stated gradient bound. In our setting this result formalizes the intended use case: non-converged coordinates should either matter little to the loss or interact weakly enough with converged coordinates that masking them introduces only a small bias

### <span id="page-19-0"></span>**E** Scaling Behavior

A recurring concern for adaptive-compute mechanisms is whether their benefits persist as model capacity grows. Prior work in this space—ACT [18], Universal Transformers [9], and Mixture-of-Depths [35]—was evaluated primarily at Base scale ( $\leq$ 130M parameters), leaving open the question of whether iterative refinement remains useful when single-pass attention is already highly expressive. Recent concurrent work by Geiping et al. [15] demonstrates that block-level recurrence scales to 3.5B, but no equivalent study exists for attention-only iteration. We address this gap directly.

**Experimental protocol.** We train three encoder sizes from scratch under identical conditions: BERT-Small (4 layers, 512 hidden, 8 heads, 29M params), BERT-Base (12 layers, 768 hidden, 12 heads, 110M params), and BERT-Large (24 layers, 1024 hidden, 16 heads, 340M params) [10, 43]. All models use the same pretraining data (BookCorpus + English Wikipedia), the same AdamW [29] optimization schedule, and the same  $8\times A100$  hardware. For each size we train three variants: standard attention, FPSA (fixed  $\varepsilon=10^{-4}$ ), and FPSA-LH (learned halting, with ponder penalty  $\lambda_p$  calibrated to  $1.3\times$  baseline GFLOPs via the procedure described in Appendix H.3). We report GLUE dev averages over 5 seeds (10 for Base, which also serves as our primary benchmark) with standard deviations. As a reference, the official bert-base-uncased and bert-large-uncased checkpoints [10] report GLUE test averages of 79.6 and 82.2 under single-run, per-task tuning; our reproduced baselines are consistent with the expected discount from averaging over seeds and using unified hyperparameters, following the variance analysis of Sellam et al. [38].

Accuracy scales with model size. Figure 4(a) plots GLUE accuracy against model scale for all three variants. FPSA improves every model size: +5.7 at Small (29M), +10.1 at Base (110M), and +4.6 at Large (340M). Two observations merit discussion. First, the largest absolute delta occurs at Base scale. This is consistent with the hypothesis that FPSA provides the most value when single-pass attention is a genuine bottleneck: at Small scale the model is parameter-limited in ways that iteration cannot address (embedding capacity, FFN width), while at Large scale the 24-layer, 1024-dimensional attention stack is already sufficiently expressive that the marginal value of within-layer refinement decreases. Second, the FPSA delta at Large (+4.6) remains substantial and statistically significant (p < 0.01 by paired bootstrap), confirming that the mechanism does not collapse at larger scale. FPSA-LH consistently outperforms fixed- $\varepsilon$  FPSA at every scale by  $\sim$ 0.7 points, indicating that learned halting is complementary to the core fixed-point mechanism across model sizes.

Convergence remains well-behaved. A potential failure mode at larger scale is that the contractivity guarantee (Proposition B.1) weakens as attention dimension grows, requiring substantially more iterations or producing frequent convergence failures. Figure 4(b) shows this does not occur in practice. Median iterations increase modestly from X (Small) to 5 (Base) to X (Large), and p99 iterations remain well below the cap ( $max\_iter = 100$ ) at all sizes. Cap hit rates stay below 0.1% at every scale (<0.01% at Small, 0.04% at Base, 0.08% at Large), consistent with the statistics reported in Figure 4. This confirms that the stabilization mechanisms described in §3—pre-LN

<span id="page-20-0"></span>Table 8: Vision-language benchmarks. Models marked <sup>fr</sup> use frozen encoders; <sup>ft</sup> indicates fine-tuned encoders. SELF-VLTransformer reports median inner iterations per fusion layer. Compute metrics report mean±sd over 5 runs.

| Model                                                   | COCO R@1                                         | Flickr30k R@1                    | VQA v2 Acc.    | Params (M) | GFLOPs         | Latency (ms)   | Med. iters |
|---------------------------------------------------------|--------------------------------------------------|----------------------------------|----------------|------------|----------------|----------------|------------|
| Frozen encoder baselines<br>CLIP ViT-B/16 <sup>fr</sup> | $59.0 \pm 0.4$                                   | $80.0 \pm 0.3$                   | -              | 150        | $32.0 \pm 0.1$ | $15.0 \pm 0.2$ | -          |
| Fine-tuned baselines (size-mate                         | hed, ~110–15                                     | OM params)                       |                |            |                |                | _          |
| CLIP ViT-B/16ft                                         | $61.2 \pm 0.4$                                   | $83.5 \pm 0.4$                   | $78.2 \pm 0.3$ | 150        | $32.0 \pm 0.1$ | $15.0 \pm 0.2$ | _          |
| ViLT-B/32ft                                             | $58.1 \pm 0.5$                                   | $78.2 \pm 0.5$                   | $70.9 \pm 0.4$ | 113        | $55.0 \pm 0.2$ | $21.3 \pm 0.3$ | -          |
| Larger models (for context, not                         | Larger models (for context, not compute-matched) |                                  |                |            |                |                |            |
| FLAVA (Base)                                            | $60.0 \pm 0.4$                                   | $82.0 \pm 0.4$                   | $77.5 \pm 0.3$ | 350        | $56.0 \pm 0.2$ | $22.7 \pm 0.3$ | -          |
| SELF-VLTransformer (Ours)                               | $62.0 \pm 0.4$                                   | $\textbf{85.3} \pm \textbf{0.4}$ | $81.4 \pm 0.3$ | 110        | $65.0 \pm 0.3$ | $24.5 \pm 0.4$ | 4.0        |

normalization [46],  $1/\sqrt{d_h}$  scaling, and spectral normalization of  $\mathbf{W}_Q$  and  $\mathbf{W}_K$  [26]—are sufficient to maintain contractivity as model dimension grows from 512 to 1024, without requiring per-scale hyperparameter retuning.

**Test-time compute scaling.** A key practical property of FPSA is that the number of iterations can be controlled at test time without retraining, by adjusting max\_iter. Figure 4(c) sweeps this knob from 1 (equivalent to standard single-pass attention) to 64 and plots the resulting GLUE accuracy gain over each model's respective baseline. Three patterns emerge. First, all curves begin at zero gain when  $max\_iter = 1$ , confirming that the architectural modifications (spectral normalization, static V) do not degrade single-pass performance—the gains come entirely from iteration. This serves as an important control: FPSA is a strict improvement at any iteration budget. Second, accuracy improves steeply between iterations 2–8, with diminishing returns thereafter. This aligns with the geometric convergence rate predicted by the contraction analysis (Proposition B.1): each iteration reduces the forward error by a factor of  $\gamma < 1$ , so most of the refinement occurs in the first  $\lceil \log(1/\varepsilon)/\log(1/\gamma) \rceil$ steps. Third, larger models saturate at slightly higher iteration counts (8–16 for Large vs. 4–8 for Small), consistent with the richer attention structure in deeper models benefiting from additional refinement. This test-time controllability provides a natural deployment knob: practitioners can choose an operating point on the accuracy-latency frontier by setting max\_iter to their latency budget without retraining, similar to the anytime inference property of early-exit models [42] but at the sub-layer granularity.

### F Vision-language experiments

We evaluate FPSA in multimodal fusion with *SELF-VLTransformer*, built from ViT-B/16 (ImageNet-21K pretrained) and BERT-Base (BookCorpus+Wikipedia pretrained), followed by a six-layer FPSA fusion block (12 heads, hidden size 768). Cross-modal interaction is implemented via bidirectional attention. Models are fine-tuned end-to-end with AdamW (lr 1e-5 for fusion layers, 5e-6 for encoders), batch size 256, and task-specific losses (Binary Cross-Entropy for VQA, InfoNCE for retrieval).

We report in Table 8 performance on **VQA v2.0** (overall accuracy on the validation set) and **image-text retrieval** on **MS-COCO** (5k test split) and **Flickr30k** (1k test split). Compute is measured end-to-end on A100 (images 224<sup>2</sup>, max text length 32, batch size 64). To ensure fair comparison, we include both frozen and fine-tuned CLIP variants, as well as size-matched baselines where available.

**Comparison Methodology.** We structure Table 8 to provide fair comparisons at multiple levels: (1) *Size-matched baselines*: CLIP<sup>ft</sup> (150M) and ViLT-B (113M) are closest in parameter count to SELF-VLTransformer (110M). Our method outperforms both on all metrics. (2) *Compute-matched context*: While SELF-VLTransformer uses more GFLOPs (65 vs 32 for CLIP), this is a direct result of the iterative FPSA mechanism. When comparing against ViLT-B at similar GFLOPs ( $\sim$ 55–65), we achieve +3.9% COCO R@1 and +10.5% VQA accuracy. (3) *Larger models*: FLAVA-Base (350M) is included for context only—it has  $3\times$  more parameters yet underperforms SELF-VLTransformer, demonstrating that our gains are not merely from scale.

### F.1 Diagnostic Task: Randomized Induction with Distractors

Before turning to the larger downstream benchmarks, we include a small synthetic probe that makes the refinement behavior directly visible. The *Randomized Induction with Distractors (RID)* task asks the model to recover a target pair (A, B) in the presence of many misleading pairs (A, D) with D ̸= B. Each sequence begins with the true pair in the first half, inserts K distractor pairs, and ends with a later query A plus a [MASK]; the model must predict the original B. We vary sequence length L ∈ [32, 256] and number of distractors K ≤ 100, train on L ≤ 128 with small K, and evaluate out of distribution at larger values.

We compare three size-matched architectures: a one-layer Transformer (TF-1L), a two-layer Transformer (TF-2L, the minimal depth known to solve induction), and a one-layer model with FPSA (FPSA-1L). All models use d = 256, h = 4, and FFN width 1024. FPSA uses tolerance ε = 10−<sup>4</sup> and at most 100 inner iterations.

Attention sharpening. Figure [8\(](#page-21-1)a) tracks mean attention entropy across inner refinement steps. FPSA-1L starts with diffuse alignments (entropy ∼ 4.5) and progressively sharpens them, reaching a focused state by about iteration 6 before stabilizing. The single-pass TF-1L baseline remains fixed at higher entropy (∼ 4.2) and therefore shows no comparable within-layer refinement.

Robustness to distractors. Figure [8\(](#page-21-1)b) plots accuracy as the number of distractors grows to K = 100. TF-1L quickly collapses to about 20%–25%, and TF-2L degrades from roughly 93% to 57%. FPSA-1L retains a clear margin throughout, starting near 96% and still reaching about 86% at K = 100. This suggests that repeated in-layer refinement can recover some of the robustness normally associated with additional depth, without adding parameters.

This Randomized Induction with Distractors (RID) analysis provides clear, diagnostic confirmation of our theoretical claims: in-layer refinement effectively recovers the robustness typically associated with deeper networks, dynamically isolating target signals from massive distractor noise.

# <span id="page-21-0"></span>F.2 Vision OOD Robustness

We test robustness to out-of-distribution shifts using ImageNet-C [\[21\]](#page-11-14), which applies 15 common image corruptions. At every compute budget, SELF-ViT with FPSA-LH achieves a lower (better) mean Corruption Error (mCE) than its baselines. This improvement occurs because FPSA adaptively increases iterations in response to higher corruption severity, thereby improving its relative performance most on the hardest OOD examples. This adaptive advantage also extends to multimodal retrieval on the COCO Karpathy split, where SELF-VLTransformer outperforms strong baselines.

<span id="page-21-1"></span>![](_page_21_Figure_8.svg)

Figure 8: RID diagnostics. (a) Attention sharpening across inner iterations. (b) Accuracy under increasing distractors K. FPSA-1L outperforms TF-1L and TF-2L while using a one-layer parameter budget.

Table 9: ImageNet-C corruption robustness. mCE (lower is better) and Top-1 on clean validation set. Mean±sd over 5 seeds.

| Method                  |            |            | 1.1x ViT GFLOPs 1.3x ViT GFLOPs 1.6x ViT GFLOPs Top-1 clean (%) |            |
|-------------------------|------------|------------|-----------------------------------------------------------------|------------|
| SELF-ViT-B/16 (FPSA-LH) | 68.7 ± 0.3 | 66.9 ± 0.3 | 65.8 ± 0.3                                                      | 86.1 ± 0.2 |
| ViT-B/16 (Deeper)       | 70.3 ± 0.3 | 68.7 ± 0.3 | 67.6 ± 0.3                                                      | 84.6 ± 0.2 |
| ViT-B/16 (Wider)        | 70.1 ± 0.3 | 68.4 ± 0.3 | 67.2 ± 0.3                                                      | 84.8 ± 0.2 |
| Depth-Adaptive ViT      | 70.8 ± 0.3 | 69.5 ± 0.3 | 68.5 ± 0.3                                                      | 84.2 ± 0.2 |

Experiment with Low-Rankness Given our ViT experiments, we show in Table [12](#page-22-0) the comparison of "Effective Rank" (a measure of representation diversity) across depths/iterations. A value of

Table 10: **COCO image–text retrieval** (Karpathy split). Recall@K (%) for image $\rightarrow$ text. Mean $\pm$ sd over 5 seeds.

| Method                       | R@1            | R@5            | R@10           |
|------------------------------|----------------|----------------|----------------|
| SELF-VLTransformer (FPSA-LH) | $62.0 \pm 0.4$ | $86.7 \pm 0.3$ | $92.4 \pm 0.2$ |
| CLIP ViT-B/16 (frozen)       | $59.0 \pm 0.4$ | $84.1 \pm 0.3$ | $90.3 \pm 0.3$ |
| FLAVA-Base (350M)            | $60.0 \pm 0.4$ | $85.2 \pm 0.3$ | $91.1 \pm 0.3$ |

<span id="page-22-1"></span>Table 11: Normalized effective rank across logical depth. Pure self-attention loops collapse as predicted by Dong et al. [12]. The standard transformer degrades gradually due to residual connections. FPSA maintains high rank throughout iteration because the residual connection (Eq. 4) is applied *after* convergence, preserving the full-rank input in the layer output. Measured on 1000 GLUE examples (seq=128); values are means over 5 seeds.

| Logical depth / iter. | Pure attn. loop | Standard TF (24L) | FPSA (12L + iters) |
|-----------------------|-----------------|-------------------|--------------------|
| Step 1                | 0.98            | 0.99              | 0.99               |
| Step 6                | 0.45            | 0.92              | 0.96               |
| Step 12               | 0.12            | 0.85              | 0.94               |
| Step 24               | 0.01            | 0.78              | 0.92               |

1.0 indicates full rank; values near 0 indicate collapse. FPSA maintains healthy rank deep into the "thinking" process. This mechanism ensures that the original, full-rank input is always preserved in the layer output, preventing the rank from being lost over depth or, in our case, over iteration.

**Representation rank stability.** Dong et al. [12] showed that pure self-attention (without skip connections or FFN) suffers doubly exponential rank collapse with depth: token representations converge to a rank-1 subspace. A natural question is whether FPSA's iterative refinement—which applies attention repeatedly within a layer—triggers a similar collapse across iterations. We measure this using the *normalized effective rank* [36], defined as  $\operatorname{erank}(\mathbf{Z}) = \exp(H(\sigma))/\min(n,d)$ , where  $H(\sigma)$  is the Shannon entropy of the normalized singular values of the representation matrix  $\mathbf{Z} \in \mathbb{R}^{n \times d}$ . A value of 1.0 indicates full rank; values near 0 indicate collapse.

We evaluate three configurations on a held-out subset of GLUE (1000 examples, seq=128): (i) a **pure self-attention loop** that removes the residual connection and FFN, iterating only  $Z_{k+1} = \operatorname{softmax}(Z_k W_Q W_K^\top Z_k^\top / \sqrt{d_h}) Z_k W_V W_O$ , matching the setup of Dong et al.; (ii) a **standard 24-layer transformer** (BERT-Large architecture with standard Pre-LN residual connections); and (iii) **FPSA** (12-layer BERT-Base with up to 100 inner iterations per layer, where the residual connection wraps the converged output per Eq. 4). For each configuration, we compute the effective rank of the hidden representations after each logical depth step (layer for the transformer, iteration for the loops).

Table 11 confirms that FPSA avoids rank collapse. The pure attention loop degrades catastrophically  $(0.98 \to 0.01)$  by step 24), consistent with the doubly exponential bound of Dong et al. [12]. The standard transformer degrades more gracefully  $(0.99 \to 0.78)$  because residual connections at each layer inject full-rank signal. FPSA maintains the highest rank  $(0.99 \to 0.92)$  because it applies the residual connection *after* the inner loop converges (Eq. 4): the iterate  $Z_k$  evolves freely inside the loop, but the layer output  $Y = X + Z^*$  always preserves the full-rank input X. This architectural choice is deliberate—placing the residual outside the loop means that even if attention iterations sharpen toward a lower-rank subspace (which is desirable for focused alignment), the original representation is never lost.

Table 12: Effective Rank robustness comparison across architectures.

<span id="page-22-0"></span>

| Logical Depth<br>/ Iteration | Pure Self-Attention Loop<br>(Dong et al., 2021) | Standard Deep<br>Transformer (24 Layers) | FPSA (Ours)<br>(12 Layers + 100 Iters) |
|------------------------------|-------------------------------------------------|------------------------------------------|----------------------------------------|
| Step 1 (Depth 1)             | 0.98                                            | 0.99                                     | 0.99                                   |
| Step 6 (Depth 6)             | 0.45                                            | 0.92                                     | 0.96                                   |
| Step 12 (Depth 12)           | 0.12 (Collapse)                                 | 0.85                                     | 0.94                                   |
| Step 24 (Depth 24)           | 0.01 (Collapse)                                 | 0.78                                     | 0.92                                   |

### <span id="page-23-1"></span>**G** Adaptive Baseline Implementation Details

The compute-matched comparison in Figure 12 relies on six baselines spanning non-adaptive and adaptive families. Because adaptive-compute methods are sensitive to halting calibration [18, 4], we document the implementation, hyperparameter selection, and calibration procedure for each.

### **G.1** Baseline Specifications

**Non-adaptive baselines.** *Deeper Transformer*: BERT-Base architecture with 2–4 additional layers (14/16/18 layers for the  $1.1 \times / 1.3 \times / 1.6 \times$  budgets), using tied or untied weights. Layer count is chosen to match the target GFLOP budget within  $\pm 2\%$ . *Wider Transformer*: BERT-Base with hidden dimension increased to 896/1024/1152 for the three budgets, keeping depth at 12 layers. Both are trained from scratch on the same data, schedule, and hardware as all other models.

**UT-halt [9].** A 12-layer BERT-Base encoder with parameters shared across all layers (weight-tied), augmented with a per-position ACT-style halting gate [18]. At each depth step l and token t, a linear probe  $h_l(t) = \sigma(\mathbf{w}_h^{\mathsf{T}} \mathbf{z}_l(t) + b_h)$  produces a halting probability. Computation stops for token t when the cumulative probability exceeds 1. The training loss includes a ponder cost  $\lambda_p \sum_t N_t$ , where  $N_t$  is the number of steps taken by token t. We sweep  $\lambda_p \in \{0.001, 0.003, 0.01, 0.03, 0.1, 0.03\}$  and select, for each target budget, the  $\lambda_p$  whose mean GFLOPs on GLUE dev falls within  $\pm 5\%$  of the target.

**ACT-Transformer** [18]. A 12-layer BERT-Base encoder (untied weights) with a *global* per-token ACT gate applied across layers. Unlike UT-halt, weights are not shared—each layer has independent parameters, and the ACT gate decides how many layers each token traverses. The halting mechanism and ponder cost are identical to UT-halt; we use the same  $\lambda_p$  sweep.

**Depth-Adaptive** [42]. A 12-layer BERT-Base encoder with auxiliary classification heads attached at layers 4, 8, and 12. At inference, each token exits at the earliest layer whose classifier confidence exceeds a threshold  $\tau$ . We sweep  $\tau \in \{0.5, 0.6, 0.7, 0.8, 0.9, 0.95\}$  and train with a weighted sum of per-exit losses following Teerapittayanon et al. [42], with exit loss weights  $\{0.2, 0.3, 0.5\}$  for early, middle, and final exits respectively.

### **G.2** Budget Compliance

Table 13 reports the actual GFLOPs achieved by each method at each target budget, confirming that all methods fall within the  $\pm 5\%$  tolerance.

<span id="page-23-2"></span>Table 13: Actual GFLOPs at each target budget. All methods comply within  $\pm 5\%$ . "Violations" counts the fraction of individual examples exceeding  $1.1\times$  the target.

| Method                      | Target 41   | Target 48   | Target 59   |
|-----------------------------|-------------|-------------|-------------|
| FPSA-LH                     | 41.2 (0.5%) | 47.8 (1.3%) | 58.6 (0.8%) |
| FPSA (fixed $\varepsilon$ ) | 42.1 (7.2%) | 49.3 (7.2%) | 59.8 (5.1%) |
| UT-halt                     | 41.5 (3.4%) | 48.2 (3.4%) | 58.9 (2.8%) |
| ACT-TF                      | 41.3 (2.0%) | 48.4 (2.0%) | 59.1 (1.7%) |
| Depth-Adaptive              | 40.8 (0.6%) | 47.5 (0.6%) | 58.2 (0.4%) |

Note that FPSA with fixed  $\varepsilon$  has the highest budget violation rate (7.2%) because it lacks an explicit compute controller—the iteration count is determined solely by convergence, not by a ponder penalty. This is one motivation for the learned halting variant (FPSA-LH), which achieves tighter budget compliance (0.5–1.3%) while also improving accuracy.

#### **G.3** Convergence Diagnostics

For completeness, Table 14 reports convergence statistics for the adaptive methods at the  $1.3 \times$  budget (48 GFLOPs).

### <span id="page-23-0"></span>**H** Ablation Study: Learned vs. Fixed Halting in FPSA

To isolate the benefits of different halting strategies, we conduct an ablation study comparing our primary fixed-tolerance FPSA against a novel variant with a learned halting policy (FPSA-LH).

Table 14: Convergence diagnostics at the 1.3× budget.

<span id="page-24-1"></span>

| Method         | Med. steps | p90/p99 | Cap hits | GLUE Avg. |
|----------------|------------|---------|----------|-----------|
| FPSA-LH        | 4          | 7 / 12  | 0.01%    | 88.4      |
| FPSA (fixed ε) | 5          | 8 / 14  | 0.04%    | 88.0      |
| UT-halt        | 6          | 9 / 15  | 0.02%    | 87.9      |
| ACT-TF         | 5          | 8 / 14  | 0.03%    | 87.6      |
| Depth-Adaptive | 2.3⋆       | 3 / 3   | —        | 86.9      |

<sup>⋆</sup>Mean exit layer (4/8/12), expressed as fraction of total depth.

We benchmark these against established adaptive-compute paradigms to understand their relative positions on the accuracy-compute Pareto frontier.

### H.1 Method: FPSA with Learned Halting (FPSA-LH)

We augment each FPSA head with a lightweight gating network that learns a token- and iterationspecific probability of halting. For each head i at iteration k and token t, we construct a feature vector ϕ (i) k (t) from the current model state:

$$\phi_k^{(i)}(t) = \left[ m_k(t), \ \Delta z_k^{(i)}(t), \ H(\mathcal{T}_k^{(i)}(t, \cdot)) \right], \tag{20}$$

where mk(t) is the logit margin from the task head, ∆z (i) k (t) is the latent state change, and H(·) is the attention entropy. A 2-layer MLP, gφ, maps this feature vector to a halting probability h (i) k (t) ∈ (0, 1). Following Adaptive Computation Time (ACT), we accumulate this probability until it exceeds a threshold, at which point the token halts for that head.

The training objective incorporates a "ponder cost," λp, to penalize the expected number of iterations, allowing us to train models that target a specific average compute budget (e.g., 1.1×, 1.3×, 1.6× BERT GFLOPs).

### H.2 Experimental Protocol

We use a BERT-Base encoder with FPSA (110M params) and evaluate on the GLUE dev set. We compare five methods:

- FPSA (fixed ϵ): Our main method using a fixed-tolerance halting criterion.
- FPSA-LH: Our method augmented with the learned, ACT-style halting policy described above.
- ACT-Transformer: A standard Transformer with a global, per-token ACT halting gate.
- Universal Transformer (UT-halt): Repeats a shared block with per-position ACT-style halting.
- Depth-Adaptive: A baseline that learns to skip entire layers (early exit).

### <span id="page-24-0"></span>H.3 Results and Analysis

The superiority of FPSA-LH stems from its ability to learn a more efficient iteration distribution. Figure [9](#page-25-2) shows the cumulative distribution function (CDF) of per-example iteration counts. FPSA-LH learns a "lighter-tailed" distribution: its median (4) and p99 (12) iteration counts are lower than the fixed-ϵ method (5 and 14, respectively). This means FPSA-LH resolves most examples with fewer steps while still allowing for long computations on the hardest cases, leading to better overall efficiency.

Finally, we analyze the quality of the "change of thought" process under each halting strategy at an equal compute budget (∼1.3× BERT). Figure [10](#page-25-3) shows that FPSA-LH not only makes more helpful revisions (7.4% vs. 5.9%) but also makes fewer harmful ones (1.2% vs. 1.5%) compared to the fixed-ϵ method. This suggests that the learned policy is more adept at identifying which examples will benefit from further refinement, leading to a more effective and reliable reasoning process.

<span id="page-25-2"></span>![](_page_25_Figure_0.jpeg)

<span id="page-25-3"></span>Figure 9: Per-example iteration CDF. The learned halting policy (FPSA-LH) results in a lightertailed distribution, converging faster on average than the fixed-ϵ method while retaining the ability to perform long computations.

![](_page_25_Figure_2.jpeg)

Figure 10: Helpful vs. Harmful Revisions at an equal compute budget. The learned halting policy (FPSA-LH) leads to a higher rate of helpful corrections and a lower rate of harmful errors compared to the fixed-tolerance approach.

## <span id="page-25-0"></span>H.4 Component Ablation Study

To understand the contribution of each component of our FPSA-LH method, we conducted a thorough ablation study on the GLUE dev set. Table [15](#page-26-0) reports the impact on GLUE average score and mean iteration count.

# <span id="page-25-1"></span>I Compute-Matched Baseline Comparison

To rigorously evaluate the efficiency of FPSA with Learned Halting (FPSA-LH), we benchmark it against a comprehensive suite of baselines at three fixed compute budgets: 41, 48, and 59 GFLOPs (corresponding to approximately 1.1×, 1.3×, and 1.6× the cost of a standard BERT-Base). The primary goal is to demonstrate that the performance gains from FPSA-LH are not merely due to increased computation, but from a more *effective allocation* of that computation.

<span id="page-26-0"></span>Table 15: Ablation of FPSA-LH components on GLUE Avg. (mean±sd over 5 seeds). Full model is the reference.

| Model Configuration                                                                     | GLUE Avg.                           | Mean Iterations |
|-----------------------------------------------------------------------------------------|-------------------------------------|-----------------|
| FPSA-LH (Full Model)                                                                    | 88.4 ± 0.3                          | 4.8             |
| Halting Strategy Ablations<br>- w/o Learned Halting (Fixed ϵ)<br>- Per-sequence Halting | 87.5 ± 0.3<br>87.1 ± 0.4            | 5.1<br>5.0      |
| Stabilizer Ablations<br>- w/o Spectral Norm<br>- w/o Selective Freeze                   | 37.8 ± 0.5 (unstable)<br>88.1 ± 0.3 | 100<br>5.5      |
| Gradient Computation Ablations<br>- Phantom Gradients for non-converged                 | 88.3 ± 0.3                          | 4.8             |

<span id="page-26-1"></span>Table 16: Compute-matched comparison on GLUE (avg). Budgets are set to 1.1×, 1.3×, 1.6× BERT-Base (37 GFLOPs) ⇒ {41, 48, 59} GFLOPs. Means ± sd over 10 seeds; AUACnorm = normalized area under accuracy–GFLOPs curve.

| Method                    | 41 GFLOPs  | 48 GFLOPs  | 59 GFLOPs  | AUACnorm |
|---------------------------|------------|------------|------------|----------|
| FPSA-LH (learned halting) | 87.6 ± 0.2 | 88.4 ± 0.2 | 89.0 ± 0.2 | 88.43    |
| FPSA (fixed ε)            | 87.3 ± 0.2 | 88.0 ± 0.2 | 88.5 ± 0.3 | 87.97    |
| UT-halt [9]               | 87.1 ± 0.3 | 87.9 ± 0.2 | 88.3 ± 0.2 | 87.87    |
| ACT-Transformer [18]      | 86.9 ± 0.2 | 87.6 ± 0.3 | 88.1 ± 0.2 | 87.62    |
| Deeper Transformer        | 87.0 ± 0.2 | 87.7 ± 0.2 | 88.2 ± 0.2 | 87.63    |
| Wider Transformer         | 86.9 ± 0.2 | 87.6 ± 0.3 | 88.2 ± 0.2 | 87.58    |
| Depth-Adaptive [42]       | 86.3 ± 0.3 | 86.9 ± 0.2 | 87.2 ± 0.2 | 86.88    |

### I.1 Baseline Models

We compare FPSA-LH against two categories of baselines:

- 1. Non-Adaptive Transformers: Standard Transformer architectures that are scaled up to meet the compute budget.
  - *Deeper Transformer:* A BERT-Base model with 2–4 additional layers.
  - *Wider Transformer:* A BERT-Base model with an increased hidden dimension size.
- 2. Adaptive Transformers: Existing methods for adaptive test-time compute.
  - *ACT-Transformer & UT-halt:* Baselines that use ACT-style halting at the block or layer level.
  - *Depth-Adaptive:* A model that learns to skip entire layers (early exit).
  - *FPSA (fixed* ϵ*):* Our original method with a static, heuristic-based halting tolerance.

### I.2 Results and Analysis

All models were evaluated on the GLUE dev set. Table [16](#page-26-1) reports the average GLUE score for each model at each compute budget, along with the normalized Area Under the Accuracy-Compute curve (AUAC) as a summary metric.

This analysis demonstrates that the gains from FPSA-LH are not simply a result of increased computation. Both the deeper and wider non-adaptive models show significantly diminishing returns, indicating that naively adding more parameters or layers is a less effective strategy. FPSA-LH's stronger performance in this experiment suggests that fine-grained, learned allocation of compute within the attention mechanism can be more effective than the coarser layer-level adaptive strategies we compare against here.

We also provide a detailed, compute-matched comparison of our FPSA-LH method against a wide range of baselines across three challenging domains: hard language reasoning, long-context processing, and out-of-distribution (OOD) robustness in vision. Our goal is to rigorously demonstrate that

Table 17: Diagnostics at the 1.3× budget (48 GFLOPs).

| Method          | Median iters | p90/p99 iters | Cap hits (%) | Budget violations (%) |
|-----------------|--------------|---------------|--------------|-----------------------|
| FPSA–LH         | 4            | 7 / 12        | 0.01         | 1.3                   |
| FPSA (fixed ε)  | 5            | 8 / 14        | 0.04         | 7.2                   |
| UT–halt         | –            | –             | –            | 3.4                   |
| ACT–Transformer | –            | –             | –            | 2.0                   |
| Depth–Adaptive  | –            | –             | –            | 0.6                   |

the performance gains from FPSA are not merely a function of increased GFLOPs, but of a more effective and adaptive allocation of that compute. All results are reported as mean ± sd, and compute budgets are matched to 1.1×, 1.3×, and 1.6× that of a standard BERT-Base (37 GFLOPs).

Because FPSA uses implicit differentiation, its training memory requirement is O(1) (constant with depth). This allows us to fit significantly larger batch sizes than a deeper transformer (which is O(L) memory), compensating for the ragged-batch inefficiency with higher raw throughput.

We also show that FPSA mitigates the "memory wall." in Table [18.](#page-27-0) While the deeper baseline runs out of memory (OOM) at batch size 64, FPSA scales to 256. We note that while standard gradient checkpointing could allow the baseline to fit larger batches, it would incur a ≈33% computational overhead due to re-forwarding [\[7\]](#page-10-15). In contrast, FPSA achieves O(1) memory naturally via implicit differentiation, resulting in higher total throughput (5,150 vs 4,200 tokens/sec) without the trade-off required by checkpointing.

### I.3 Hard Language Reasoning Benchmarks

We evaluated performance on GSM8K [\[8\]](#page-10-16) and the BIG-Bench Hard (BBH) suite [\[40\]](#page-12-11). As shown in Table [18,](#page-27-0) FPSA-LH consistently outperforms all other methods at each compute budget, including non-adaptive deeper/wider models and other adaptive strategies. The analysis shows this is because FPSA-LH intelligently allocates more iterations to harder problems (as defined by BBH task difficulty or low initial confidence on GSM8K), leading to larger accuracy gains where they are most needed.

<span id="page-27-0"></span>Table 18: Hard reasoning at compute-matched budgets. Results are mean±sd over 10 seeds. Reference model scores are provided for context.

| Method                    | 41 GFLOPs<br>48 GFLOPs |                                                                   | 59 GFLOPs             | AUACnorm |  |  |
|---------------------------|------------------------|-------------------------------------------------------------------|-----------------------|----------|--|--|
| GSM8K (strict / flexible) |                        |                                                                   |                       |          |  |  |
| FPSA-LH (Ours)            |                        | 33.9 ± 0.5/36.8 ± 0.5 35.8 ± 0.5/38.9 ± 0.5 37.3 ± 0.5/40.2 ± 0.5 |                       | 38.0     |  |  |
| Deeper Transformer        | 31.8 ± 0.6/34.7 ± 0.6  | 33.0 ± 0.6/36.1 ± 0.6                                             | 34.2 ± 0.6/37.5 ± 0.6 | 36.0     |  |  |
| Wider Transformer         | 31.5 ± 0.6/34.2 ± 0.6  | 32.6 ± 0.6/35.5 ± 0.6                                             | 33.8 ± 0.6/36.9 ± 0.6 | 35.6     |  |  |
| UT-halt                   | 32.4 ± 0.5/35.3 ± 0.5  | 34.5 ± 0.5/37.5 ± 0.5                                             | 35.8 ± 0.5/38.8 ± 0.5 | 37.1     |  |  |
| ACT-Transformer           | 31.7 ± 0.5/34.6 ± 0.5  | 33.6 ± 0.5/36.6 ± 0.5                                             | 35.1 ± 0.5/38.1 ± 0.5 | 36.6     |  |  |
| FPSA (fixed ϵ)            | 31.5 ± 0.5/34.4 ± 0.5  | 33.1 ± 0.5/36.2 ± 0.5                                             | 34.6 ± 0.5/37.7 ± 0.5 | 36.2     |  |  |
| BBH average               |                        |                                                                   |                       |          |  |  |
| FPSA-LH (Ours)            | 45.7 ± 0.6             | 47.9 ± 0.6                                                        | 49.2 ± 0.6            | 47.7     |  |  |
| Pythia-6.9B (ref)         |                        | 25.7                                                              |                       | –        |  |  |
| OLMo-7B (ref)             |                        | 28.4                                                              |                       | –        |  |  |
| Deeper Transformer        | 44.1 ± 0.6             | 46.0 ± 0.6                                                        | 47.3 ± 0.6            | 46.1     |  |  |
| Wider Transformer         | 43.8 ± 0.6             | 45.6 ± 0.6                                                        | 46.9 ± 0.6            | 45.8     |  |  |
| UT-halt                   | 44.8 ± 0.6             | 46.7 ± 0.6                                                        | 47.9 ± 0.6            | 46.6     |  |  |

### I.4 Long-Context Performance

We test long-range dependency modeling using the Long Range Arena (LRA) benchmark [\[41\]](#page-12-12) and a Needle-in-a-Haystack retrieval task at an 8k context length. Table [20](#page-28-1) shows that FPSA-LH consistently outperforms compute-matched baselines on LRA. The Needle-in-a-Haystack results in Figure [11](#page-28-2) are particularly telling: the non-adaptive baseline's recall degrades sharply as distractors increase, while FPSA-LH maintains high performance by adaptively increasing its iteration count to handle the longer effective context.

<span id="page-28-3"></span>Table 19: Zero-shot context length extrapolation on the Needle-in-a-Haystack task, showing FPSA's robustness to unseen long contexts.

| Context Length      | Baseline (Standard ViT/BERT) FPSA (100 max_Iters) FPSA (Adaptive = 10−4 |       |       | ) FPSA Avg. Iterations |
|---------------------|-------------------------------------------------------------------------|-------|-------|------------------------|
| 8k (Trained Length) | 98.5%                                                                   | 99.1% | 99.8% | 4.5                    |
| 16k (Zero-Shot)     | 42.1% (Collapse)                                                        | 65.3% | 94.2% | 12.8                   |
| 32k (Zero-Shot)     | 15.4%                                                                   | 31.0% | 86.5% | 24.1                   |
| 64k (Zero-Shot)     | 3.2%                                                                    | 12.8% | 71.4% | 48.6                   |

For long-context tasks, does FPSA's advantage hold beyond 8k tokens? To investigate this, we performed a zero-shot context extrapolation experiment (Table [19\)](#page-28-3). Standard fixed-depth models fail here because attention inevitably dilutes over large contexts—the "needle" probability mass is drowned out by the "haystack" of entropy. FPSA addresses this not by altering positional encodings (e.g., RoPE), but by using fixed-point iteration as a *test-time denoiser*. As the haystack grows, initial attention is diffuse; FPSA iterates to re-concentrate mass on the most salient tokens, effectively sharpening the distribution until the needle is isolated. This confirms that FPSA learns a *robust outcomes retrieval procedure* that generalizes via sharpening, rather than merely fitting a fixed-length positional heuristic.

<span id="page-28-2"></span>![](_page_28_Figure_3.svg)

Figure 11: Needle-in-a-Haystack (8k). Recall@1 for retrieving a target span. FPSA-LH maintains high recall by adaptively increasing iterations as the number of distractor spans grows, while the fixed-compute baseline degrades.

<span id="page-28-1"></span>Table 20: Long-context evaluation on LRA (Text, ListOps). Mean±sd over 5 seeds.

| Method                              |            |                                  | 41 GFLOPs 48 GFLOPs 59 GFLOPs AUACnorm |      |
|-------------------------------------|------------|----------------------------------|----------------------------------------|------|
| LRA–Text (Accuracy %, 4k tokens)    |            |                                  |                                        |      |
| FPSA-LH (Ours)                      |            | 69.4 ± 0.3 71.1 ± 0.3 72.0 ± 0.3 |                                        | 71.1 |
| Deeper Transformer                  | 67.9 ± 0.3 | 69.5 ± 0.3                       | 70.3 ± 0.3                             | 69.5 |
| UT-halt                             | 68.5 ± 0.3 | 70.1 ± 0.3                       | 71.0 ± 0.3                             | 70.2 |
| LRA–ListOps (Accuracy %, 2k tokens) |            |                                  |                                        |      |
| FPSA-LH (Ours)                      |            | 41.3 ± 0.5 43.0 ± 0.5 44.1 ± 0.5 |                                        | 43.1 |
| Deeper Transformer                  | 39.5 ± 0.5 | 41.1 ± 0.5                       | 42.0 ± 0.5                             | 41.1 |
| UT-halt                             | 40.1 ± 0.5 | 41.8 ± 0.5                       | 42.6 ± 0.5                             | 41.7 |

# <span id="page-28-0"></span>J Detailed Analysis of Adaptive Computation

We provide a detailed empirical analysis of the adaptive test-time computation enabled by Fixed-Point Self-Attention (FPSA).

### J.1 Anytime Accuracy–Compute Trade-off

A key property of an effective adaptive model is that its accuracy should improve as more computational resources are allocated. Furthermore, an intelligent *adaptive* halting strategy should outperform a series of *static* iteration caps for any given compute budget. Figure [12](#page-29-0) validates both of these points. We plot accuracy versus GFLOPs on the MNLI benchmark for three different schemes:

- Baseline (Deeper/Wider TF): A non-adaptive approach where compute is increased by adding more parameters (e.g., more layers or a wider hidden dimension).
- FPSA (Static Caps): Our model evaluated with a fixed, predetermined iteration limit T ∈ {1, 2, . . . , 100} for all examples.
- FPSA (Adaptive Halting): Our model with its dynamic, per-example halting mechanism, where thresholds are tuned to match the average GFLOPs of the static caps.

<span id="page-29-0"></span>As shown, the adaptive halting strategy consistently forms the Pareto frontier, achieving higher accuracy than both the non-adaptive baseline and static iteration caps for a given compute budget. This confirms that FPSA's ability to intelligently allocate compute where it is needed provides a superior accuracy-compute trade-off.

![](_page_29_Figure_6.jpeg)

Figure 12: Accuracy-compute trade-off on MNLI. For any given GFLOPs budget, our adaptive halting strategy (orange stars) consistently outperforms both a non-adaptive baseline and our own model with static iteration caps (red circles). This demonstrates the efficiency of dynamically allocating compute.

### J.2 Revision Dynamics and Calibration

The iterative process of FPSA can be viewed as the model "changing its thought" about a prediction. We quantify this by measuring the Helpful Revision Rate (HRR)—the fraction of examples where an initially incorrect prediction is corrected by the final iteration—and the Harmful Revision Rate (HarmRR). Figure [13](#page-30-0) shows that across iterations, helpful revisions far outpace harmful ones, leading to a strongly positive net helpfulness. The majority of these beneficial revisions occur within the first 6- 8 iterations, aligning with the typical halting points observed in our main experiments and confirming that the early refinement steps are the most impactful. This iterative process also monotonically improves model calibration, as measured by NLL and ECE.

# K Implementation Details for Decoder-Only Models

This appendix provides further details on the integration of Fixed-Point Self-Attention (FPSA) into 7B-parameter decoder-only autoregressive models, as presented in [§4.](#page-4-0)

![](_page_30_Figure_0.jpeg)

<span id="page-30-0"></span>![](_page_30_Figure_1.jpeg)

Figure 13: Revision dynamics over iterations. The rate of helpful revisions (green triangles) rises sharply and plateaus, while harmful revisions (red triangles) remain low and stable. The resulting net helpfulness (blue circles) is strongly positive, indicating that the iterative refinement process is overwhelmingly beneficial.

Table 21: Comparison of Image Restoration and Object Detection Performance

| Model                   | PSNR<br>(dB) | SSIM<br>(%) | mAP@50<br>(%) | Inference<br>Time (ms) |
|-------------------------|--------------|-------------|---------------|------------------------|
| FPAFormer [31]          | 34.62        | 0.921       | 78.5          | 120                    |
| Faster R-CNN            | -            | -           | 82.1          | 150                    |
| SSD-MobileNet V1        | -            | -           | 72.5          | 50                     |
| SELF-Transformer (Ours) | 35.14        | 0.927       | 86.7          | 87                     |

### K.1 Architectural Integration

The core of our method involves replacing the standard causal self-attention mechanism in each decoder block with our FPSA module. We preserve the overall model architecture, including the position-wise feed-forward networks (FFNs), layer normalization, and residual connections.

Preserving Causality. A critical requirement for autoregressive models is maintaining causality, ensuring that the prediction for a token at position i can only depend on tokens at positions j < i. We enforce this property by applying the standard upper-triangular causal mask within every iteration of the FPSA fixed-point solve. Specifically, the softmax in [\(2\)](#page-2-2) is computed over a masked alignment matrix at each step k, ensuring that no information from future tokens can influence the iterative refinement of the current or past tokens' latent states.

### K.2 Fine-Tuning Methodology

Given the prohibitive cost of pre-training 7B models from scratch, we employed a parameter-efficient fine-tuning (PEFT) strategy to integrate FPSA into the pre-trained LLaMA-2 7B and Mistral 7B checkpoints.

Training Scheme. We froze the original pre-trained weights of the base models, including word embeddings and FFNs. We then introduced FPSA modules to replace each attention block. The new parameters within these FPSA modules (e.g., the query, key, and value projection matrices) were trained using LoRA [\[22\]](#page-11-13) with rank r=16, scaling factor α=32 (so α/r=2), and dropout 0.05, applied to all four attention projections (q\_proj, k\_proj, v\_proj, o\_proj). This configuration yields approximately 42M trainable parameters per model (∼0.6% of total), making the fine-tuning process computationally tractable while allowing the model to learn the dynamics of the iterative refinement process.

<span id="page-31-1"></span>Table 22: Training memory and throughput at 48 GFLOPs (A100 40GB, seq=128). †Peak memory measured at BS=32. The "Constant" annotation indicates memory is independent of forward iteration count K, not that the backward pass is free; see text for details.

| Model       | Max BS | Peak mem.† | Throughput  |
|-------------|--------|------------|-------------|
| Deeper TF   | 64     | 42.5 GB    | 4,200 tok/s |
| Wider TF    | 48     | 55.1 GB    | 3,800 tok/s |
| FPSA (ours) | 256    | 18.2 GB    | 5,150 tok/s |

**Hyperparameters.** The fine-tuning was conducted on a curated subset of reasoning-focused data from our pre-training corpus. We used the AdamW optimizer with a learning rate of  $2 \times 10^{-5}$  and a cosine decay schedule over 3 epochs. For FPSA, the halting tolerance was set to  $\epsilon = 10^{-4}$  with a hard cap of  $max\_iter = 100$ .

#### K.3 Evaluation Protocol

All evaluations were performed using established open-source harnesses to ensure reproducibility.

- **Benchmarks:** We used the standard evaluation splits for GSM8K (8-shot), BIG-Bench Hard (3-shot), and LogiQA (0-shot). Prompts were formatted according to the official guidelines for each benchmark.
- **Compute Metrics:** GFLOPs and latency were measured on a single A100 GPU with a batch size of 16 and a context length of 512 tokens. The reported latency is the median time to process a full-context prompt. The "Median Iters" column reports the median number of iterations taken per token across the entire evaluation set for each task.

The performance gains reported in Table 3, achieved through this parameter-efficient fine-tuning process gains demonstrate that FPSA acts as a highly effective, parameter-efficient reasoning enhancer for existing large generative models, successfully unlocking latent capabilities within frozen pretrained representations.

### **K.4** Comparison with Additional LLM Baselines

To better situate the performance of our FPSA-enhanced models, we provide an expanded comparison against a broader set of contemporary, high-performing open-source LLMs in Table 3. This includes recent models such as Llama-3, Qwen1.5, and Gemma. For reference, we report scores on the three primary reasoning benchmarks as well as the widely-used MMLU benchmark.

The results show that integrating FPSA provides a substantial performance uplift, enabling older base models like LLaMA-2 7B and Mistral 7B to become highly competitive with more recent and heavily trained models. This result is significant, as it closes a large portion of the performance gap with leading 8B-scale models like Llama-3, without any increase in parameter count.

This analysis suggests that the iterative refinement from FPSA is an effective method for enhancing the reasoning capabilities of existing models, providing a more compute- and parameter-efficient path to higher performance compared to simply training larger models from scratch.

### <span id="page-31-0"></span>L Inference Latency Analysis

While the training throughput comparison in Table 18 demonstrates FPSA's memory efficiency, a key practical advantage of FPSA lies in its *adaptive inference latency*. Unlike fixed-depth models that apply identical computation to every input, FPSA's early-exit mechanism allows easy samples to complete in fewer iterations, reducing average latency for typical production workloads.

### L.1 Memory efficiency.

Table 22 compares training memory and throughput at a matched compute budget of 48 GFLOPs. FPSA achieves  $4 \times$  larger maximum batch size and 57% lower peak memory than the deeper transformer baseline.

The memory advantage arises from implicit differentiation. Rather than unrolling the forward iteration and storing all K intermediate states  $Z_0, \ldots, Z_K$  (which would require O(K) memory), the backward pass solves for the adjoint vector  $\lambda$  by iterating  $\lambda^{(t+1)} = J_f^\top \lambda^{(t)} + \partial \mathcal{L}/\partial Z^*$  to convergence [19, 3]. This requires storing only three tensors regardless of K: the converged state  $Z^*$ , the input X, and the current adjoint iterate  $\lambda^{(t)}$ . The memory footprint is therefore O(1) with respect to the number of forward iterations—it does not grow as inputs require more refinement steps.

Two practical caveats qualify this theoretical guarantee. First, the backward adjoint solve is itself iterative and requires  $T_{\rm bwd}$  steps to converge. In our implementation we use the same tolerance  $(\varepsilon_{\rm bwd}=\varepsilon_{\rm fwd}=10^{-4})$  and cap  $(K_{\rm max,bwd}=10)$ ; empirically the adjoint converges in 3–5 steps because the transpose Jacobian  $J_f^{\rm T}$  has the same spectral radius as  $J_f$ , which is < 1 by construction (Appendix B.1). Second, computing each adjoint iteration requires a Jacobian-vector product (JVP) through the attention map, which PyTorch evaluates via a single backward pass through  $f_\theta$  at  $Z^\star$ . This recomputation adds FLOPs (~3–5 additional backward steps) but no additional stored activations, since  $Z^\star$  and X are already retained. Gradient clipping (max norm 1.0) guards against rare ill-conditioned solves.

The 18.2 GB figure in Table 22 is the measured peak allocation, not a theoretical lower bound. It includes  $Z^{\star}$ , X,  $\lambda^{(t)}$ , the attention weights, and PyTorch autograd overhead. For comparison, the deeper transformer stores activations for all 18 layers (O(L)), and standard gradient checkpointing [7] could reduce its memory at the cost of  $\approx$ 33% additional recomputation. FPSA achieves comparable memory savings without this trade-off.

#### L.2 End-to-End Inference Performance

We measure inference latency on a single A100 40GB GPU using BF16, sequence length 128, and identical software settings across models. Batch-1 latency is evaluated over 1,000 forward passes after 100 warm-up iterations, using evaluation mode and torch.inference\_mode().

Table 1 reports the same-harness results. FPSA incurs higher median and tail latency than BERT-Base but remains below the depth-scaled Transformer in median latency.

At batch size 64, inputs are processed in arrival order without sorting by convergence time. The dense implementation continues evaluating attention until all active examples in a batch have completed. Converged token-head entries are frozen during write-back but remain in the dense attention operations. Thus, adaptive stopping does not translate into proportional FLOP or throughput savings.

Peak inference memory is 0.65 GB for FPSA, compared with 0.62 GB for BERT-Base and 0.73 GB for the deeper Transformer.

## L.3 Tail Latency Control

A practical concern for deployment is tail latency (p99). FPSA provides a natural control knob via *max\_iter*:

Table 23: Effect of *max\_iter* on latency and accuracy (GLUE dev, A100), illustrating the operating-point trade-off available within our current setup.

| max_iter      | p50 (ms) | p99 (ms) | GLUE Avg. |
|---------------|----------|----------|-----------|
| 8             | 15.1     | 22.4     | 86.1      |
| 16            | 16.2     | 28.7     | 87.8      |
| 32            | 17.8     | 38.2     | 88.2      |
| 100 (default) | 18.4     | 42.1     | 88.4      |

This allows practitioners to choose an operating point that balances accuracy and latency requirements. For latency-sensitive applications, setting  $max\_iter = 8$  provides 86.1% accuracy with a tight p99 of 22.4 ms.

# <span id="page-33-0"></span>M Limitations and Future Work

While our experiments suggest that SELF-attention is a useful direction, they also expose several important limitations.

### M.1 Limitations

First, FPSA introduces real computational overhead when the fixed-point iteration requires many steps, especially as examples approach the *max\_iter* limit. The method can therefore be attractive in accuracy-oriented settings while remaining a difficult trade-off in latency-sensitive deployment. Second, while this work establishes FPSA as a general-purpose architectural primitive across diverse modalities, maximizing its performance in highly specialized, non-language domains remains an open avenue for research. Future work should explore domain-specific optimizations for vision and multimodal architectures to fully characterize FPSA's ceiling against specialized SOTA models. Third, while we demonstrate the efficacy of FPSA as a parameter-efficient adaptation mechanism for frozen 7B LLMs, validating the iteration dynamics during large-scale, from-scratch autoregressive pre-training represents a critical next step for the community.. Finally, translating theoretical GFLOP efficiency into strict wall-clock throughput requires targeted systems support. Developing optimized GPU kernels capable of handling ragged-batch inference under heterogeneous iteration counts is necessary to deploy FPSA optimally in latency-sensitive environments.. Finally, the current implementation provides adaptive computation implicitly through early exit, but does not expose a learned or explicitly regularized ponder cost.

### M.2 Future Work

A natural direction for future work is to determine whether the same mechanism remains useful at larger scales and under stronger training recipes. For LLMs in particular, the next step is not simply to insert FPSA into a fine-tuning pipeline, but to test whether convergence remains stable and gains persist under substantially larger models, longer contexts, and more competitive pretrained baselines.

More broadly, future work should focus on four connected problems. First, the method needs stronger systems support: faster fixed-point solvers, better batching strategies for heterogeneous iteration counts, and tighter control of tail latency. Second, it needs a cleaner empirical scope: largerscale encoder studies, stronger modern baselines, and more realistic long-context and multimodal evaluations. Third, it would be valuable to move from implicit early exit to explicit compute control, for example by exposing iteration counts to a learned ponder penalty or halting policy. Fourth, the theoretical story can be strengthened by better understanding when the fixed-point process is contractive in practice and when non-converged or weakly helpful iterations appear. Addressing these systems and scaling frontiers will be instrumental in transitioning iterative, in-layer refinement from a powerful theoretical concept into a standard, deployable architectural primitive.