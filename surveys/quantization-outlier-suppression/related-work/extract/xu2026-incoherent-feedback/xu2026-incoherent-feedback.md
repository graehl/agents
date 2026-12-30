**Source:** *Incoherent Feedback: Eliminating Massive Activations at Softmax Boundaries* — [PDF](https://arxiv.org/pdf/2612.31016) · [arXiv](https://arxiv.org/abs/2612.31016)

# Incoherent Feedback: Eliminating Massive Activations at Softmax Boundaries

### Peng Xu <sup>1</sup> Jiacheng Sun <sup>1</sup>

# Abstract

Muon preserves rotational symmetry across Transformer trunk weights, yet deep residual layers still concentrate activation energy onto one coordinate. Tracing these massive activations reveals a boundary mismatch where per-token normalization leaves a nonzero cross-token mean entering the LM head on AdamW. Calibrating skewed token frequencies under softmax loss drives a rank-1 common-mode gradient along this shared mean. Coordinate-wise AdamW concentrates this gradient onto individual axes faster than biases absorb and feeds spikes into deep layers. Because vocabulary calibration relies on this shared mean, zeroing it degrades language modeling. We instead introduce HadaSmooth, a fixed Hadamard rotation before the output head that extends symmetrically to tied embeddings, scatters return gradients uniformly across residual axes, and folds offline into weights. Up to 9B MoE pretraining, HadaSmooth cuts latelayer channel concentration by 54× and lifts low-bit quantized accuracy by up to 8.5 pp at zero inference cost. Pointwise shift invariance further explains why unrotated causal attention keys self-cancel common-mode gradients unlike rotary projections or Sigmoid routers, and yields foldable mean centering that eliminates Softmax MoE dead experts. We release code, evaluation scripts, and pretrained checkpoints at [https://github.com/BellXP/](https://github.com/BellXP/IncoherentFeedback) [IncoherentFeedback](https://github.com/BellXP/IncoherentFeedback).

# 1. Introduction

Deep layers of pretrained Transformer language models routinely develop *massive activations*, where one coordinate exceeds all others across nearly every token [\(Guo et al.,](#page-9-0) [2024;](#page-9-0) [Macocco et al., 2025;](#page-9-1) [Park et al., 2025;](#page-9-2) [Chen et al.,](#page-8-0) [2026;](#page-8-0) [McClendon et al., 2026\)](#page-9-3). These spikes widen dy-

*Preprint. December 29, 2026.*

namic range and degrade integer post-training quantization (PTQ). Muon [\(Jordan et al., 2024;](#page-9-4) [Liu et al., 2025a\)](#page-9-5) suppresses trunk coordinate outliers [\(Park et al., 2025\)](#page-9-2), yet linear projections before softmax gates remain on AdamW and read nonzero-mean activations µ = Et[ht]. In a 9B Mixture-of-Experts (MoE) model using Muon throughout the trunk, layers 17–24 still collapse onto one channel absorbing half of the final RMSNorm input energy.

Tracing these massive activations to the language-model (LM) head reveals a common-mode feedback loop. Pertoken RMSNorm and LayerNorm leave a nonzero crosstoken mean µ = Et[ht] ̸= 0 entering the LM head on AdamW. For any linear projection z<sup>t</sup> = W h<sup>t</sup> +b with logit gradient δ<sup>t</sup> = ∂Lt/∂zt, the weight gradient splits into a rank-1 common-mode gradient Gcm = ¯δ µ<sup>⊤</sup> and a covariance gradient Gcov = Covt(δt, ht). Calibrating skewed token frequencies under softmax cross-entropy keeps ¯δ nonzero, while coordinate-wise AdamW concentrates this gradient onto individual axes faster than scalar biases absorb (∥µ∥<sup>1</sup> : 1). Together with RMSNorm gain γ, shared head and residual coordinates send aligned return gradients into late layers. Frozen-Head controls confirm that a trained LM head alone rebuilds this exact coordinate atop a random trunk, whereas a random head stays flat.

Because vocabulary calibration relies on W µ, zeroing Gcm at the LM head degrades language modeling and quantization. We instead introduce HadaSmooth, a fixed Hadamard rotation before the LM head extended to tied embeddings via Dual-Hadamard [\(Press & Wolf, 2017\)](#page-9-6). It scatters return gradients uniformly across residual coordinates during training and folds offline into deployed weights at zero inference cost. Compared with trunk orthogonalization [\(Park et al., 2025\)](#page-9-2) and gradient sinks [\(Chen](#page-8-0) [et al., 2026\)](#page-8-0), HadaSmooth preserves standard optimizers and losses; unlike post-hoc rotations [\(Ashkboos et al.,](#page-8-1) [2024;](#page-8-1) [Liu et al., 2025b\)](#page-9-7), it adds zero runtime operators. On 9B MoE pretraining, folded HadaSmooth cuts top-1 energy in deep layers by 54×, lifts low-bit quantized accuracy across eight tasks by up to 8.5 pp at zero runtime cost, and compounds with post-training activation quantization.

As summarized in Figure [1,](#page-1-0) extrapolating via pointwise shift invariance organizes other pre-softmax and gating boundaries. In causal attention, triangular key sums self-

<sup>1</sup>Huawei Foundation Model Department. Correspondence to: Jiacheng Sun <sunjiacheng1@huawei.com>.

<span id="page-1-0"></span>![](_page_1_Figure_1.webp)

Figure 1. Pre-softmax common-mode gradients drive LM-head massive activations and govern boundary decoupling. (a) A Muon trunk feeds  $h_t = \mu + \tilde{h}_t$  into the LM head. Its rank-1  $G_{\rm cm} = \bar{\delta} \, \mu^{\top}$  updates outpace biases by  $\|\mu\|_1 : 1$  and align late-layer return gradients. HadaSmooth rotates head coordinates via H, scatters gradients via  $H^{\top}$ , extends to tied embeddings, and folds offline into  $W_{\rm deploy} \leftarrow WH$ . (b) By pointwise shift invariance, EMA centering clears  $G_{\rm cm}$  and folds into  $b_{\rm fold} \leftarrow -W_r \hat{\mu}_{\rm corr}$  on Softmax MoE routers. It collapses Sigmoid+ALF routers and is unneeded on self-canceling unrotated keys  $(W_K^{\rm NoPE}, W_{UK})$ , unlike rotary RoPE paths.

cancel  $G_{\rm cm}$  on unrotated NoPE keys, whereas rotary RoPE queries and keys retain nonzero  $G_{\rm cm}$  and cannot fold a static bias. On those rotary paths, QK-Norm (Dehghani et al., 2023; Wortsman et al., 2024) and QK-Clip (Kimi Team, 2025) bound bilinear score growth without removing  $G_{\rm cm}$ . In MoE routing, shift invariance yields dynamic-warmup EMA centering that folds into a static Softmax bias, eliminates dead experts, and predicts Sigmoid+ALF (Wang et al., 2024; DeepSeek-AI, 2024b) collapse.

Our contributions are threefold:

- Pre-softmax common-mode mechanism of massive activations (§2.1, §2.2, §4.1). We derive the common-mode gradient identity and AdamW step asymmetry, and isolate head sufficiency, priors, and RMSNorm gain across Frozen-Head and dense controls.
- Zero-overhead massive-activation elimination and low-bit deployment (§3.1, §4.2, §4.3). We introduce HadaSmooth and Dual-Hadamard, which fold into deployed weights to eliminate late-layer spikes and preserve quantized accuracy on 9B MoE pretraining.
- Extrapolation across Softmax and gating boundaries (§2.3, §3.2, §5). Pointwise shift invariance proves that unrotated causal keys cancel the shared gradient, yields foldable EMA centering for Softmax MoE routers, and predicts Sigmoid+ALF collapse.

# 2. Common-Mode Gradients and Shift Invariance

We analyze any linear projection  $z_t = Wh_t + b$  with  $W \in \mathbb{R}^{M \times d}$  and optional bias  $b \in \mathbb{R}^M$ , reading  $h_t \in \mathbb{R}^d$  with mean  $\mu = \mathbb{E}_t[h_t]$  and logit gradient  $\delta_t = \partial L_t/\partial z_t$  of

mean  $\bar{\delta} = \mathbb{E}_t[\delta_t]$ . In pre-RMSNorm and LayerNorm Transformers,  $h_t$  is already normalized per token, yet  $\mu \neq \mathbf{0}$  because RMSNorm skips centering and LayerNorm centers only within each token vector. On a finite batch  $\mathcal{B}$ , write  $\hat{\mu}$ ,  $\hat{\delta}^{(\mathcal{B})}$ , and  $u = \hat{\mu}/\|\hat{\mu}\|_2$ .

#### <span id="page-1-1"></span>2.1. Common-Mode Row-Gradient Identity

<span id="page-1-3"></span>**Proposition 1** (Common-Mode Gradient Identity and Step–Size Asymmetry). Let  $z_t = Wh_t + b \in \mathbb{R}^M$  be a linear boundary projection over tokens t with  $\mu = \mathbb{E}_t[h_t]$ ,  $\tilde{h}_t = h_t - \mu$ , and  $\bar{\delta} = \mathbb{E}_t[\delta_t]$ . Then:

(i) **Exact decomposition:** Both in population and on every finite batch  $\mathcal{B}$ , with or without b,

<span id="page-1-2"></span>
$$G := \mathbb{E}_{t}[\delta_{t}h_{t}^{\top}] = \underbrace{\bar{\delta}}_{G_{cm}} \underbrace{\mu^{\top}}_{G_{cov}} + \underbrace{\operatorname{Cov}_{t}(\delta_{t}, h_{t})}_{G_{cov}},$$

$$\bar{g} := \mathbb{E}_{t}[\partial L_{t}/\partial h_{t}] = W^{\top}\bar{\delta}, \quad \nabla_{b}L = \bar{\delta}.$$

$$For \ any \ Q \in O(d), \quad \|Q\mu\|_{2} = \|\mu\|_{2} \ and \quad \|G_{cm}Q^{\top}\|_{F} = \|G_{cm}\|_{F}.$$

$$(1)$$

- (ii) Prior persistence: For softmax output probabilities  $p_t = \operatorname{softmax}(Wh_t + \log \pi)$  with fixed prior  $\pi \in \Delta^{V-1}$  and  $Z_t = \sum_k \pi_k e^{\tilde{c}_{t,k}}$  for  $\tilde{c}_t = W\tilde{h}_t$ , strict convexity of  $\log \sum_k \pi_k e^{z_{t,k}}$  stops  $w_j^{\mathsf{T}} \mu \equiv 0$  from calibrating  $\mathbb{E}_t[p_{t,j}] = f_j$  when  $\mathbb{E}_t[Z_t^{-1}e^{\tilde{c}_{t,j}}]$  varies across j or  $\pi_j > f_j = 0$ . Finite batches keep  $\hat{\delta}^{(\mathcal{B})} \neq \mathbf{0}$  even at  $b = \log \pi$ .
- (iii) AdamW step-size asymmetry: For a pure commonmode step  $G = G_{cm}$  and  $\nabla_b L = \bar{\delta}$  from zero weights and moments as  $\varepsilon \to 0^+$  with zero intercept decay, Adam moves  $\Delta w_j = -\eta \operatorname{sign}(\bar{\delta}_j) \operatorname{sign}(\mu)$  and  $\Delta b_j = -\eta \operatorname{sign}(\bar{\delta}_j)$  with  $\bar{\delta}_j \neq 0$ . Their logit shifts

obey

$$|\Delta(w_j^{\top}\mu)| = \eta \|\mu\|_1$$
 vs.  $|\Delta b_j| = \eta$ , (2) an exact  $\|\mu\|_1 : 1$  ratio that scales as  $\Theta(\sqrt{d}) \|\mu\|_2$  for dense  $\mu$ .

Proofs appear in Appendix A.1. Because  $\langle G_{\rm cm}, G_{\rm cov} \rangle_F$  need not vanish, we measure dominance via  $\|G_{\rm cm}\|_F^2/\|G\|_F^2$  and  $r_{\sigma_1}(G) = \sigma_1^2(G)/\|G\|_F^2$ . Part (i) shows orthogonal input rotations preserve  $\|\mu\|_2$ , leaving router  $G_{\rm cm}$  intact. Parts (ii)–(iii) explain why priors (Menon et al., 2021) and biases fail to stop spikes or skew; scalar biases need  $\Omega(\Delta b/\eta) > 10^4$  steps across Zipfian priors. At the LM head, this  $\|\mu\|_1:1$  asymmetry locks rare-token mean projections  $w_j^{\top}\mu$  before biases calibrate  $\log \pi$ ; at Softmax routers, it skews load without altering the objective.

#### <span id="page-2-0"></span>2.2. The LM-Head Feedback Loop

At the LM head, where M=V and  $\delta_{t,j}=p_{t,j}-\mathbf{1}[y_t=j]$ , Eq. (1) drives a late-layer spike even when Muon preserves rotational symmetry across trunk weights. Instead of inflating individual token norms, shared updates build a persistent offset across tokens measured by the mean-vector energy fraction,

$$MVF = \frac{\|\mathbb{E}_t[x_t]\|_2^2}{\mathbb{E}_t[\|x_t\|_2^2]},$$
 (3)

with axis collapse measured by coordinate concentration  $\mu_1 := \max_c \mu_c^2 / \|\mu\|_2^2$ . Three physical stages convert  $G_{\rm cm} = \bar{\delta} \, \mu^{\rm T}$  into one dominant residual coordinate.

Weak covariance damping along u. We measure opposing sensitivity along a unit direction  $d \in \mathbb{R}^d$  by normalized covariance damping,  $\|\operatorname{Cov}_t(p_t, h_t^\top d)\|_2 / \operatorname{rms}(h_t^\top d)$ . Along orthogonal directions  $v \perp u$  with  $u = \mu/\|\mu\|_2$ ,  $h_t^\top v$  has zero mean, so root-mean-square magnitude equals standard deviation and  $G_{\operatorname{cov}}$  opposes drift. Along u,  $\operatorname{rms}(h_t^\top u) = (\|\mu\|_2^2 + \operatorname{Var}_t(h_t^\top u))^{1/2}$  is dominated by  $\|\mu\|_2$ ; low relative variance along u weakens covariance damping per unit energy so  $G_{\operatorname{cm}}$  dominates  $G_{\operatorname{cov}}$ .

Coordinate symmetry breaking and RMSNorm gain  $\gamma$ . Coordinate-wise AdamW breaks O(d) symmetry and drives rare rows toward  $\varepsilon$ , forcing large amplitudes for negative logits. Trainable final RMSNorm gain  $\gamma$  amplifies spikes twice: suppressing  $\gamma_{c^*}$  inflates the pre-norm spike, while median  $\gamma>1$  boosts input energy.

**Head–residual coordinate alignment.** Because the final RMSNorm is diagonal, the LM head and residual stream share one coordinate basis. Once head rows concentrate onto an axis, return gradients  $W^{\top}\delta_t$  inject coherent updates along that same axis into late residual layers. Even when Muon keeps trunk updates isotropic across layers, these aligned return gradients recreate a dominant coordinate in late residual layers. Disrupting any stage weakens the spike, yet only basis decoupling preserves vocabulary calibration under standard AdamW (Appendix Table 8).

# <span id="page-2-1"></span>2.3. Extrapolating Across Softmax and Gating Boundaries

We characterize how pointwise shift invariance governs  $G_{\rm cm}$  across pre-softmax and gating boundaries.

<span id="page-2-2"></span>**Proposition 2** (Pointwise Shift-Invariance Criterion). Let  $f: U \to \mathbb{R}^K$  be differentiable on an open shift-invariant domain  $U \subseteq \mathbb{R}^M$ , applied to  $z_t = Wh_t$  with  $\delta_t = \partial \mathcal{L}(f(z_t), y_t)/\partial z_t$ . Then:

- (i) Criterion:  $f(z+c\mathbf{1}_M)=f(z)$  for all  $z\in U$  and  $c\in\mathbb{R}$  iff  $(Df(z))\mathbf{1}_M\equiv\mathbf{0}$ , i.e.,  $\mathbf{1}_M^\top\delta_t\equiv 0$  for all smooth  $\mathcal{L}$ . Thus  $\mathbf{1}_M^\top G=\mathbf{1}_M^\top G_{cm}=\mathbf{0}^\top$ . The 1D across-row mean  $\bar{w}^\top\mu$  with  $\bar{w}=\frac{1}{M}W^\top\mathbf{1}_M$  drops out of Softmax outputs. Input centering  $z_t'=W(h_t-\mu)$  eliminates  $G_{cm}$  by zeroing all M mean logits  $\mathbb{E}_t[z_t']=\mathbf{0}$ , including the M-1 differential intercepts  $(w_i-\bar{w})^\top\mu$ . It suits balanced Softmax routers and folds linearly into a static bias, whereas Zipfian LM heads keep  $(w_i-\bar{w})^\top\mu\neq 0$  and use LM-head basis rotation.
- (ii) Shift-invariant cases: Full Softmax heads and Top-K Softmax routers obey  $\mathbf{1}^{\top}\delta_{t}\equiv0$  away from selection ties, with or without Switch auxiliary loss. In causal attention with scores  $z_{t,s}=d_{h}^{-1/2}q_{t}^{\top}k_{s}$ , gradients  $\gamma_{t,s}=\partial L/\partial z_{t,s}$ , and unrotated linear keys  $k_{s}=W_{K}^{NoPE}h_{s}$ , per-query invariance  $\sum_{s=1}^{t}\gamma_{t,s}\equiv0$ exchanges across the causal triangle:

$$\sum_{s=1}^{T} \frac{\partial L}{\partial k_s} = d_h^{-1/2} \sum_{t=1}^{T} q_t \left( \sum_{s=1}^{t} \gamma_{t,s} \right) \equiv \mathbf{0}$$

$$\implies G_{cm}(W_K^{NoPE}) \equiv \mathbf{0},$$
(4)

covering  $W_K^{NoPE}$  and Multi-head Latent Attention (MLA) (DeepSeek-AI, 2024a) unrotated latent-to-key weights  $W_{UK}$ . Rotary position embeddings (RoPE; Su et al., 2024) rotate keys as  $k_s = R_s u_s$ , leaving  $\sum_{s=1}^t \gamma_{t,s} R_s^{\top} \neq \mathbf{0}$  and retaining nonzero  $G_{cm}$  on  $W_K^{RoPE}$  and MLA rotary keys  $W_{KR}$ .

(iii) Sigmoid+ALF router: Put  $s_{t,e} = \sigma(z_{t,e})$ ,  $S_t = \sum_{j \in \mathcal{T}_t} s_{t,j}$ , and normalized Top-K weights  $g_{t,e} = \gamma_{scale} \, s_{t,e}/S_t$ . Auxiliary-loss-free load balancing (ALF) applies its dynamic bias post-sigmoid for selection only. Uncentered sparse routing operates at a negative mean logit  $\bar{w}^{\top}\mu < 0$  in the sparse low-logit tail  $\sigma(z) \approx e^z$ . Away from ties, degree-0 Euler homogeneity gives  $\sum_{e \in \mathcal{T}_t} s_{t,e}(\partial L_{main,t}/\partial s_{t,e}) = 0$ ; substituting  $\sigma'(z) = s(1-s)$  yields

$$\mathbf{1}_{E}^{\top} \delta_{t}^{\textit{main}} = \sum_{e \in \mathcal{T}_{t}} s_{t,e} (1 - s_{t,e}) \frac{\partial L_{\textit{main},t}}{\partial s_{t,e}}$$

$$= -\sum_{e \in \mathcal{T}_{t}} s_{t,e}^{2} \frac{\partial L_{\textit{main},t}}{\partial s_{t,e}} > 0$$
(5)

whenever higher-scoring selected experts reduce loss vs. the Top-K mean. Without a pre-sigmoid offset, centering pins  $\mathbb{E}_t[z_t] \approx \mathbf{0}$  near  $\sigma(0) = 0.5$  and drives rows along  $-\mu$  via  $\mu - \hat{\mu}$ .

<span id="page-3-2"></span>Table 1. Common-mode gradient behavior across linear boundary projections reading nonzero-mean activations  $\mu = \mathbb{E}_t[h_t] \neq \mathbf{0}$ . Pointwise shift invariance and downstream mean-offset demand determine whether the common-mode gradient  $G_{\rm cm} = \bar{\delta} \, \mu^{\top}$  self-cancels, admits zero-overhead offline folding via basis rotation or input mean centering, or remains bilinearly coupled across token pairs.

| Boundary Projection                 | Mean-Induced Logit Shift                                                                       | Gradient Cancellation        | Mean-Offset Demand             | Zero-Overhead Foldable Decoupling         |
|-------------------------------------|------------------------------------------------------------------------------------------------|------------------------------|--------------------------------|-------------------------------------------|
| Vocabulary Head, $z_t = W h_t$      | Shared vector across classes Shared vector across experts Shared shift on elementwise $\sigma$ | No; $G_{\rm cm} \neq 0$      | Required; skewed priors        | Basis rotation: HadaSmooth, Dual-Hadamard |
| Softmax Router, $z_t = W_r h_t$     |                                                                                                | No; $G_{\rm cm} \neq 0$      | Unneeded; symmetric experts    | Input centering: dynamic-warmup EMA       |
| Sigmoid+ALF Router, $z_t = W_r h_t$ |                                                                                                | No; $G_{\rm cm} \neq 0$      | Required; negative mean logit  | Not applicable; centering collapses rows  |
| Attention: Unrotated Key            | Uniform shift across $s \le t$                                                                 | Exact; $G_{\rm cm} \equiv 0$ | Cancels in causal Softmax      | None needed; self-canceling               |
| Attention: Rotary Key & Query       | Bilinear term varying in $(t, s)$                                                              | No; $G_{\rm cm} \neq 0$      | Coupled bilinearly in $(t, s)$ | No static bias fold; QK-Norm / QK-Clip    |

Table 1 synthesizes Proposition 2 across vocabulary, routing, and causal attention boundaries. Unrotated causal keys self-cancel  $G_{\rm cm}$  identically, whereas rotary keys and queries retain nonzero  $G_{\rm cm}$  because subtracting  $\hat{\mu}$  creates a bilinear cross term  $-d_h^{-1/2}q_t^{\top}R_sW_K\hat{\mu}$  that cannot fold into a static bias. Muon prevents coordinate alignment on  $W_Q$  and  $W_K$  yet leaves bilinear score scale  $q_t^{\top}k_s/\sqrt{d_h}$  unbounded, requiring QK-Norm (Dehghani et al., 2023; Wortsman et al., 2024) or QK-Clip (Kimi Team, 2025). Routing tests appear in §5, and FP64 attention probes appear in Appendix Table 20.

#### 3. Offline-Foldable Boundary Decoupling

We eliminate massive activations at the LM head via basis rotation and extrapolate decoupling to Softmax MoE routers via input centering. Both fixed transforms fold offline into deployed weights and biases.

# <span id="page-3-0"></span>3.1. Eliminating Massive Activations: HadaSmooth and Dual-Hadamard

Removing  $G_{\rm cm}$  directly harms calibration and quantization. As a diagnostic control, we define **Stop-Grad Mean** by replacing the LM-head logits with

<span id="page-3-5"></span>
$$z_t = W(h_t - \operatorname{sg}(\hat{\mu})) + \operatorname{sg}(W\hat{\mu}), \tag{6}$$

where  $\operatorname{sg}(\cdot)$  stops gradients; this preserves exact forward logits and trunk gradients  $\partial L/\partial h_t$  while stripping  $G_{\operatorname{cm}}$  from  $\nabla_W L$ . Altering head AdamW via row-pooled moments instead changes head optimization. We instead break head–residual basis alignment by inserting a fixed normalized Hadamard matrix  $H \in O(d)$  satisfying  $H^\top H = HH^\top = I_d$  and  $|H_{ij}| = d^{-1/2}$  between the final RMS-Norm output  $h_{\operatorname{res}} \in \mathbb{R}^d$  and the LM-head weight  $W \in \mathbb{R}^{V \times d}$ .

$$h_{\text{head}} = H h_{\text{res}}, \ \ell = W H h_{\text{res}}, \ \frac{\partial L}{\partial h_{\text{res}}} = H^{\top} W^{\top} r.$$
 (7)

Common-mode gradients and AdamW optimization stay intact in head coordinates  $h_{\text{head}}$ . Meanwhile,  $H^{\top}$  scatters return gradients uniformly across all d residual axes with magnitude  $d^{-1/2}$ , or 0.00078 energy share at d=1,280, so norms and gates see no spike and Muon updates remain invariant.

**Kronecker construction.** Normalized Hadamards hit minimal coherence  $\max_{i,j} |H_{ij}| = d^{-1/2}$  (Chee et al., 2023; Tseng et al., 2024), whereas Haar-random  $Q \in O(d)$  reaches  $\max_i |Q_{i,k^*}| \approx \sqrt{2\ln(d)/d}$ , carrying roughly  $14\times$  higher peak energy share at d=1,280. Factoring

 $H_d = H_m \otimes H_{2^k}$  yields Sylvester–Walsh  $H_{1024} = H_2^{\otimes 10}$  at power-of-two widths alongside Paley-I  $\times$  Sylvester constructions (Paley, 1933) such as  $H_{1280} = H_{20} \otimes H_{64}$  and  $H_{768} = H_{12} \otimes H_{64}$  at composite dimensions, admitting structured transforms at negligible training cost.

Symmetric Dual-Hadamard tying. When input and output embeddings share weights  $E=W\in\mathbb{R}^{V\times d}$  (Press & Wolf, 2017), rotating only the output misaligns token spaces. Because Paley-I Kronecker factors obey  $H^\top H=I_d$  with  $H^\top\neq H$ , applying  $H^\top$  to input lookups before positional embeddings or dropout and H to  $h_t$  gives

<span id="page-3-4"></span>
$$e_t^{\text{in}} = H^{\top} W_{t,:}^{\top} = (WH)_{t,:}^{\top},$$
  
 $\ell_t = W(Hh_t) = (WH)h_t,$  (8)

so both endpoints share one effective matrix  $W_{\rm deploy}=WH$  in residual coordinates while AdamW updates one tied W.

# <span id="page-3-1"></span>**3.2.** Extrapolating to Softmax Routers: Dynamic-Warmup EMA

By Proposition 2, shift-invariant Softmax MoE routers let us remove  $G_{\rm cm}$  directly by subtracting a stop-gradient estimate of the global token mean:  $z_t = W_r(h_t - {\rm sg}(\hat{\mu}_{\rm corr}^{(k)}))$ . At training step  $k \geq 1$ , let  $\mu_{\rm batch}^{(k)}$  denote the global batch token mean. We apply dynamic warmup  $\beta_k = \min(0.99, 1 - 1/(k+5))$  and track the product  $P_k = \prod_{j=1}^k \beta_j$  from  $P_0 = 1$ :

<span id="page-3-3"></span>
$$\hat{\mu}_{\text{ema}}^{(k)} = \beta_k \hat{\mu}_{\text{ema}}^{(k-1)} + (1 - \beta_k) \mu_{\text{batch}}^{(k)}, 
\hat{\mu}_{\text{corr}}^{(k)} = \frac{\hat{\mu}_{\text{ema}}^{(k)}}{1 - P_k}, \qquad b_{\text{fold}} := -W_r \hat{\mu}_{\text{corr}}.$$
(9)

By induction, the weights on  $\mu_{\text{batch}}^{(1)},\dots,\mu_{\text{batch}}^{(k)}$  sum exactly to  $1-P_k$  at every step  $k\geq 1$ , as proved in Appendix A.1. As predicted by Proposition 2(iii), Eq. (9) is *not* applied to non-invariant Sigmoid+ALF routers, which rely on a negative mean logit  $\bar{w}^\top \mu < 0$ .

**Exact offline folding.** Both linear transforms fold identically into checkpoint parameters after training. At the LM head and tied embedding, associativity  $(XH^{\top})W^{\top} = X(WH)^{\top}$  and  $H^{\top}W_{t,:}^{\top} = (WH)_{t,:}^{\top}$  replaces W offline with  $W_{\text{deploy}} \leftarrow WH$ . At Softmax routers, linearity  $W_r(h_t - \hat{\mu}_{\text{corr}}) = W_r h_t + b_{\text{fold}}$  absorbs the centering offset into a static pre-softmax bias  $b_{\text{fold}} = -W_r \hat{\mu}_{\text{corr}}$ . Unlike QuaRot (Ashkboos et al., 2024) and SpinQuant (Liu et al., 2025b), deployed models execute unmodified infer-

<span id="page-4-3"></span>![](_page_4_Figure_1.webp)

*Figure 2.* HadaSmooth removes late-layer spikes at matched loss across 16k 9B steps. (a) Online Val loss delta vs. Baseline, 3k–16k with LR decay dashed: HadaSmooth tracks Baseline; Stop-Grad Mean stays +0.005 nat worse. (b) Online layer-24 top-1 share (log): 54× drop, or 207× with Frozen-γ. (c) Head vs. residual top-1 L<sup>1</sup> gradient share: HadaSmooth retains concentration on a single rotated head-basis coordinate (dashed blue) while holding the residual basis at 0.0022, a 35.7× split; offline endpoints in Table [3.](#page-5-1)

ence graphs with zero runtime operators.

# 4. Eliminating Massive Activations: Controlled Attribution to 9B Deployment

We first isolate head sufficiency and each feedback mechanism on Frozen-Head, 163M dense, and 110M tied controls, then scale HadaSmooth to 9B MoE pretraining and quantized deployment. Within every scale, arms share identical, non-swept optimizer schedules and published default hyperparameters, detailed in Appendix [E.](#page-20-0)

### <span id="page-4-0"></span>4.1. Controlled Dense and Tied-Embedding Attribution

Training two identical random Muon trunks with frozen LM heads and frozen final RMSNorm gains isolates head sufficiency. The Frozen Trained Head rebuilds the pretrained head's exact dominant coordinate, reaching 0.147 layer-24 share at step 500 and 0.537 final RMSNorm share at step 1,000, whereas the Frozen Random Head stays flat at 0.0025.

Table [2](#page-4-2) next isolates priors, biases, head moments, and basis alignment without mixing corpora (Appendix [A.2\)](#page-11-1). Block A1 trains 163M GPT-2 on FineWeb [\(Penedo et al.,](#page-9-11) [2024\)](#page-9-11), Block A2 tests vocabulary biases on FineWeb-Edu, and Block B tests Dual-Hadamard (Eq. [\(8\)](#page-3-4)) on 110M tied models (E = W, H<sup>768</sup> = H<sup>12</sup> ⊗ H64).

Four patterns stand out in Table [2](#page-4-2) and Appendix Table [7.](#page-12-0) First, priors and biases do not prevent the single-channel spike. Zero-init biases lag under the ∥µ∥<sup>1</sup> : 1 step asymmetry at ∥b∥<sup>∞</sup> ≈ 0.14, and exact log f init with corr = 0.9999 and ∥b∥<sup>∞</sup> = 9.57 still leaves µ<sup>1</sup> = 0.302 via softmax convexity and finite batches. A 9B bias run reaches layer 24 share 0.0853 by step 3.9k, above the 0.0723 Baseline at 4k. Uniform-target 163M runs still collapse to µ<sup>1</sup> = 0.516.

Second, row-pooled AdamW via RowAdam [\(Zhang et al.,](#page-10-4) [2025\)](#page-10-4) eliminates uniform-target collapse to µ<sup>1</sup> = 0.0026

and halves Muon-trunk µ1. On AdamW trunks, Hada-Smooth cuts final-layer µ<sup>1</sup> by 5.5–6.0× while middle layers retain trunk-AdamW outliers [\(Sun et al., 2024\)](#page-10-5), and removing attention sinks [\(Xiao et al., 2024\)](#page-10-6) with key and value biases leaves µ<sup>1</sup> = 0.310 intact.

Third, across the 12-run learning-rate stress suite in Appendix Table [6,](#page-12-1) HadaSmooth cuts µ<sup>1</sup> by 35.0× at 4× LR while improving loss by 0.011 nat, whereas Stop-Grad Mean hurts loss. Fourth, Dual-Hadamard cuts tied µ<sup>1</sup> by 13.6× at 1× LR with a 0.0053 nat gain, folding offline into a single embedding matrix. At the unannealed 4× LR 1.5k stress point, it cuts µ<sup>1</sup> by 26× within +0.008 nat across overlapping seeds before 4k convergence.

#### <span id="page-4-1"></span>4.2. 9B MoE Pretraining and Basis Relocation

<span id="page-4-2"></span>We scale HadaSmooth to a 9B 24-layer MoE trained for 16,000 steps, totaling 134.2B tokens across 32 GPUs. It uses MLA [\(DeepSeek-AI, 2024a\)](#page-8-4), 4-stream hyperconnections [\(Zhu et al., 2025\)](#page-10-7), sandwich RMSNorm *Table 2.* Controlled dense and tied-embedding attributions on Muon trunks. A1: 163M GPT-2, FineWeb (4k steps, 2-seed means where run). A2: 163M biases, FineWeb-Edu (4k; 1-seed base, 2-seed bias). B: 110M tied (E = W, FineWeb-Edu) at 1× LR (4k) and 4× LR (1.5k, 2-seed). Full runs in Appendix Table [7;](#page-12-0) best per block in bold.

| Condition                                                 | Val CE ↓ | Final-Layer µ1 ↓ | Max/Med ↓ |
|-----------------------------------------------------------|----------|------------------|-----------|
| Block A1: 163M Untied GPT-2 (FineWeb)                     |          |                  |           |
| Baseline                                                  | 3.731    | 0.281            | 39.5      |
| Fixed Unigram Prior (ℓ + log f)                           | 3.728    | 0.504            | 53.0      |
| Sink-Free Attention (k, v bias)                           | 3.729    | 0.310            | 40.0      |
| Stop-Grad Mean                                            | 3.748    | 0.023            | 21.5      |
| RowAdam Head                                              | 3.733    | 0.120            | 26.0      |
| HadaSmooth                                                | 3.731    | 0.042            | 24.5      |
| Block A2: 163M Untied GPT-2 Vocabulary Bias (FineWeb-Edu) |          |                  |           |
| Baseline                                                  | 3.401    | 0.242            | 32.1      |
| + Vocabulary Bias, zero-init                              | 3.405    | 0.211            | 31.5      |
| + Vocabulary Bias, log f-init                             | 3.403    | 0.302            | 31.3      |
| Block B: 110M Tied Pre-RMSNorm (E = W, FineWeb-Edu)       |          |                  |           |
| 1× LR Tied Baseline                                       | 2.931    | 0.338            | 37.8      |
| 1× LR + Dual-Hadamard                                     | 2.925    | 0.025            | 31.9      |
| 4× LR Tied Baseline                                       | 3.024    | 0.546            | 55.8      |
| 4× LR + Dual-Hadamard                                     | 3.032    | 0.021            | 24.5      |

<span id="page-5-2"></span>![](_page_5_Figure_1.webp)

*Figure 3.* Folded HadaSmooth compounds with SmoothQuant and MLP-Down Hadamard to cut PTQ error 43× and recover bf16 accuracy. (a) PTQ ∆CE on 65,476 disjoint tokens, 0 folded vs. 47 MLP-Down rotations; HadaSmooth + MLP-Down H cuts All-W8A8 43× from +1.581 to +0.037 nat. (b) 8-task accuracy with single-GPU INT8 ∆latency at N=16 decode within ±0.43% SE8; under W8A4 at +4.5%, HadaSmooth lifts Baseline +10.2 pp from 47.9% to 58.1%, and SQ reaches 61.3%.

[\(Zhang & Sennrich, 2019\)](#page-10-8), and SwiGLU [\(Shazeer, 2020\)](#page-10-9). Layers 2–24 run 128 experts with top-8 Sigmoid+ALF routing on AdamW above a dense first layer, with an untied LM head and no router centering in Appendix [E.](#page-20-0) Five matched arms compare Baseline, Baseline + Frozenγ, Stop-Grad Mean, HadaSmooth, and HadaSmooth + Frozen-γ, adding +0.10% step time for HadaSmooth vs. +1.44% for Stop-Grad Mean in Appendix Table [21.](#page-20-1)

At 16k steps, folded weights Wdeploy ← W H match unfused bf16 logits across 4,096 tokens to fp32 Frobenius error 7.6 × 10<sup>−</sup><sup>7</sup> and KL ≤ 9.3 × 10<sup>−</sup><sup>5</sup> . We run 64 sequence probes, simulated PTQ on 16 disjoint validation sequences, and zero-shot evaluation [\(Gao et al., 2024\)](#page-8-6) across LAMBADA [\(Paperno et al., 2016\)](#page-9-12), ARC-C/E [\(Clark](#page-8-7) [et al., 2018\)](#page-8-7), HellaSwag [\(Zellers et al., 2019\)](#page-10-10), WinoGrande [\(Sakaguchi et al., 2020\)](#page-10-11), PIQA [\(Bisk et al., 2020\)](#page-8-8), BoolQ [\(Clark et al., 2019\)](#page-8-9), and OpenBookQA [\(Mihaylov et al.,](#page-9-13) [2018\)](#page-9-13).

<span id="page-5-1"></span>In the 9B Baseline, token norms stay tight with a 1.3× p99.9-to-median ratio at 10k, whereas layer-24 MVF reaches 0.56 at 10k and 0.60 at 16k. From layer 17 onward, that mean collapses onto one dominant residual coordinate, carrying 53.5% of final RMSNorm energy at 10k *Table 3.* 9B MoE endpoints at 16k steps on offline 64-sequence probes and final validation. Final validation lies 0.0034 nat below periodic passes; offline layer-24 share drops 51× from 0.2876 to 0.0056 with peak 74.3 to 10.2, matching 54× and 84.8 to 10.0 online. Head rows evaluate 100 median-confidence tokens spanning the 45th–55th percentile of max<sup>j</sup> zt,j on each arm's dominant head coordinate; PR denotes participation ratio. Best in bold.

| Metric at 16k (9B MoE)  | Base   |        | Frozen-γ Stop-Grad | Hada.  | Hada.+Frz-γ |
|-------------------------|--------|--------|--------------------|--------|-------------|
| Val loss (nat) ↓        | 2.0682 | 2.0698 | 2.0731             | 2.0700 | 2.0703      |
| L24 top-1 share ↓       | 0.2876 | 0.1126 | 0.0053             | 0.0056 | 0.0017      |
| L24 peak max  x  ↓      | 74.3   | 40.0   | 7.3                | 10.2   | 7.2         |
| L24 MVF ↓               | 0.603  | 0.461  | 0.441              | 0.395  | 0.341       |
| Head medconf. top-1 (%) | 22.7   | 11.9   | 0.8                | 31.4   | 0.9         |
| Head PR                 | 24.9   | 144.7  | 378.7              | 13.7   | 374.9       |

and 48.8% at 16k with r = 0.90 token-frequency correlation.

In Figure [2](#page-4-3) and Table [3,](#page-5-1) HadaSmooth eliminates this dominant coordinate through layer 24 at matched loss: online at 16k, top-1 energy drops 54×, or 207× with Frozen-γ, and peak max |x| falls 8.5× from 84.8 to 10.0.

Paired 64-sequence bootstrap CIs for Frozen-γ, Hada-Smooth, and Hada.+Frz-γ span zero at 95% confidence in Appendix Table [12.](#page-15-0) Only Stop-Grad Mean hurts loss, adding +0.0035 nat paired with a strictly positive CI and 6.8× more zero-frequency token mass. In Figure [2c](#page-4-3), Hada-Smooth holds the head spike on one rotated axis while H<sup>⊤</sup> caps residual share at 0.0022, a 35.7× split, whereas Baseline and Frozen-γ stay locked. Along u, low variation with CV 0.25–0.34 weakens covariance damping 2.5–4.3× in Appendix Figure [5b](#page-13-1). Meanwhile, γ inflates pre-norm share 2.6× and post-norm energy 2.2× at median γ = 1.54, expanding <sup>∥</sup>h∥<sup>2</sup> beyond <sup>√</sup> d. Freezing γ ≡ 1 dissolves the rotated head spike 34× at 16k steps in Appendix [B](#page-12-2) and Figures [6–](#page-13-2)[7.](#page-14-0)

#### <span id="page-5-0"></span>4.3. Low-Bit Quantization and Hardware Latency

Folded HadaSmooth protects integer PTQ with zero runtime cost in Figure [3,](#page-5-2) Table [4,](#page-6-1) and Appendix Tables [10–](#page-15-1)[11.](#page-15-2) It cuts native PTQ ∆CE by 4.2–25×, or 29.6× with Frozenγ, and lifts zero-overhead folded accuracy by +5.34 pp on static W8A8 and +8.50 pp on both W8A4 and residual INT8. Stop-Grad Mean trails on dynamic W8A8 at 51.73% versus 56.01% in Appendix Table [13](#page-16-0) because stripping Gcm triggers compensating layer 11–13 SwiGLU MLP down-projection spikes up to |x| = 824. By contrast, HadaSmooth eliminates 2.1× super-additive compounding across MLP down-projections in Appendix [C.](#page-14-1) FP8 and MXFP8 stay near-lossless within ∆CE < 0.01 nat across all arms [\(Micikevicius et al., 2022;](#page-9-14) [Rouhani et al., 2023;](#page-10-12) [Fishman et al., 2025\)](#page-8-10).

Full linear coverage needs 215 online Hadamard rota-

<span id="page-6-3"></span>![](_page_6_Figure_1.webp)

Figure 4. EMA centering eliminates dead experts on Softmax routers but collapses Sigmoid+ALF. (a) No-Aux Softmax  $\|G_{\rm cm}\|_F^2/\|G\|_F^2$  on log scale: EMA cuts it  $836\times$  from 0.280 to 0.00033. (b) EMA eliminates dead experts. (c) Row-mean share  $E\|\bar{w}\|_2^2/\|W_r\|_F^2$ , 16L mean with 1/E=1.6% dotted: Softmax stays 1.98%–3.25%; Sigmoid+ALF jumps from 13.9% to 59.7% and 14.5% to 60.8% with HadaSmooth.

tions because 4-stream gates and sandwich norms block offline residual folding even for SpinQuant. Rotating only SwiGLU MLP down-projection inputs uses 47 ops at +4.5% decode latency. With zero online operators, folded  $\bf HadaSmooth + SQ$  already beats Baseline with 215 Full H or 47 MLP down-projection rotations. Pairing Hada-Smooth with 47 online rotations hits 61.18% W8A8 and leads Baseline by +10.19 pp on W8A4. Adding SQ saturates W8A8 within  $\pm 0.43\%$  SE $_8$  and keeps a +3.82 pp W8A4 lead in Appendix Tables 13–15.

#### <span id="page-6-0"></span>5. Extrapolating to MoE Routing Boundaries

We next test this shift-invariance criterion on a standard 3B-A0.5B MoE Transformer without MLA, 4-stream residuals, sandwich norms, or multi-token prediction (MTP). This 16-layer pre-RMSNorm model uses RoPE, SwiGLU, d=1,024, E=64, top-K=8, and an untied LM head, trained on 10.0B FineWeb-Edu tokens per arm (Appendix E). Muon updates 2D trunk weights; AdamW up-Table 4. 9B 16k 8-task zero-shot mean (%) and matched-rotation methods. Top: standalone folded evaluation at zero runtime overhead. Bottom: static W8A8 and per-token W8A4 paired by online H, with SQ = SmoothQuant and single-GPU INT8  $\Delta$ latency. Best per row or pair in **bold**.

<span id="page-6-1"></span>

| Precision Mode (Zero Runtime Overhead) | Base  | Hada. | Hada.+Frz- $\gamma$ |
|----------------------------------------|-------|-------|---------------------|
| bf16 (reference)                       | 61.58 | 61.28 | 61.89               |
| Residual INT8 (per-tensor)             | 51.28 | 59.78 | 60.73               |
| Linear W8A8 (per-tensor, dynamic)      | 53.85 | 56.01 | 55.64               |
| Linear W8A8 (per-tensor, static)       | 49.70 | 55.04 | 55.07               |
| Linear W8A4 (per-token)                | 47.04 | 55.54 | 56.25               |

|                            |            | W8A         | 8 (static) | W8A4 (per-tok) |        |  |
|----------------------------|------------|-------------|------------|----------------|--------|--|
| Quantization Method        | Online $H$ | ΔLat. Base  | Hada.      | Base           | Hada.  |  |
| Standalone                 | 0          | 0.0% 49.70  | 55.04      | 47.04          | 55.54  |  |
| + SmoothQuant (folded)     | 0          | 0.0% 59.83  | 60.45*     | 53.68          | 56.99* |  |
| + MLP-Down Hadamard        | 47         | +4.5% 59.96 | 61.18      | 47.93          | 58.12  |  |
| + SmoothQuant + MLP-Down H | 47         | +4.5% 61.48 | 61.28      | 55.20          | 59.02  |  |

 $\Delta {\rm Lat.}$ : single-GPU INT8 decode at  $N{=}16$  from 172.8 ms folded;  $+1.7{-}9.8\%$  for 47 online MLP-Down H vs.  $+7.4{-}53.0\%$  for 215 online Full H. \*Hada.+Frz- $\gamma{+}{\rm SQ}$  with 0 online H reaches 60.56% W8A8 and 57.11% W8A4; 215 online H Base+Full H at +18.7% reaches 59.73% and 59.48%. SE $_8=\pm0.43{-}0.44\%$  Full 41 ×8 matrix in Appendix C.

dates embeddings, norms, the LM head, and all 16 routers. We evaluate 15 arms across three regimes, reporting 12 core arms in Table 5 and full logs in Appendix Tables 16–18: No-Aux Softmax, Switch Softmax+Aux (Fedus et al., 2022), and Sigmoid+ALF (Wang et al., 2024; DeepSeek-AI, 2024b). The last two form  $2\times 2$  factorials crossing HadaSmooth with  $H_{1024}$  against EMA centering from Eq. (9).

Unconstrained Softmax. Without an auxiliary loss, router  $G_{\rm cm}$  drives load skew and dead experts in Figure 4a–b and Table 5. Learnable biases do not curb either, matching Proposition 1(iii). Router Hadamard lowers final RMS-Norm top-1 share to 6.8% by breaking co-adaptation with the LM head, yet preserves  $\|H\mu\|_2 = \|\mu\|_2$ , keeping  $G_{\rm cm}$  at 29.3% and dead experts at 3.91%. EMA centering cuts  $G_{\rm cm}$  836×, eliminates dead experts, halves hotspot cov-Table 5. 3B-A0.5B standard MoE routing suite at 10.0B to-kens per arm. Val CE in nat (disjoint test +0.0041 nat), final RMSNorm top-1 (%), load max/mean skew, dead experts (%), and router  $\|G_{\rm cm}\|_F^2/\|G\|_F^2$  (%). Best within +0.003 nat of baseline in bold.

<span id="page-6-2"></span>

| Condition<br>(3B MoE)        | Val<br>CE↓         | Norm<br>Top-1 ↓ | Load<br>Skew↓ | Dead<br>Experts↓ | Common-<br>Mode ↓ |
|------------------------------|--------------------|-----------------|---------------|------------------|-------------------|
| Load-Unconstrained Sor       | tmax (No 2         | Aux Loss)       |               |                  |                   |
| Baseline                     | 2.2670             | 17.9            | 5.18          | 4.79             | 28.0              |
| + Learnable Bias             | 2.2676             | 18.0            | 5.07          | 5.18             | 28.2              |
| + Router Hadamard            | 2.2672             | 6.8             | 4.54          | 3.91             | 29.3              |
| + Router EMA                 | 2.2691             | 16.6            | 2.71          | 0.00             | 0.03              |
| Switch Softmax + Aux 1       | $0^{-2} (2 \times$ | 2)              |               |                  |                   |
| Baseline                     | 2.2757             | 17.7            | 1.10          | 0.00             | 30.0              |
| + Router EMA                 | 2.2754             | 17.9            | 1.14          | 0.00             | 0.04              |
| HadaSmooth                   | 2.2712             | 9.8             | 1.10          | 0.00             | 27.1              |
| HadaSmooth + EMA             | 2.2699             | 3.5             | 1.16          | 0.00             | 0.04              |
| DeepSeek Sigmoid + AL        | $F(2 \times 2)$    | Boundary Te     | est)          |                  |                   |
| Baseline                     | 2.2606             | 16.3            | 1.08          | 0.00             | 31.6              |
| + Router EMA <sup>†</sup>    | 2.2770             | 2.3†            | 1.31          | 0.00             | $0.05^{\dagger}$  |
| HadaSmooth                   | 2.2595             | 5.5             | 1.08          | 0.00             | 28.4              |
| $HadaSmooth + EMA^{\dagger}$ | 2.2753             | $0.6^{\dagger}$ | 1.32          | 0.00             | $0.05^{\dagger}$  |

 $<sup>^\</sup>dagger$  Applying zero-mean centering on non-invariant Sigmoid+ALF degrades loss by +0.016 nat, drives 60% rank-1 collapse by Proposition 2, and inflates trunk  $||\mu||_2$  by  $2.5\times$ , spiking max |x| to 688 and All-W8A8  $\Delta \rm{CE}$  by  $2.9-5.5\times$  while diluting fractional Norm Top-1; excluded from bolding. Oracle batch-mean, 1-Shared + Top-7, PTQ, and 8-task evaluation appear in Appendix Tables 16–18.

erage from 65.9% to 35.1%, and cuts dead experts on 1-Shared + Top-7 from 2.34% to 0.10%, raising expertparallel throughput 3.4%–4.4% in Appendix Table [16.](#page-18-0)

Switch Softmax+Aux. Combined HadaSmooth and EMA lowers Val CE by 0.0058 nat and test loss by 0.0059 nat, cuts final RMSNorm top-1 share 5.0× to 3.5% at peak 129.7, and cuts residual INT8 ∆CE 3.2×. Routing mutual information I(E; X) rises +10% at ∼3% step cost that folds to 0%, reaching the best Switch 8-task score of 47.22% in Appendix Tables [19–](#page-19-1)[18.](#page-18-1)

Sigmoid+ALF boundary test. Without EMA, Hada-Smooth + Sigmoid+ALF yields the best 3B model, reaching 2.2595 validation loss and 47.92% 8-task accuracy, highest I(E; X) = 0.780, 5.6× lower residual-mean top-1 share, and 6.4× lower residual-INT8 ∆CE. Enabling EMA confirms Proposition [2\(](#page-2-2)iii) in Figure [4c](#page-6-3) and Appendix Table [17:](#page-18-2) stripping the −3.10 negative mean logit pins logits near −0.22 and drives 60% collapse, or 61% with HadaSmooth. Meanwhile, sign updates shift ALF's post-sigmoid bias bdyn uniformly upward within each layer without adding a pre-sigmoid offset.

At 10B tokens under RMSNorm, static W8A8 ∆CE stays mild while residual, all-linear, and 4-bit errors drop 1.5– 6.4× in Appendix Table [19a](#page-19-1). Folding holds router error ≤ 5.68 × 10<sup>−</sup><sup>14</sup> and bf16 KL ≤ 6.09 × 10<sup>−</sup><sup>5</sup> ; FP64 probes confirm unrotated key cancellation (10<sup>−</sup><sup>30</sup> synthetic, 10<sup>−</sup><sup>13</sup> fp32, 10<sup>−</sup><sup>7</sup> bf16) in Appendix Table [20.](#page-19-0)

# 6. Related Work

Massive activations and sinks. Early work ties BERT and GPT-2 outliers to normalization, frequency skew, and Adam [\(Kovaleva et al., 2021;](#page-9-15) [Puccetti et al., 2022;](#page-9-16) [Dettmers et al., 2022\)](#page-8-12). Later studies link spikes to attention sinks [\(Sun et al., 2024;](#page-10-5) [Xiao et al., 2024\)](#page-10-6), registers [\(Darcet](#page-8-13) [et al., 2024\)](#page-8-13), dormant heads [\(Guo et al., 2024\)](#page-9-0), sink emergence [\(Gu et al., 2025\)](#page-8-14), gradient sinks [\(Chen et al., 2026\)](#page-8-0), norm growth [\(Sun et al., 2026\)](#page-10-13), and rescaling [\(Qiu et al.,](#page-10-14) [2026;](#page-10-14) [Qwen Team, 2026\)](#page-10-15). Our Frozen-Head and sink-free controls in [§4.1](#page-4-0) instead show that a trained AdamW LM head alone suffices to rebuild the dominant coordinate atop Muon trunks.

LM-head geometry and Muon. Unembeddings encode frequency and confidence [\(Land & Bartolo, 2024;](#page-9-17) [Macocco](#page-9-1) [et al., 2025;](#page-9-1) [Stolfo et al., 2024;](#page-10-16) [Menon et al., 2021\)](#page-9-9), while whole-row rare-token clustering at AUROC 0.999 persists without spikes. Recent pipelines run Muon [\(Jordan et al.,](#page-9-4) [2024;](#page-9-4) [Liu et al., 2025a\)](#page-9-5) in trunks with AdamW heads and routers [\(Loshchilov & Hutter, 2019;](#page-9-18) [McClendon et al.,](#page-9-3) [2026\)](#page-9-3), pairing attention scores with QK-Norm [\(Dehghani](#page-8-2) [et al., 2023;](#page-8-2) [Wortsman et al., 2024\)](#page-10-0) or QK-Clip [\(Kimi](#page-9-8) [Team, 2025\)](#page-9-8). Unlike row pooling [\(Zhang et al., 2025\)](#page-10-4) or OSP [\(Park et al., 2025\)](#page-9-2), our decouplings keep standard AdamW and fold offline.

Quantization rotations. PTQ spans reconstruction [\(Frantar et al., 2023;](#page-8-15) [Lin et al., 2024b\)](#page-9-19), scale migration [\(Xiao et al., 2023;](#page-10-17) [Shao et al., 2024\)](#page-10-18), and rotations [\(Chee](#page-8-5) [et al., 2023;](#page-8-5) [Tseng et al., 2024;](#page-10-3) [Ashkboos et al., 2024;](#page-8-1) [Liu](#page-9-7) [et al., 2025b;](#page-9-7) [Lin et al., 2024a;](#page-9-20) [Sun et al., 2025;](#page-10-19) [Hu et al.,](#page-9-21) [2025\)](#page-9-21). Training-time work alters attention [\(Bondarenko](#page-8-16) [et al., 2023\)](#page-8-16), integer flows [\(Xi et al., 2023;](#page-10-20) [2024\)](#page-10-21), FP8 [\(Mi](#page-9-14)[cikevicius et al., 2022;](#page-9-14) [Rouhani et al., 2023;](#page-10-12) [Fishman et al.,](#page-8-10) [2025\)](#page-8-10), or trunk Hadamards [\(Ashkboos et al., 2025\)](#page-8-17), while [Fishman et al.](#page-8-10) [\(2025\)](#page-8-10) flag SwiGLU [\(Shazeer, 2020\)](#page-10-9) MLP down-projection spikes. By folding offline into deployed weights, HadaSmooth compounds with SmoothQuant and MLP down-projection rotations.

MoE routing balance. MoE models prevent collapse via auxiliary losses [\(Fedus et al., 2022\)](#page-8-11) or post-sigmoid bias updates [\(Wang et al., 2024;](#page-10-1) [DeepSeek-AI, 2024b\)](#page-8-3). Our analysis traces router skew to rank-1 common-mode gradients outpacing biases; shift invariance explains why EMA centering balances Softmax routers yet collapses Sigmoid+ALF, while leaving the objective unchanged.

# 7. Conclusion and Limitations

Linear projections before softmax or sigmoid gates read nonzero-mean activations and receive rank-1 commonmode gradients whose AdamW weight updates outpace scalar biases by ∥µ∥<sup>1</sup> : 1. At the LM head, AdamW asymmetry aligns return gradients with residual coordinates and drives late massive activations despite Muon trunks. Hada-Smooth and Dual-Hadamard break head–residual alignment and fold offline into deployed weights at zero runtime cost. On 9B MoE, they cut top-1 energy by 54×, lift low-bit quantized 8-task accuracy by up to 8.5 pp at zero overhead, and compound with post-training activation quantization. Pointwise shift invariance explains why unrotated NoPE keys self-cancel common-mode gradients while Sigmoid+ALF routers require negative mean logits. This yields foldable EMA centering that eliminates dead experts on 3B Softmax MoE.

Limitations. Each 9B arm uses one seed whose paired 64-sequence CIs span zero against Baseline; 163M AdamW trunks retain middle outliers in Appendix Table [7.](#page-12-0) Accuracy uses simulated PTQ hooks while INT8 latency is measured on GPUs without native FP4 support, leaving native 4-bit kernels, large tied pretraining, and 9B RowAdam with Frozen-γ open. On 3B MoE without hyper-connections, static W8A8 stays near noise while residual and 4-bit errors drop 1.5–6.4×. Evaluating learnable pre-sigmoid offsets on Sigmoid+ALF routers, testing EMA centering on larger Softmax MoE models, and running multi-seed 9B repetitions remain open. Rotary WQ, WRoPE <sup>K</sup> , and WKR rely on QK-Norm [\(Dehghani et al.,](#page-8-2) [2023;](#page-8-2) [Wortsman et al., 2024\)](#page-10-0) or QK-Clip [\(Kimi Team,](#page-9-8) [2025\)](#page-9-8) to bound score growth.

# Impact Statement

This paper traces massive activations in language model pretraining to common-mode gradients before softmax gates. We eliminate them via fixed Hadamard rotations that fold offline into deployed weights, alongside foldable mean centering for Softmax MoE routers. Eliminating late-layer activation spikes enables accurate low-bit integer quantization at zero inference overhead, which lowers the memory and energy cost of serving large models on commodity hardware. This work introduces no new data collection or dual-use risks beyond standard language model pretraining and compression.

# References

- <span id="page-8-1"></span>Ashkboos, S., Mohtashami, A., Croci, M. L., Li, B., Cameron, P., Jaggi, M., Alistarh, D., Hoefler, T., and Hensman, J. QuaRot: Outlier-free 4-bit inference in rotated LLMs. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2024.
- <span id="page-8-17"></span>Ashkboos, S., Nikdan, M., Tabesh, S., Castro, R. L., Hoefler, T., and Alistarh, D. HALO: Hadamard-assisted lower-precision optimization for LLMs. *arXiv preprint arXiv:2501.02625*, 2025.
- <span id="page-8-8"></span>Bisk, Y., Zellers, R., Le Bras, R., Gao, J., and Choi, Y. PIQA: Reasoning about physical commonsense in natural language. In *Proceedings of the Thirty-Fourth AAAI Conference on Artificial Intelligence (AAAI)*, 2020.
- <span id="page-8-16"></span>Bondarenko, Y., Nagel, M., and Blankevoort, T. Quantizable transformers: Removing outliers by helping attention heads do nothing. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.
- <span id="page-8-5"></span>Chee, J., Cai, Y., Kuleshov, V., and De Sa, C. QuIP: 2-bit quantization of large language models with guarantees. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.
- <span id="page-8-0"></span>Chen, Y., Lin, Z., and Yao, Q. Attention sinks induce gradient sinks: Massive activations as gradient regulators in transformers. *arXiv preprint arXiv:2603.17771*, 2026.
- <span id="page-8-9"></span>Clark, C., Lee, K., Chang, M.-W., Kwiatkowski, T., Collins, M., and Toutanova, K. BoolQ: Exploring the surprising difficulty of natural yes/no questions. In *Proceedings of the 2019 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (NAACL)*, pp. 2924–2936, 2019.
- <span id="page-8-7"></span>Clark, P., Cowhey, I., Etzioni, O., Khot, T., Sabharwal, A., Schoenick, C., and Tafjord, O. Think you have solved question answering? try ARC, the AI2 reasoning challenge. *arXiv preprint arXiv:1803.05457*, 2018.

- <span id="page-8-13"></span>Darcet, T., Oquab, M., Mairal, J., and Bojanowski, P. Vision transformers need registers. In *International Conference on Learning Representations (ICLR)*, 2024.
- <span id="page-8-4"></span>DeepSeek-AI. DeepSeek-V2: A strong, economical, and efficient mixture-of-experts language model. *arXiv preprint arXiv:2405.04434*, 2024a.
- <span id="page-8-3"></span>DeepSeek-AI. DeepSeek-V3 technical report. *arXiv preprint arXiv:2412.19437*, 2024b.
- <span id="page-8-2"></span>Dehghani, M., Djolonga, J., Mustafa, B., Padlewski, P., Heek, J., Gilmer, J., Steiner, A. P., Caron, M., Geirhos, R., Alabdulmohsin, I., Jenatton, R., Beyer, L., Tschannen, M., Arnab, A., Wang, X., Riquelme Ruiz, C., Minderer, M., Puigcerver, J., Evci, U., Kumar, M., van Steenkiste, S., Elsayed, G. F., Mahendran, A., Yu, F., Oliver, A., Huot, F., Bastings, J., Collier, M., Gritsenko, A. A., Birodkar, V., Vasconcelos, C. N., Tay, Y., Mensink, T., Kolesnikov, A., Pavetic, F., Tran, D., Kipf, T., Lucic, M., Zhai, X., Keysers, D., Harmsen, J. J., and Houlsby, N. Scaling vision transformers to 22 billion parameters. In *Proceedings of the 40th International Conference on Machine Learning (ICML)*, volume 202, pp. 7480–7512, 2023.
- <span id="page-8-12"></span>Dettmers, T., Lewis, M., Belkada, Y., and Zettlemoyer, L. LLM.int8(): 8-bit matrix multiplication for transformers at scale. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2022.
- <span id="page-8-11"></span>Fedus, W., Zoph, B., and Shazeer, N. Switch transformers: Scaling to trillion parameter models with simple and efficient sparsity. *Journal of Machine Learning Research*, 23(120):1–39, 2022.
- <span id="page-8-10"></span>Fishman, M., Chmiel, B., Banner, R., and Soudry, D. Scaling FP8 training to trillion-token LLMs. In *International Conference on Learning Representations (ICLR)*, 2025.
- <span id="page-8-15"></span>Frantar, E., Ashkboos, S., Hoefler, T., and Alistarh, D. GPTQ: Accurate post-training quantization for generative pre-trained transformers. In *International Conference on Learning Representations (ICLR)*, 2023.
- <span id="page-8-6"></span>Gao, L., Tow, J., Abbasi, B., Biderman, S., Black, S., DiPofi, A., Foster, C., Golding, L., Hsu, J., Le Noac'h, A., Li, H., McDonell, K., Muennighoff, N., Ociepa, C., Phang, J., Reynolds, L., Schoelkopf, H., Skowron, A., Sutawika, L., Tang, E., Thite, A., Wang, B., Wang, K., and Zou, A. A framework for few-shot language model evaluation, 2024. Zenodo v0.4.0.
- <span id="page-8-14"></span>Gu, X., Pang, T., Du, C., Liu, Q., Zhang, F., Du, C., Wang, Y., and Lin, M. When attention sink emerges in language models: An empirical view. In *International Conference on Learning Representations (ICLR)*, 2025.

- <span id="page-9-0"></span>Guo, T., Pai, D., Bai, Y., Jiao, J., Jordan, M. I., and Mei, S. Active-dormant attention heads: Mechanistically demystifying extreme-token phenomena in LLMs. *arXiv preprint arXiv:2410.13835*, 2024.
- <span id="page-9-21"></span>Hu, X., Cheng, Y., Yang, D., Chen, Z., Xu, Z., Yu, J., Xu, C., Yuan, Z., Jiang, Z., and Zhou, S. OSTQuant: Refining large language model quantization with orthogonal and scaling transformations for better distribution fitting. In *International Conference on Learning Representations (ICLR)*, 2025.
- <span id="page-9-4"></span>Jordan, K., Jin, Y., Boza, V., You, J., Cesista, F., Newhouse, L., and Bernstein, J. Muon: An optimizer for hidden layers in neural networks, 2024. [https://](https://kellerjordan.github.io/posts/muon/) [kellerjordan.github.io/posts/muon/](https://kellerjordan.github.io/posts/muon/).
- <span id="page-9-8"></span>Kimi Team. Kimi K2: Open agentic intelligence. *arXiv preprint arXiv:2507.20534*, 2025.
- <span id="page-9-15"></span>Kovaleva, O., Kulshreshtha, S., Rogers, A., and Rumshisky, A. BERT busters: Outlier dimensions that disrupt transformers. In *Findings of the Association for Computational Linguistics: ACL-IJCNLP*, 2021.
- <span id="page-9-17"></span>Land, S. and Bartolo, M. Fishing for Magikarp: Automatically detecting under-trained tokens in large language models. In *Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (EMNLP)*, 2024.
- <span id="page-9-20"></span>Lin, H., Xu, H., Wu, Y., Cui, J., Zhang, Y., Mou, L., Song, L., Sun, Z., and Wei, Y. DuQuant: Distributing outliers via dual transformation makes stronger quantized LLMs. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2024a.
- <span id="page-9-19"></span>Lin, J., Tang, J., Tang, H., Yang, S., Chen, W.-M., Wang, W.-C., Xiao, G., Dang, X., Gan, C., and Han, S. AWQ: Activation-aware weight quantization for LLM compression and acceleration. In *Proceedings of Machine Learning and Systems (MLSys)*, 2024b.
- <span id="page-9-5"></span>Liu, J., Su, J., Yao, X., Jiang, Z., Lai, G., Du, Y., Qin, Y., Xu, W., Lu, E., Yan, J., Chen, Y., Zheng, H., Liu, Y., Liu, S., Yin, B., He, W., Zhu, H., Wang, Y., Wang, J., Dong, M., Zhang, Z., Kang, Y., Zhang, H., Xu, X., Zhang, Y., Wu, Y., Zhou, X., and Yang, Z. Muon is scalable for LLM training. *arXiv preprint arXiv:2502.16982*, 2025a.
- <span id="page-9-7"></span>Liu, Z., Zhao, C., Fedorov, I., Soran, B., Choudhary, D., Krishnamoorthi, R., Chandra, V., Tian, Y., and Blankevoort, T. SpinQuant: LLM quantization with learned rotations. In *International Conference on Learning Representations (ICLR)*, 2025b.
- <span id="page-9-18"></span>Loshchilov, I. and Hutter, F. Decoupled weight decay regularization. In *International Conference on Learning Representations (ICLR)*, 2019.

- <span id="page-9-1"></span>Macocco, I., Graichen, N., Boleda, G., and Baroni, M. Not a nuisance but a useful heuristic: Outlier dimensions favor frequent tokens in language models. *arXiv preprint arXiv:2503.21718*, 2025.
- <span id="page-9-3"></span>McClendon, S. A., Gallego-Feliciano, J., and Saravanos, A. The life cycle of a massive activation: Stochastic birth, weight-decay-driven growth, and competitive consolidation. *arXiv preprint arXiv:2610.00423*, 2026.
- <span id="page-9-9"></span>Menon, A. K., Jayasumana, S., Rawat, A. S., Jain, H., Veit, A., and Kumar, S. Long-tail learning via logit adjustment. In *International Conference on Learning Representations (ICLR)*, 2021.
- <span id="page-9-14"></span>Micikevicius, P., Stosic, D., Burgess, N., Cornea, M., Dubey, P., Grisenthwaite, R., Ha, S., Heinecke, A., Judd, P., Kamalu, J., Mellempudi, N., Oberman, S., Shoeybi, M., Siu, M., and Wu, H. FP8 formats for deep learning. *arXiv preprint arXiv:2209.05433*, 2022.
- <span id="page-9-13"></span>Mihaylov, T., Clark, P., Khot, T., and Sabharwal, A. Can a suit of armor conduct electricity? a new dataset for open book question answering. In *Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing (EMNLP)*, 2018.
- <span id="page-9-10"></span>Paley, R. E. A. C. On orthogonal matrices. *Journal of Mathematics and Physics*, 12(1–4):311–320, 1933.
- <span id="page-9-12"></span>Paperno, D., Kruszewski, G., Lazaridou, A., Pham, Q. N., Bernardi, R., Pezzelle, S., Baroni, M., Boleda, G., and Fernández, R. The LAMBADA dataset: Word prediction requiring a broad discourse context. In *Proceedings of the 54th Annual Meeting of the Association for Computational Linguistics (ACL)*, 2016.
- <span id="page-9-2"></span>Park, J., Lee, T., Yoon, C., Hwang, H., and Kang, J. Outliersafe pre-training for robust 4-Bit quantization of large language models. *arXiv preprint arXiv:2506.19697*, 2025.
- <span id="page-9-11"></span>Penedo, G., Kydlícek, H., Ben Allal, L., Lozhkov, A., ˇ Mitchell, M., Raffel, C. A., von Werra, L., and Wolf, T. The FineWeb datasets: Decanting the web for the finest text data at scale. In *Advances in Neural Information Processing Systems (NeurIPS) Datasets and Benchmarks Track*, 2024.
- <span id="page-9-6"></span>Press, O. and Wolf, L. Using the output embedding to improve language models. In *Proceedings of the 15th Conference of the European Chapter of the Association for Computational Linguistics (EACL)*, 2017.
- <span id="page-9-16"></span>Puccetti, G., Rogers, A., Drozd, A., and Dell'Orletta, F. Outlier dimensions that disrupt transformers are driven by frequency. In *Findings of the Association for Computational Linguistics: EMNLP*, 2022.

- <span id="page-10-14"></span>Qiu, Z., Huang, Z., Wen, K., Jin, P., Zheng, B., Zhou, Y., Huang, H., Wang, Z., Li, X., Zhang, H., Xu, Y., Lian, H., Zhang, S., Men, R., Zhang, J., Titov, I., Liu, D., Zhou, J., and Lin, J. A unified view of attention and residual sinks: Outlier-driven rescaling is essential for transformer training. *arXiv preprint arXiv:2601.22966*, 2026.
- <span id="page-10-15"></span>Qwen Team. On the design of Qwen3.8-Next architecture: Evaluation, efficiency, and training stability. *arXiv preprint arXiv:2608.30320*, 2026.
- <span id="page-10-12"></span>Rouhani, B. D., Zhao, R., More, A., Hall, M., Khodamoradi, A., Deng, S., Choudhary, D., Cornea, M., Dellinger, E., Denolf, K., Stosic, D., Elango, V., Golub, M., Heinecke, A., James-Roxby, P., Jani, D., Kolhe, G., Langhammer, M., Li, A., Melnick, L., Mesmakhosroshahi, M., Rodriguez, A., Schulte, M., Shafipour, R., Shao, L., Siu, M., Dubey, P., Micikevicius, P., Naumov, M., Verrilli, C., Wittig, R., Burger, D., and Chung, E. Microscaling data formats for deep learning. *arXiv preprint arXiv:2310.10537*, 2023.
- <span id="page-10-11"></span>Sakaguchi, K., Le Bras, R., Bhagavatula, C., and Choi, Y. WinoGrande: An adversarial winograd schema challenge at scale. In *Proceedings of the Thirty-Fourth AAAI Conference on Artificial Intelligence (AAAI)*, volume 34, pp. 8732–8740, 2020.
- <span id="page-10-18"></span>Shao, W., Chen, M., Zhang, Z., Xu, P., Zhao, L., Li, Z., Zhang, K., Gao, P., Qiao, Y., and Luo, P. OmniQuant: Omnidirectionally calibrated quantization for large language models. In *International Conference on Learning Representations (ICLR)*, 2024.
- <span id="page-10-9"></span>Shazeer, N. GLU variants improve transformer. *arXiv preprint arXiv:2002.05202*, 2020.
- <span id="page-10-16"></span>Stolfo, A., Wu, B., Gurnee, W., Belinkov, Y., Song, X., Sachan, M., and Nanda, N. Confidence regulation neurons in language models. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2024.
- <span id="page-10-2"></span>Su, J., Ahmed, M., Lu, Y., Pan, S., Bo, W., and Liu, Y. RoFormer: Enhanced transformer with rotary position embedding. *Neurocomputing*, 568:127063, 2024.
- <span id="page-10-5"></span>Sun, M., Chen, X., Kolter, J. Z., and Liu, Z. Massive activations in large language models. In *Conference on Language Modeling (COLM)*, 2024.
- <span id="page-10-13"></span>Sun, S., Canziani, A., LeCun, Y., and Zhu, J. The spike, the sparse and the sink: Anatomy of massive activations and attention sinks. *arXiv preprint arXiv:2603.05498*, 2026.
- <span id="page-10-19"></span>Sun, Y., Liu, R., Bai, H., Bao, H., Zhao, K., Li, Y., Hu, J., Yu, X., Hou, L., Yuan, C., Jiang, X., Liu, W., and Yao, J. FlatQuant: Flatness matters for LLM quantization. In *International Conference on Machine Learning (ICML)*, 2025.

- <span id="page-10-3"></span>Tseng, A., Chee, J., Sun, Q., Kuleshov, V., and De Sa, C. QuIP#: Even better LLM quantization with hadamard incoherence and lattice codebooks. In *International Conference on Machine Learning (ICML)*, 2024.
- <span id="page-10-1"></span>Wang, L., Gao, H., Zhao, C., Sun, X., and Dai, D. Auxiliary-loss-free load balancing strategy for mixtureof-experts. *arXiv preprint arXiv:2408.15664*, 2024.
- <span id="page-10-0"></span>Wortsman, M., Liu, P. J., Xiao, L., Everett, K. E., Alemi, A. A., Adlam, B., Co-Reyes, J. D., Gur, I., Kumar, A., Novak, R., Pennington, J., Sohl-Dickstein, J., Xu, K., Lee, J., Gilmer, J., and Kornblith, S. Small-scale proxies for large-scale transformer training instabilities. In *International Conference on Learning Representations (ICLR)*, 2024.
- <span id="page-10-20"></span>Xi, H., Li, C., Chen, J., and Zhu, J. Training transformers with 4-bit integers. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.
- <span id="page-10-21"></span>Xi, H., Chen, Y., Zhao, K., Teh, K. J., Chen, J., and Zhu, J. Jetfire: Efficient and accurate transformer pretraining with INT8 data flow and per-block quantization. In *International Conference on Machine Learning (ICML)*, 2024.
- <span id="page-10-17"></span>Xiao, G., Lin, J., Seznec, M., Wu, H., Demouth, J., and Han, S. SmoothQuant: Accurate and efficient posttraining quantization for large language models. In *International Conference on Machine Learning (ICML)*, 2023.
- <span id="page-10-6"></span>Xiao, G., Tian, Y., Chen, B., Han, S., and Lewis, M. Efficient streaming language models with attention sinks. In *International Conference on Learning Representations (ICLR)*, 2024.
- <span id="page-10-10"></span>Zellers, R., Holtzman, A., Bisk, Y., Farhadi, A., and Choi, Y. HellaSwag: Can a machine really finish your sentence? In *Proceedings of the 57th Annual Meeting of the Association for Computational Linguistics (ACL)*, 2019.
- <span id="page-10-8"></span>Zhang, B. and Sennrich, R. Root mean square layer normalization. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2019.
- <span id="page-10-4"></span>Zhang, Y., Chen, C., Li, Z., Ding, T., Wu, C., Kingma, D. P., Ye, Y., Luo, Z.-Q., and Sun, R. Adam-mini: Use fewer learning rates to gain more. In *International Conference on Learning Representations (ICLR)*, 2025.
- <span id="page-10-7"></span>Zhu, D., Huang, H., Huang, Z., Zeng, Y., Mao, Y., Wu, B., Min, Q., and Zhou, X. Hyper-connections. In *International Conference on Learning Representations (ICLR)*, 2025.

#### A. Proofs and Controlled Dense Ablations

#### <span id="page-11-0"></span>A.1. Proofs of Propositions 1 and 2 and EMA Convexity

**Proof of Proposition 1.** (i) Exact decomposition. Writing  $h_t = \mu + \tilde{h}_t$  with  $\mathbb{E}_t[\tilde{h}_t] = \mathbf{0}$  and using linearity of expectation yields

$$G = \mathbb{E}_t [\delta_t (\mu + \tilde{h}_t)^\top]$$
  
=  $\mathbb{E}_t [\delta_t] \mu^\top + \mathbb{E}_t [\delta_t \tilde{h}_t^\top] = \bar{\delta} \mu^\top + \text{Cov}_t (\delta_t, h_t).$ 

The same identity holds over any finite batch  $\mathcal{B}$  since  $\frac{1}{|\overline{\mathcal{B}}|} \sum_{t \in \mathcal{B}} (h_t - \hat{\mu}) = \mathbf{0}$ . By the chain rule,  $\bar{g} = W^\top \bar{\delta}$  and  $\nabla_b L = \bar{\delta}$ . For any  $Q \in O(d)$ ,  $\|Q\mu\|_2 = \|\mu\|_2$  and  $\|G_{\rm cm}Q^\top\|_F^2 = {\rm tr}(\mu \bar{\delta}^\top \bar{\delta} \mu^\top Q^\top Q) = \|G_{\rm cm}\|_F^2$ .

(ii) Persistence under explicit priors. Under cross-entropy softmax with fixed prior  $\pi \in \Delta^{V-1}$ , write  $z_{t,k} = w_k^\top \mu + \tilde{c}_{t,k} + \log \pi_k$  with  $\tilde{c}_{t,k} = w_k^\top (h_t - \mu)$ . Setting  $w_k^\top \mu \equiv 0$  yields  $p_{t,j} = \pi_j e^{\tilde{c}_{t,j}}/Z_t$  where  $Z_t = \sum_{k=1}^V \pi_k e^{\tilde{c}_{t,k}}$ . By strict convexity of  $\log \sum_k \pi_k e^{x_k}$ , marginal calibration  $\mathbb{E}_t[p_{t,j}] = f_j$  requires solving  $w_j^\top \mu = -\log \mathbb{E}_t[Z_t^{-1} e^{\tilde{c}_{t,j}}] + \log(f_j/\pi_j)$  up to a common scalar shift, which is nonzero whenever  $\mathbb{E}_t[Z_t^{-1} e^{\tilde{c}_{t,j}}]$  varies across rows j or a smoothing floor assigns  $\pi_j > f_j = 0$ . On every finite batch  $\mathcal{B}$ , multinomial sampling variance also gives  $\hat{\delta}_j^{(\mathcal{B})} = \hat{p}_j^{(\mathcal{B})} - \hat{f}_j^{(\mathcal{B})} \neq 0$  even when  $b = \log \pi$ . (iii) Coordinate-wise AdamW step-size asymmetry. Under a pure common-mode step  $G_j = \bar{\delta}_j \mu$  and  $\nabla_{b_j} L = \bar{\delta}_j$  from zero weights and moments with  $\beta_1, \beta_2 \in (0, 1)$ ,

$$\Delta w_j^{\top} \mu = -\eta \operatorname{sign}(\bar{\delta}_j) \sum_{c=1}^d \frac{\mu_c^2}{|\mu_c| + \varepsilon/|\bar{\delta}_j|}$$
$$\xrightarrow{\varepsilon \to 0^+} -\eta \operatorname{sign}(\bar{\delta}_j) \|\mu\|_1,$$

bias-corrected Adam moments satisfy  $\hat{m}_{w_{j,c}} = \bar{\delta}_{j}\mu_{c}$  and

 $\sqrt{\hat{v}_{w_{j,c}}} = |\bar{\delta}_j \mu_c|$ . Thus for  $\varepsilon > 0$ ,

whereas  $|\Delta b_j| = \eta |\bar{\delta}_j|/(|\bar{\delta}_j| + \varepsilon) \to \eta$ . The ratio  $|\Delta(w_j^\top \mu)|/|\Delta b_j| = \|\mu\|_1$  scales as  $\Theta(\sqrt{d})\|\mu\|_2$  for dense  $\mu$ .

**Proof of Proposition 2.** (i) Shift-invariance criterion. On an open shift-invariant domain  $U\subseteq\mathbb{R}^M$ , the Fundamental Theorem of Calculus along  $c\mapsto z+c\mathbf{1}_M$  gives  $f(z+c\mathbf{1}_M)-f(z)=\int_0^c(Df(z+s\mathbf{1}_M))\mathbf{1}_M\,ds$ . That integral vanishes for all  $z\in U$  and  $c\in\mathbb{R}$  if and only if  $(Df(z))\mathbf{1}_M\equiv\mathbf{0}$ . By the chain rule  $\delta_t^\top=(\partial\mathcal{L}/\partial f)^\top Df(z_t)$ , vanishing holds for all smooth  $\mathcal{L}$  if and only if  $\mathbf{1}_M^\top \delta_t\equiv 0$ . Consequently  $\mathbf{1}_M^\top G=\mathbf{0}^\top$  and  $\mathbf{1}_M^\top G_{\rm cm}=\mathbf{0}^\top$ . The 1D across-row mean  $\bar{w}^\top \mu$  with  $\bar{w}=\frac{1}{M}W^\top \mathbf{1}_M$  drops out of  $f(z_t)$ . Input centering  $z_t'=W(h_t-\mu)$  eliminates  $G_{\rm cm}$  by zeroing all M mean logits  $\mathbb{E}_t[z_t']=\mathbf{0}$ , including the M-1 differential intercepts  $(w_i-\bar{w})^\top \mu$ . Balanced Softmax routers exploit this zero-mean property directly and fold identically by matrix linearity into  $-W_r\mu$ . Zipfian LM heads require nonzero differential intercepts  $(w_i-\bar{w})^\top \mu\neq 0$ , so they use LM-

head basis rotation instead of centering.

(ii) Shift-invariant boundaries and causal attention. Both full-vocabulary Softmax and Top-K Softmax away from Top-K ties, with or without full-softmax Switch auxiliary loss, depend only on logit differences  $z_{t,i}-z_{t,j}$ , so  $\mathbf{1}^{\top}\delta_t\equiv 0$ . In causal attention with  $z_{t,s}=d_h^{-1/2}q_t^{\top}k_s$  and  $1\leq s\leq t\leq T$ , per-query softmax shift invariance gives  $\sum_{s=1}^t \gamma_{t,s}\equiv 0$  for every query t. Exchanging the triangular sum  $\sum_{s=1}^T \sum_{t=s}^T \sum_{t=1}^t \sum_{s=1}^t$  yields

$$\sum_{s=1}^{T} \frac{\partial L}{\partial k_s} = d_h^{-1/2} \sum_{s=1}^{T} \sum_{t=s}^{T} \gamma_{t,s} q_t$$
$$= d_h^{-1/2} \sum_{t=1}^{T} q_t \left( \sum_{s=1}^{t} \gamma_{t,s} \right) \equiv \mathbf{0},$$

so  $G_{\rm cm}(W_K^{\rm NoPE})=(\frac{1}{T}\sum_s\partial L/\partial k_s)\mu^{\top}\equiv {\bf 0},$  and identically for MLA  $W_{UK}$ . For position-dependent rotary keys  $k_s=R_su_s,$  the factor  $R_s^{\top}$  stays inside the inner sum, leaving  $\sum_{t=1}^T(\sum_{s=1}^t\gamma_{t,s}R_s^{\top})q_t\neq {\bf 0}$  and restoring nonzero  $G_{\rm cm}$  on  $W_K^{\rm RoPE}$  and  $W_{KR}$ .

(iii) Non-invariant Sigmoid + Top-K normalization. On an open neighborhood avoiding Top-K ties, where  $b_{\rm dyn}$  enters post-sigmoid selection,  $g_{t,e} = \gamma_{\rm scale} \, s_{t,e} / \sum_{j \in \mathcal{T}_t} s_{t,j}$  is homogeneous of degree 0 in  $s_t$ ; the  $10^{-4}$  sequence auxiliary term is likewise zero-mean shifted away from main loss. By Euler's homogeneous function theorem,  $\sum_{e \in \mathcal{T}_t} s_{t,e} (\partial L_{\min,t} / \partial s_{t,e}) = 0$ . Since  $s_{t,e} = \sigma(z_{t,e})$  has derivative  $s_{t,e}(1-s_{t,e})$ ,

$$\begin{split} \mathbf{1}_{E}^{\top} \delta_{t}^{\text{main}} &= \sum_{e \in \mathcal{T}_{t}} s_{t,e} (1 - s_{t,e}) \frac{\partial L_{\text{main},t}}{\partial s_{t,e}} \\ &= - \sum_{e \in \mathcal{T}_{t}} s_{t,e}^{2} \frac{\partial L_{\text{main},t}}{\partial s_{t,e}} > 0 \end{split}$$

whenever higher-scoring selected experts reduce main loss relative to the Top-K mean. Uncentered routers therefore settle at a negative intercept  $\bar{w}^\top \mu < 0$  in the sparse  $\sigma(z) \approx e^z$  regime. Zero-mean pinning  $z_t = W_r(h_t - \hat{\mu})$  without a free pre-sigmoid offset forces  $\mathbb{E}_t[z_t] \approx 0$  near  $\sigma(0) = 0.5$ , leaving  $\mathbf{1}_{E}^{\top}\bar{b}^{\text{main}} > 0$  unopposed and driving all router rows toward  $-\mu$ .

Exact convex-weight induction for dynamic-warmup EMA. With  $\beta_k = \min(0.99, 1-1/(k+5)), \ P_0 = 1, \ P_k = \prod_{j=1}^k \beta_j, \ \text{and} \ \hat{\mu}_{\text{ema}}^{(0)} = \mathbf{0}, \ \text{we claim} \ \hat{\mu}_{\text{ema}}^{(k)} = \sum_{i=1}^k \alpha_{k,i} \mu_{\text{batch}}^{(i)} \ \text{with} \ \alpha_{k,i} \geq 0 \ \text{and} \ \sum_{i=1}^k \alpha_{k,i} = 1-P_k. \ \text{At} \ k = 1, \ \text{the weight is} \ 1-\beta_1 = 1-P_1; \ \text{assuming the claim} \ \text{at} \ k-1, \ \text{step} \ k \ \text{sums to} \ \beta_k (1-P_{k-1}) + (1-\beta_k) = 1-P_k. \ \text{Thus} \ \hat{\mu}_{\text{corr}}^{(k)} = \hat{\mu}_{\text{ema}}^{(k)}/(1-P_k) \ \text{is an exact convex combination} \ \text{for all} \ k \geq 1. \ \Box$ 

#### <span id="page-11-1"></span>A.2. High-LR Stress Suite and Per-Seed Dense Controls

Table 6 lists all 12 runs of the 163M dense GPT-2  $1\times/2\times/4\times$  learning-rate stress suite on FineWeb. Each run

<span id="page-12-1"></span>Table 6. Full 12-run  $1 \times /2 \times /4 \times$  learning-rate sweep (163M dense GPT-2, 1.5k steps). Best result per LR multiplier within Muontrunk arms in **bold**.

| LR mult.  | Arm (163M Dense GPT-2) | Val@1.5k↓ | Final-layer top-1 ↓ | Final-layer $\mu_1 \downarrow$ | Peak max/med ↓ | Max sink |
|-----------|------------------------|-----------|---------------------|--------------------------------|----------------|----------|
|           | AdamW Trunk Baseline   | 4.0037    | 0.0215              | 0.1206                         | 73.7           | 0.119    |
| 1         | Muon Trunk Baseline    | 4.0030    | 0.0271              | 0.1460                         | 27.7           | 0.058    |
| $1\times$ | Muon + HadaSmooth      | 4.0113    | 0.0084              | 0.0450                         | 18.1           | 0.076    |
|           | Muon + Stop-Grad Mean  | 4.0196    | 0.0072              | 0.0175                         | 18.0           | 0.048    |
|           | AdamW Trunk Baseline   | 3.8666    | 0.1792              | 0.5930                         | 132.7          | 0.143    |
| 0.4       | Muon Trunk Baseline    | 3.8477    | 0.1552              | 0.5524                         | 59.3           | 0.094    |
| $2\times$ | Muon + HadaSmooth      | 3.8469    | 0.0047              | 0.0155                         | 21.1           | 0.116    |
|           | Muon + Stop-Grad Mean  | 3.8597    | 0.0164              | 0.0290                         | 19.2           | 0.096    |
|           | AdamW Trunk Baseline   | 3.8652    | 0.2167              | 0.4720                         | 141.9          | 0.130    |
| 4         | Muon Trunk Baseline    | 3.7652    | 0.3524              | 0.8268                         | 98.0           | 0.171    |
| $4\times$ | Muon + HadaSmooth      | 3.7544    | 0.0092              | 0.0236                         | 20.3           | 0.210    |
|           | Muon + Stop-Grad Mean  | 3.7723    | 0.1108              | 0.1586                         | 45.5           | 0.227    |

<span id="page-12-0"></span>Table 7. Full per-seed dense controls: 163M Muon-trunk (4k), 163M AdamW-trunk (4k), and 110M tied-embedding  $4 \times LR$  (1.5k). Every slash (a/b) denotes two independent seeds. Explicit biases and fixed unigram priors retain strong late-layer spikes through full 4k cosine decay, while on an AdamW trunk HadaSmooth suppresses the final-layer spike  $5.5-6.0 \times M$  without removing mid-trunk AdamW outliers in blocks 3–9.

| Regime                      | Condition                                                                                                                                                                                      | Val loss (nat) ↓                                                                                      | Final-layer $\mu_1 \downarrow$                                                                                | Head-basis $\mu_1$                                     | Peak max/med ↓                                                    |
|-----------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------|--------------------------------------------------------|-------------------------------------------------------------------|
| 163M Muon, 4k (FineWeb)     | Baseline Fixed Unigram Prior $CE(\ell + \log f)$ \ni.i.d. Uniform Targets (zero skew) Stop-Grad Mean (Eq. (6)) RowAdam head HadaSmooth Sink-Free Attention (key/val bias)                      | 3.730 / 3.731<br>3.729 / 3.727<br>10.825 / 10.825<br>3.746 / 3.749<br>3.733<br>3.731 / 3.731<br>3.729 | 0.299 / 0.262<br>0.329 / 0.678<br>0.643 / 0.389<br>0.024 / 0.022<br>0.120<br>0.049 / 0.034<br>0.310           | 0.173 / 0.166<br>                                      | 39 / 40<br>43 / 63<br>590 / 473<br>21 / 22<br>26<br>22 / 27<br>40 |
| 163M Muon, 4k (FineWeb-Edu) | Baseline (bias-free, s1)<br>+Vocab Bias (zero-init, s1 / s2) $^{\S}$<br>+Vocab Bias (log $f$ -init, s1 / s2) $^{\S}$                                                                           | 3.4010<br>3.4078 / 3.4017<br>3.4021 / 3.4046                                                          | 0.2418<br>0.2908 / 0.1319<br>0.3843 / 0.2204                                                                  | 0.1282<br>0.1780 / 0.0821<br>0.2259 / 0.1341           | 32.1<br>37.6 / 25.4<br>36.5 / 26.2                                |
| 163M AdamW, 4k              | Baseline (bias-free) +Vocab Bias (zero-init) +Vocab Bias (log $f$ -init) +Vocab Bias (log $f$ -init) Fixed Unigram Prior $CE(\ell + \log f)$ Stop-Grad Mean (Eq. (6)) RowAclam head HadaSmooth | 3.692 / 3.678<br>3.687<br>3.656<br>3.657<br>3.684 / 3.683<br>3.691<br>3.682 / 3.690                   | 0.356 / 0.495<br>0.323<br>0.242 <sup>†</sup><br>0.367 <sup>‡</sup><br>0.024 / 0.019<br>0.552<br>0.065 / 0.083 | 0.237 / 0.289<br>— — — — — — — — — — — — — — — — — — — | 115 / 93<br>137<br>143<br>169<br>106 / 87<br>116<br>111 / 104     |
| 110M Tied, 4× (1.5k)        | Tied Baseline ( $E=W$ )<br><b>Tied + Dual-Hadamard</b> (Eq. (8))                                                                                                                               | 3.0193 / 3.0294<br>3.0350 / 3.0281                                                                    | 0.7620 / 0.3306<br>0.0215 / 0.0197                                                                            | 0.6263 / 0.2179<br>0.2704 / 0.5351                     | 63.1 / 48.5<br>26.0 / 22.9                                        |

<sup>\*</sup>Seed-1 head-basis audit: with zero unigram skew, final LayerNorm actively cancels the winning residual channel with  $\gamma_{c^*}=0.043$  on seed 1 and 0.054 on seed 2 while shift  $\beta$  cancels the mean at  $\cos=-0.998$ , flattening post-LN head input to 0.014 while freezing pre-LN coordinate concentration. †Maximum across layers  $\mu_1=0.386$ . FineWeb-Edu Block A2 bias diagnostics: zero-init achieves  $\cot(b,\log f)=0.7246/0.7239$  and  $\|b\|_{\infty}=0.1376/0.1404$  with  $\|\Delta b\|_2=8.97/8.98$ ;  $\log f$ -init achieves  $\cot \theta=0.999/0.9999$  and  $\|b\|_{\infty}=9.5746/9.5741$  with  $\|\Delta b\|_2=5.28/5.26$ .

trains 1,500 steps under a 4,000-step cosine horizon with zero interior spikes above 0.1 nat. Table 7 reports per-seed controls across 163M Muon and AdamW trunks at 4k steps. It also lists 110M tied models at  $1\times$  LR for 4k steps and  $4\times$  LR for 1.5k steps. Two patterns stand out. On an AdamW trunk, RowAdam on the head leaves final-layer  $\mu_1=0.552$  because AdamW still forms outliers in blocks 3–9. LM-head basis rotation via HadaSmooth still cuts final-layer  $\mu_1$  by 5.5– $6.0\times$ , reaching 0.065 and 0.083. On 110M tied models,  $1\times$  LR at 4k steps keeps head  $\mu_1=0.047$  under Dual-Hadamard as shared updates and cosine decay disperse the intercept. At  $4\times$  LR and 1.5k steps, the split between head and residual stays 18– $39\times$ , with head  $\mu_1$  at 0.270 and 0.535.

### <span id="page-12-2"></span>B. Symmetric 9B 2 × 2 Factorial and Multi-Location Probes

Table 8 summarizes the conceptual comparison across controlled interventions on the three serial LM-head mechanisms. We evaluate the symmetric 9B  $2\times 2$  factorial at 16k steps on identical 64-sequence probes totaling 261,899 tokens in Figure 7. This separates Head AdamW symmetry breaking from the dual role of trainable gain  $\gamma.$  Table 9 reconciles online batch scalars, validation passes, and probe locations, comparing the 4-stream layer-24 output of width  $5,\!120$  with the final RMSNorm input of width  $1,\!280.$ 

Four findings emerge from the symmetric 16k factorial and offline head-weight audits:

1. **Head AdamW is primary.** Freezing  $\gamma \equiv 1$  on Baseline removes  $\gamma_{903}$  suppression from 0.922 versus median 1.68. It cuts layer-24 top-1 share  $2.6\times$  from 0.2876 to 0.1126 and peak from 74.3 to 40.0. Yet

<span id="page-13-1"></span>![](_page_13_Figure_1.webp)

Figure 5. Online mean return gradient along u and covariance damping on 9B MoE (16k steps). (a)  $\bar{g}^{\top}u$  split by  $\bar{\delta}_j$  sign with positive solid and negative dashed: Baseline and HadaSmooth settle near balance; Stop-Grad flips sign. (b) Normalized covariance damping  $\|\operatorname{Cov}_t(p_t, h_t^{\top}d)\|_2 / \operatorname{rms}(h_t^{\top}d)$  on 16 disjoint sequences with  $v \perp u$  and  $\max |u^{\top}v| < 10^{-8}$ : low  $\operatorname{CV}(h^{\top}u)$  cuts per-RMS damping  $2.5 \times$  on HadaSmooth,  $3.4 \times$  on Base, and  $4.3 \times$  on Stop-Grad.

<span id="page-13-2"></span>![](_page_13_Figure_3.webp)

Figure 6. Late-layer massive activations localize to layers 17–24 in the 16k 64-sequence probe. Layers 1–16 stay flat; Baseline and Frozen- $\gamma$  surge after shaded layer 16, while HadaSmooth and Stop-Grad stay flat in (a) top-1 share and (b) log peak max |x|.

<span id="page-13-0"></span>Table 8. Conceptual comparison of controlled cuts across the three serial LM-head mechanisms. Disrupting any mechanism suppresses the dominant residual channel, but only LM-head basis rotation HadaSmooth eliminates residual spikes at zero parameter cost, zero inference overhead, and matched or improved accuracy. Full quantitative endpoints appear in Tables 2 and 3 and Appendix B.

| Intervention                  | Mechanism decoupled               | Residual basis                 | Head basis                         | Extra params | Runtime $H$    | Key trade-off                          |
|-------------------------------|-----------------------------------|--------------------------------|------------------------------------|--------------|----------------|----------------------------------------|
| Baseline                      | None                              | Spiked (ch 903)                | Spiked (ch 903)                    | 0            | None           | Severe integer PTQ collapse            |
| Stop-Grad Mean                | Common-mode gradient $G_{cm}$     | Flat                           | Flat                               | 0            | None           | Hurts val, W8A8, and $4 \times LR$     |
| RowAdam head                  | Head AdamW (primary)              | Reduced $(2\times)$            | Reduced                            | 0            | None           | Alters head opt.; $\gamma$ remains     |
| Baseline + Frozen- $\gamma$   | RMSNorm gain $\gamma$ (amplifier) | Spiked (damped)                | Spiked (ch 903)                    | 0            | None           | Confirms AdamW is primary              |
| HadaSmooth                    | Basis alignment                   | Flat $(54 \times \downarrow)$  | Relocated (ch 862)                 | 0            | Folded offline | Matches bf16; zero-overhead folded PTQ |
| HadaSmooth + Frozen- $\gamma$ | Basis alignment + $\gamma$ norm   | Flat $(207 \times \downarrow)$ | Dissolved $(34 \times \downarrow)$ | 0            | Folded offline | Tightest norm; top INT8/W8A4           |

channel 903 stays locked in residual and head space at 14.4% RMSNorm input, 11.9% head, and PR 144.7. Head AdamW thus breaks O(d) symmetry even without trainable  $\gamma$ .

- 2. Norm contraction dissolves channel 862. Under plain HadaSmooth,  $H^{\top}e_{862}$  spreads uniformly at  $\pm d^{-1/2}$ , so  $\gamma$  has no dip with min 1.03 and median 1.54. Its elevated median expands post-norm length from  $\sqrt{d}=35.78$  to  $\|h\|_2=53.15$ , or  $2.21\times$  energy. Rare rows sit near AdamW's  $\varepsilon$  floor at  $|W_{j,c}|\approx 0.05-0.16$ , so one rotated axis needs  $|h_{\mathrm{head},862}|\approx 30$  for 31.4% energy. Freezing  $\gamma\equiv 1$  contracts energy by 55% to  $\|h\|_2\equiv 35.78$ , where  $|h_{\mathrm{head},862}|\approx 30$  would
- take  $\sim70\%$  of energy. With head–residual basis alignment broken, the head disperses the intercept across hundreds of axes. Channel 862 share drops  $34\times$  at 16k steps from 31.36% to 0.92% with PR 374.9 and  $77\times$  at 10k steps, while MVF falls from 0.369 to 0.196.
- 3. **Location reconciliation.** Merging four 1,280-d streams before the final RMSNorm alters both top-1 share and MVF in Figure 7c and Table 9. On Hada-Smooth + Frozen- $\gamma$ , layer-24 top-1 share is 0.00137 online and 0.00167 on probes, versus 0.00373 at the final RMSNorm input. Corresponding MVF values are 0.274 online, 0.341 on layer-24 probes, and 0.202 at the final RMSNorm input.

<span id="page-14-0"></span>![](_page_14_Figure_1.webp)

Figure 7. Symmetric 9B  $2 \times 2$  factorial at 16k steps on the 64-sequence probe. (a) Median-confidence head-basis top-1 share: Frozen- $\gamma$  keeps ch. 903 at 11.9%; HadaSmooth+Frozen- $\gamma$  dissolves ch. 862 by  $34 \times$  from 31.4% to 0.9%. (b) Participation ratio jumps  $27 \times$  from 13.7 to 374.9. (c) Residual share across 4-stream layer-24 at width 5,120 vs. final RMSNorm input at width 1,280.

<span id="page-14-2"></span>Table 9. Complete 9B 16k online-monitor and multi-location reconciliation. Supplements Table 3 with periodic vs. final validation passes, online training-batch endpoints, head/residual L1 gradient shares, zero-frequency token probability mass, centered log-partition spread  $\log \sum_j e^{z_j} - \bar{z}$ , and merged final RMSNorm input measurements from the 64-sequence probe. Best value per directional row in **bold**.

| Metric at 16k steps (9B MoE)                                                                                                                                                   | Baseline                                       | Base + Frozen- $\gamma$ | Stop-Grad Mean                                    | HadaSmooth                                       | Hada. + Frozen- $\gamma$                                 |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------|-------------------------|---------------------------------------------------|--------------------------------------------------|----------------------------------------------------------|
| Periodic / final validation loss (nat) $\downarrow$ L24 top-1 share (train batch) $\downarrow$ L24 peak max $ x $ (train batch) $\downarrow$ L24 WF (train batch) $\downarrow$ | 2.0716 / 2.0682<br>0.2837<br>84.8<br>0.550     | 2.0733 / 2.0698<br>     | 2.0765 / 2.0731<br>0.00531<br><b>7.4</b><br>0.363 | 2.0734 / 2.0700<br>0.00526<br>10.0<br>0.332      | 2.0737 / 2.0703<br><b>0.00137</b><br>8.9<br><b>0.274</b> |
| Head / Residual L1 share (Share 1 / Share 1 / Share 2   Zero-frequency token probability mass L Centered log-partition spread (nat)                                            | $0.0636 / 0.0636$ $2.8 \times 10^{-7}$ $23.80$ |                         | $0.0049 / 0.0049  1.9 \times 10^{-6}  22.41$      | 0.0776 / 0.0022<br>$3.4 \times 10^{-7}$<br>23.73 | 22.75                                                    |
| Merged Final RMSNorm input top-1 (64-seq) ↓ Merged Final RMSNorm input MVF (64-seq) ↓                                                                                          | 0.4877<br>0.486                                | 0.1438<br>0.215         | 0.00756<br>0.417                                  | 0.00480<br>0.397                                 | 0.00373<br>0.202                                         |

Dashes (—): no online monitor; dominant head channels: 903 (Base, Frz-\gamma), 862 (HadaSmooth), 779 (Stop-Grad).

4. Whole-row clustering persists. Under HadaSmooth + Frozen- $\gamma$ , single-column AUROC for the 1,553 zero-frequency vocabulary tokens on channel 862 drops from 0.993 to 0.799 at 16k steps. Whole-row cosine clustering (Land & Bartolo, 2024) stays at AUROC 0.9989 at 10k steps and 0.9990 at 16k steps. Rare-token clustering is thus a whole-row property of W.

# <span id="page-14-1"></span>C. Complete 9B Quantization Matrix, Per-Task Benchmarks, and Paired Validation

Table 10 reports the full PTQ sweep on 16 disjoint validation sequences totaling 65,476 tokens across all five 9B checkpoints plus post-hoc activation rotation on Baseline. Tables 14–15 report per-benchmark perplexity and 3-task SE breakdowns on LAMBADA OpenAI with 5,153 examples, ARC-Challenge with 1,172, and HellaSwag with 10,042. HadaSmooth arms use folded weights  $W_{\rm deploy} \leftarrow WH$  at KL  $\leq 9.3 \times 10^{-5}$  in bf16. Token embeddings, MoE routers, norms, and 4-stream gates stay in bf16. Linear quantization covers attention, MoE and dense FFN layers, and the folded  $129,280 \times 1,280$  LM head  $W_{\rm deploy}$ . TransformerEngine (TE) layers quantize norm inputs identically across arms. Post-hoc rotation applies  $H_{1280}$  to residual activations without weight folding.

W8A8 module diagnostic. Stop-Grad Mean trails both HadaSmooth and Baseline under per-tensor W8A8 despite its low residual peak of 7.3. A8 module ablation on 8 sequences (32,768 tokens): attention ( $\Delta$ CE  $\leq 0.0009$  nat), MLP up-projections ( $\leq 0.0043$ ), and LM head ( $\leq 0.0030$  Base; 0.0001 HadaSmooth) add little error. Over 97% comes from SwiGLU MLP down-projections: +0.792 of +0.813 nat Base, +0.578 of +0.585 Stop-Grad, and +0.233 HadaSmooth. Base groups sum to +0.371 yet compound  $2.1\times$  to +0.792 via ch. 903; HadaSmooth sums to +0.226 (+0.233 joint). Stripping  $G_{\rm cm}$  triggers layer 11–13 expert spikes (|x|=824, max/std =2,386), raising expert error to +0.484 vs. +0.269 Base and +0.191 HadaSmooth.

Paired 64-sequence bf16  $\Delta$ CE breakdown. Table 12 reports paired sequence-level bootstrap 95% confidence intervals over all 64 evaluation sequences totaling 261,899 tokens stratified by document position. Only Stop-Grad Mean shows a statistically positive paired  $\Delta$ CE; all three HadaSmooth and Frozen- $\gamma$  intervals span zero.

#### D. 3B-A0.5B MoE Suite and Attention Probes

Tables 16–19 cover 3B-A0.5B telemetry, geometry, accuracy, and probes (§5); Table 20 lists FP64 probes.

<span id="page-15-1"></span>Table 10. Complete 9B 16k end-to-end PTQ degradation ( $\Delta$ CE in nat / PPL vs. bf16) across integer and floating-point formats. HadaSmooth arms use folded  $W_{\text{deploy}} \leftarrow WH$  with zero runtime transforms. Best native zero-runtime-H value per row in **bold**.

| Quantization mode (9B, 16k) | Baseline              | Base + Frozen- $\gamma$ | Stop-Grad Mean | HadaSmooth     | Hada. + Frozen- $\gamma$ | Base + Post-hoc Act. H |
|-----------------------------|-----------------------|-------------------------|----------------|----------------|--------------------------|------------------------|
| bf16 reference (CE / PPL)   | 1.9997 / 7.39         | 2.0008 / 7.40           | 2.0065 / 7.44  | 2.0029 / 7.41  | 2.0001 / 7.39            | 1.9997 / 7.39          |
| Res INT8 per-tensor         | +0.611 / 13.61        | +0.185 / 8.90           | +0.041 / 7.75  | +0.038 / 7.70  | +0.023 / 7.56            | +0.015 / 7.50          |
| Res INT8 per-token          | +0.149 / 8.57         | +0.034 / 7.65           | +0.010 / 7.51  | +0.006 / 7.45  | +0.005 / 7.43            | _                      |
| Linear W8A8 per-tensor      | +0.965 / 19.39        | +0.350 / 10.50          | +0.585 / 13.35 | +0.229 / 9.31  | +0.235/9.35              | +0.442 / 11.50         |
| Linear W8A8 per-token       | +0.0028 / 7.41        | +0.0020 / 7.41          | +0.0033 / 7.46 | +0.0008 / 7.42 | +0.0005 / 7.39           | _                      |
| Linear W8A4 per-token       | +0.935 / 18.81        | +0.445 / 11.54          | +0.455 / 11.72 | +0.197/9.02    | +0.160 / 8.67            | +0.120 / 8.32          |
| Linear W8A4 group-128       | +0.111/8.26           | +0.089 / 8.08           | +0.131 / 8.48  | +0.075 / 7.99  | +0.064 / 7.88            | _                      |
| All W8A8 per-tensor         | +1.741 / 42.12        | +0.594 / 13.40          | +0.699 / 14.97 | +0.298 / 9.99  | +0.271 / 9.69            | +0.478 / 11.91         |
| Linear FP8 (E4M3) per-ten   | +0.0043 / 7.42        | +0.0045 / 7.43          | +0.0052 / 7.48 | +0.0052 / 7.45 | +0.0056 / 7.43           | _                      |
| Linear MXFP8 (g32)          | +0.0043 / <b>7.42</b> | +0.0041 / 7.43          | +0.0045 / 7.47 | +0.0054 / 7.45 | +0.0050 / 7.43           | _                      |
| All FP8 (E4M3) per-ten      | +0.0080/ <b>7.45</b>  | +0.0068 / 7.45          | +0.0091 / 7.51 | +0.0088 / 7.48 | +0.0086 / <b>7.45</b>    | _                      |

<span id="page-15-2"></span>Table 11. Matched-rotation compounding on 9B 16k: offline SmoothQuant ( $\alpha=0.5$ ), static activation calibration, and online Hadamard rotations ( $\Delta$ CE in nat on 16 validation sequences, 65,476 tokens, disjoint from 8-sequence calibration). SmoothQuant folded migrates scales offline into unfused norms and linears with zero runtime hooks; unquantized KL  $\leq 1.02 \times 10^{-3}$  on Baseline and HadaSmooth arms and  $\leq 1.29 \times 10^{-3}$  across all five arms. Online-H variants add Kronecker transforms on SwiGLU MLP down-projections alone, keeping folded  $W_{\text{deploy}}$  on HadaSmooth, or on all linear inputs for Full Online H. Best value per column in **bold**.

| Arm                      | Quantization method                                                                                                                                                        | Lin W8A8 dyn                                | Lin W8A8 static                             | Lin W8A4 tok                                   | All W8A8 dyn                         | All W8A8 static                             |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------|---------------------------------------------|------------------------------------------------|--------------------------------------|---------------------------------------------|
| Baseline                 | $ \begin{array}{l} {\rm Standalone~(unfused)} \\ {\rm + SmoothQuant~}(\alpha=0.5, {\rm folded}) \\ {\rm + MLP\text{-}Down~Online~}H \\ {\rm + Full~Online~}H \end{array} $ | +0.896 $+0.183$ $+0.086$ $+0.082$           | +0.735 $+0.061$ $+0.222$ $+0.126$           | +0.921<br>+0.350<br>+0.859<br><b>+0.067</b>    | +1.704 $+0.853$ $+0.802$ $+0.778$    | +1.581<br>+0.707<br>+0.188<br>+0.210        |
| Base + Frozen- $\gamma$  | Standalone + SmoothQuant ( $\alpha = 0.5$ , folded)                                                                                                                        | $+0.351 \\ +0.149$                          | $+0.357 \\ +0.041$                          | $+0.441 \\ +0.227$                             | $+0.569 \\ +0.355$                   | $+0.643 \\ +0.244$                          |
| Stop-Grad Mean           | Standalone + SmoothQuant ( $\alpha = 0.5$ , folded)                                                                                                                        | $+0.585 \\ +0.142$                          | $+0.587 \\ +0.073$                          | $+0.470 \\ +0.197$                             | +0.694<br>+0.203                     | +0.705<br>+0.135                            |
| HadaSmooth               | Folded + SmoothQuant ( $\alpha=0.5$ , folded) + MLP-Down Online $H$ (head folded) + Full Online $H^{\ddagger}$                                                             | +0.232<br>+0.122<br><b>+0.027</b><br>+0.034 | +0.244<br>+0.039<br><b>+0.025</b><br>+0.108 | $+0.194$ $+0.162$ $+0.093$ $+1.461^{\ddagger}$ | +0.294<br>+0.179<br>+0.076<br>+0.082 | +0.315<br>+0.091<br><b>+0.037</b><br>+0.117 |
| Hada. + Frozen- $\gamma$ | Folded + SmoothQuant ( $\alpha=0.5$ , folded) + Full Online $H^{\ddagger}$                                                                                                 | +0.234 $+0.120$ $+0.031$                    | +0.241<br>+0.038<br>+0.030                  | +0.160 $+0.154$ $+0.082$                       | +0.270<br>+0.150<br>+ <b>0.058</b>   | +0.283<br>+0.067<br>+0.038                  |

 $<sup>^{\</sup>ddagger}$  In Full Online H on HadaSmooth, inserting an online rotation at the head input undoes the folded transform and maps the head activation back onto rotated channel 862 at +1.461 nat under W8A4, whereas **Hada.** + **Frozen-** $\gamma$  has already dissolved channel 862 by  $34\times$  and MLP-Down Online H keeps  $W_{\text{deploy}}$  folded at +0.093 nat W8A4 and +0.037 nat static All-W8A8.

<span id="page-15-0"></span>Table 12. Paired 64-sequence bf16  $\Delta$ CE vs. Baseline at 16k steps (nat, negative favors intervention). All three HadaSmooth / Frozen- $\gamma$  95% CIs span zero, whereas Stop-Grad Mean is strictly positive.

| Arm minus Baseline (16k)      | Paired $\Delta CE$ | 95%Bootstrap CI      | Pos 0   | Pos 1–15 | Pos 16-127 | Pos 128–1023 | Pos 1024+ |
|-------------------------------|--------------------|----------------------|---------|----------|------------|--------------|-----------|
| Baseline + Frozen- $\gamma$   | +0.00077           | [-0.00130, +0.00281] | -0.0125 | +0.0075  | -0.0020    | -0.0014      | +0.0037   |
| HadaSmooth                    | +0.00190           | [-0.00046, +0.00434] | -0.0252 | -0.0002  | -0.0014    | -0.0015      | +0.0066   |
| HadaSmooth + Frozen- $\gamma$ | +0.00146           | [-0.00098, +0.00408] | -0.0064 | -0.0209  | -0.0017    | +0.0012      | +0.0033   |
| Stop-Grad Mean                | +0.00350           | [+0.00111, +0.00594] | +0.0296 | -0.0172  | -0.0034    | +0.0022      | +0.0072   |

<span id="page-16-0"></span>Table 13. Complete 41-row  $\times$  8-task 9B 16k zero-shot accuracy matrix (lm-evaluation-harness, 0-shot, %). Covers all 13 deployment variants and 5 precision modes across 328/328 finite cells using limit=None and the DeepSeek-V3 tokenizer. Perbenchmark LAMBADA perplexity and 3-task standard-error breakdowns appear in Tables 14–15, where all 84 overlapping cells match to  $\max |\Delta| = 0.000$ . Composition invariance checks for SQ + MLP-Down H pass cleanly at unquantized bf16 KL =  $1.35 \times 10^{-3}$  for both Baseline and HadaSmooth, below the  $5 \times 10^{-3}$  threshold.

| Variant                 | Mode       | 8-Task | LAMB  | ARCC  | ARCE  | Hella | WinoG | PIQA  | BoolQ | OBQA  |
|-------------------------|------------|--------|-------|-------|-------|-------|-------|-------|-------|-------|
| Base Standalone         | bf16       | 61.58  | 66.54 | 43.94 | 72.43 | 66.26 | 60.93 | 76.22 | 66.54 | 39.80 |
| Base Standalone         | Res I8 (d) | 51.28  | 30.95 | 35.24 | 64.18 | 57.14 | 57.38 | 70.51 | 63.24 | 31.60 |
| Base Standalone         | W8A8 (d)   | 53.85  | 41.61 | 40.36 | 69.11 | 57.56 | 56.35 | 71.60 | 59.05 | 35.20 |
| Base Standalone         | W8A8 (s)   | 49.70  | 30.95 | 37.37 | 65.66 | 50.50 | 55.88 | 70.18 | 55.23 | 31.80 |
| Base Standalone         | W8A4 (t)   | 47.04  | 13.22 | 37.97 | 61.95 | 56.51 | 54.30 | 69.70 | 49.69 | 33.00 |
| Frozen- $\gamma$        | bf16       | 62.18  | 67.28 | 44.45 | 71.46 | 66.78 | 62.19 | 77.26 | 68.20 | 39.80 |
| Frozen- $\gamma$        | W8A8 (d)   | 54.22  | 44.73 | 41.72 | 69.36 | 54.39 | 53.12 | 72.80 | 61.47 | 36.20 |
| Stop-Grad               | bf16       | 61.87  | 66.76 | 44.88 | 71.63 | 66.49 | 62.35 | 76.82 | 64.86 | 41.20 |
| Stop-Grad               | W8A8 (d)   | 51.73  | 40.09 | 33.96 | 62.71 | 54.13 | 55.01 | 72.58 | 59.54 | 35.80 |
| Hada. Fold              | bf16       | 61.28  | 67.15 | 45.14 | 70.37 | 66.55 | 61.17 | 76.12 | 63.55 | 40.20 |
| Hada. Fold              | Res I8 (d) | 59.78  | 56.74 | 44.11 | 70.62 | 65.57 | 61.64 | 75.46 | 64.68 | 39.40 |
| Hada. Fold              | W8A8 (d)   | 56.01  | 51.81 | 41.98 | 66.33 | 59.33 | 55.88 | 74.05 | 58.47 | 40.20 |
| Hada. Fold              | W8A8 (s)   | 55.04  | 49.43 | 41.04 | 67.05 | 58.07 | 57.30 | 73.88 | 55.99 | 37.60 |
| Hada. Fold              | W8A4 (t)   | 55.54  | 47.41 | 40.10 | 67.59 | 63.21 | 58.80 | 74.54 | 52.66 | 40.00 |
| Hada.+Frz-γ             | bf16       | 61.89  | 66.70 | 44.97 | 69.65 | 66.36 | 64.48 | 76.39 | 66.54 | 40.00 |
| Hada.+Frz-γ             | Res I8 (d) | 60.73  | 60.26 | 44.03 | 70.12 | 66.01 | 63.93 | 76.39 | 66.15 | 39.00 |
| Hada.+Frz-γ             | W8A8 (d)   | 55.64  | 52.16 | 39.76 | 66.54 | 58.65 | 56.91 | 73.50 | 60.83 | 36.80 |
| Hada.+Frz-γ             | W8A8 (s)   | 55.07  | 50.53 | 38.74 | 65.24 | 57.08 | 59.19 | 73.23 | 58.72 | 37.80 |
| Hada.+Frz- $\gamma$     | W8A4 (t)   | 56.25  | 53.31 | 40.53 | 66.46 | 63.19 | 56.67 | 73.29 | 57.55 | 39.00 |
| Base+SQ                 | W8A8 (d)   | 58.48  | 52.86 | 43.86 | 70.88 | 64.28 | 59.51 | 75.24 | 61.04 | 40.20 |
| Base+SQ                 | W8A8 (s)   | 59.83  | 55.40 | 44.45 | 71.46 | 65.51 | 60.22 | 75.95 | 65.44 | 40.20 |
| Base+SQ                 | W8A4 (t)   | 53.68  | 40.27 | 39.59 | 64.56 | 61.82 | 54.46 | 72.63 | 57.89 | 38.20 |
| Hada.+SO                | W8A8 (d)   | 59.16  | 59.81 | 43.52 | 69.65 | 64.09 | 59.35 | 76.28 | 59.39 | 41.20 |
| Hada.+SQ                | W8A8 (s)   | 60.45  | 63.75 | 44.71 | 69.82 | 65.53 | 60.38 | 76.66 | 62.11 | 40.60 |
| Hada.+SQ                | W8A4 (t)   | 56.99  | 54.96 | 40.53 | 66.37 | 63.69 | 60.77 | 74.59 | 56.18 | 38.80 |
| Hada.+Frz-γ+SQ          | W8A8 (d)   | 59.65  | 60.10 | 42.83 | 68.31 | 64.60 | 62.43 | 76.22 | 62.87 | 39.80 |
| Hada.+Frz-γ+SQ          | W8A8 (s)   | 60.56  | 63.36 | 42.32 | 69.82 | 65.67 | 62.04 | 76.28 | 65.20 | 39.80 |
| Hada.+Frz- $\gamma$ +SQ | W8A4 (t)   | 57.11  | 53.83 | 41.64 | 67.09 | 64.00 | 59.98 | 73.56 | 58.99 | 37.80 |
| Base+MLP-Down           | W8A8 (d)   | 60.10  | 59.89 | 43.00 | 71.59 | 65.47 | 60.85 | 76.06 | 65.93 | 38.00 |
| Base+MLP-Down           | W8A8 (s)   | 59.96  | 58.30 | 43.69 | 70.08 | 66.03 | 61.88 | 76.12 | 65.38 | 38.20 |
| Base+MLP-Down           | W8A4 (t)   | 47.93  | 13.86 | 38.14 | 64.31 | 57.66 | 53.35 | 69.70 | 52.84 | 33.60 |
| Hada.+MLP-Down          | W8A8 (d)   | 61.15  | 65.73 | 44.37 | 70.33 | 65.84 | 62.35 | 77.31 | 62.45 | 40.80 |
| Hada.+MLP-Down          | W8A8 (s)   | 61.18  | 65.26 | 44.80 | 71.55 | 66.34 | 61.64 | 77.20 | 62.66 | 40.00 |
| Hada.+MLP-Down          | W8A4 (t)   | 58.12  | 60.14 | 43.00 | 68.39 | 64.47 | 56.83 | 73.72 | 58.84 | 39.60 |
| Base+SQ+MLP-Down        | W8A8 (s)   | 61.48  | 64.86 | 44.88 | 71.21 | 66.65 | 61.72 | 76.22 | 66.51 | 39.80 |
| Base+SQ+MLP-Down        | W8A4 (t)   | 55.20  | 45.72 | 39.08 | 67.38 | 61.91 | 58.56 | 71.82 | 60.09 | 37.00 |
| Hada.+SQ+MLP-Down       | W8A8 (s)   | 61.28  | 65.98 | 44.80 | 71.34 | 66.26 | 61.25 | 76.33 | 63.46 | 40.80 |
| Hada.+SQ+MLP-Down       | W8A4 (t)   | 59.02  | 62.25 | 42.32 | 69.23 | 64.11 | 59.43 | 74.48 | 60.12 | 40.20 |
| Base+Full H             | W8A8 (d)   | 60.31  | 60.16 | 43.34 | 71.17 | 65.48 | 62.67 | 76.01 | 66.27 | 37.40 |
| Base+Full H             | W8A8 (s)   | 59.73  | 59.21 | 43.26 | 71.17 | 64.62 | 60.93 | 75.84 | 64.19 | 38.60 |
| Base+Full H             | W8A4 (t)   | 59.48  | 62.39 | 41.72 | 69.74 | 64.38 | 58.72 | 74.92 | 64.37 | 39.60 |

Uniform  $SE_8 = \pm 0.43\%-0.44\%$ . Hada. = HadaSmooth. Under W8A8 (s) + SQ + MLP-Down H, Base at 61.48% and Hada. at 61.28% both saturate within 1 SE of their bf16 ceilings at 61.58% and 61.28%, while Hada. leads W8A4 (t) by +3.82 pp from 55.20% to 59.02%. Because 4-stream hyper-connection gates and trainable sandwich post-norms block offline residual-rotation folding, full linear coverage requires 215 online ops.

<span id="page-17-1"></span>*Table 14.* Per-benchmark 9B 16k zero-shot downstream accuracy (**lm-evaluation-harness**, 0-shot). Expands Table [4](#page-6-1) across LAMBADA OpenAI with 5,153 examples for accuracy and PPL, ARC-Challenge with 1,172 normalized accuracy, and HellaSwag with 10,042 normalized accuracy. Per-task standard errors across all rows are LAMBADA ±0.47–0.70 pp, ARC-Challenge ±1.38–1.45 pp, and HellaSwag ±0.47–0.50 pp; 3-task average SEs are shown explicitly. Best per mode in bold.

| Precision mode           | Benchmark           | Baseline      | Base + Frozen-γ | Stop-Grad Mean | HadaSmooth (folded) | Hada. + Frozen-γ (folded) |
|--------------------------|---------------------|---------------|-----------------|----------------|---------------------|---------------------------|
| bf16 (reference)         | LAMBADA acc (PPL ↓) | 66.54 (4.58)  | 67.28 (4.47)    | 66.76 (4.60)   | 67.15 (4.54)        | 66.70 (4.50)              |
|                          | ARC-Challenge       | 43.94         | 44.45           | 44.88          | 45.14               | 44.97                     |
|                          | HellaSwag           | 66.26         | 66.78           | 66.49          | 66.55               | 66.36                     |
|                          | 3-Task Average ↑    | 58.92 ± 0.55  | 59.50 ± 0.55    | 59.38 ± 0.55   | 59.61 ± 0.55        | 59.34 ± 0.55              |
| Res INT8 (per-tensor)    | LAMBADA acc (PPL ↓) | 30.95 (34.58) | 59.75 (6.47)    | 60.41 (5.90)   | 56.74 (7.01)        | 60.26 (5.96)              |
|                          | ARC-Challenge       | 35.24         | 42.06           | 43.09          | 44.11               | 44.03                     |
|                          | HellaSwag           | 57.14         | 64.36           | 65.25          | 65.57               | 66.01                     |
|                          | 3-Task Average ↑    | 41.11 ± 0.54  | 55.39 ± 0.56    | 56.25 ± 0.56   | 55.48 ± 0.56        | 56.77 ± 0.56              |
| Linear W8A8 (per-tensor) | LAMBADA acc (PPL ↓) | 42.19 (17.06) | 44.73 (13.68)   | 40.09 (16.79)  | 51.93 (8.32)        | 52.16 (8.40)              |
|                          | ARC-Challenge       | 40.44         | 41.72           | 33.96          | 39.16               | 39.76                     |
|                          | HellaSwag           | 57.43         | 54.39           | 54.13          | 59.47               | 58.65                     |
|                          | 3-Task Average ↑    | 46.69 ± 0.56  | 46.95 ± 0.56    | 42.73 ± 0.54   | 50.19 ± 0.55        | 50.19 ± 0.55              |
| Linear W8A4 (per-token)  | LAMBADA acc (PPL ↓) | 13.22 (421.4) | 29.79 (49.44)   | 46.65 (12.27)  | 47.41 (10.02)       | 53.31 (7.97)              |
|                          | ARC-Challenge       | 37.97         | 39.68           | 39.76          | 40.10               | 40.53                     |
|                          | HellaSwag           | 56.51         | 61.02           | 62.71          | 63.21               | 63.19                     |
|                          | 3-Task Average ↑    | 35.90 ± 0.52  | 43.50 ± 0.55    | 49.71 ± 0.55   | 50.24 ± 0.55        | 52.34 ± 0.56              |

<span id="page-17-0"></span>*Table 15.* Matched-rotation 9B 16k zero-shot downstream accuracy (**lm-evaluation-harness**, 0-shot, disjoint 8-sequence static calibration). Supplements Table [14](#page-17-1) for unfused TE modules, SmoothQuant folded with zero runtime hooks, and online Hadamard rotations comparing Full Online H on Baseline against MLP-Down Online H keeping folded Wdeploy on HadaSmooth. Unfused reference checks match fused Table [14](#page-17-1) within ≤ 0.85 pp at 46.51% versus 46.69% on Baseline and 51.04% versus 50.19% on HadaSmooth. Best per precision mode in bold.

| Precision mode             | Arm              | Method                    | LAMBADA acc (PPL ↓) | ARC-Chal. | HellaSwag | 3-Task Avg ↑ |
|----------------------------|------------------|---------------------------|---------------------|-----------|-----------|--------------|
|                            | Baseline         | Standalone (unfused ref.) | 41.61 (17.32)       | 40.36     | 57.56     | 46.51 ± 0.55 |
|                            | HadaSmooth       | Folded (unfused ref.)     | 51.81 (8.37)        | 41.98     | 59.33     | 51.04 ± 0.56 |
|                            | Baseline         | + SmoothQuant (folded)    | 52.86 (8.74)        | 43.86     | 64.28     | 53.67 ± 0.56 |
| Lin W8A8 (per-ten, dyn)    | HadaSmooth       | + SmoothQuant (folded)    | 59.81 (5.89)        | 43.52     | 64.09     | 55.81 ± 0.56 |
|                            | Hada. + Frozen-γ | + SmoothQuant (folded)    | 60.10 (5.85)        | 42.83     | 64.60     | 55.84 ± 0.56 |
|                            | Baseline         | + Full Online H           | 60.16 (6.33)        | 43.34     | 65.48     | 56.33 ± 0.56 |
|                            | HadaSmooth       | + MLP-Down Online H       | 65.73 (4.82)        | 44.37     | 65.84     | 58.65 ± 0.55 |
|                            | Baseline         | Standalone                | 30.95 (39.80)       | 37.37     | 50.50     | 39.61 ± 0.54 |
|                            | HadaSmooth       | Folded                    | 49.43 (9.50)        | 41.04     | 58.07     | 49.51 ± 0.56 |
|                            | Hada. + Frozen-γ | Folded                    | 50.53 (9.23)        | 38.74     | 57.08     | 48.78 ± 0.55 |
|                            | Baseline         | + SmoothQuant (folded)    | 55.40 (7.53)        | 44.45     | 65.51     | 55.12 ± 0.56 |
| Lin W8A8 (per-ten, static) | HadaSmooth       | + SmoothQuant (folded)    | 63.75 (5.19)        | 44.71     | 65.53     | 58.00 ± 0.56 |
|                            | Hada. + Frozen-γ | + SmoothQuant (folded)    | 63.36 (5.26)        | 42.32     | 65.67     | 57.12 ± 0.55 |
|                            | Baseline         | + Full Online H           | 59.21 (6.78)        | 43.26     | 64.62     | 55.70 ± 0.56 |
|                            | HadaSmooth       | + MLP-Down Online H       | 65.26 (4.88)        | 44.80     | 66.34     | 58.80 ± 0.56 |
|                            | Baseline         | + SmoothQuant (folded)    | 40.27 (14.93)       | 39.59     | 61.82     | 47.23 ± 0.55 |
|                            | HadaSmooth       | + SmoothQuant (folded)    | 54.96 (7.21)        | 40.53     | 63.69     | 53.06 ± 0.55 |
| Lin W8A4 (per-tok)         | Hada. + Frozen-γ | + SmoothQuant (folded)    | 53.83 (7.55)        | 41.64     | 64.00     | 53.16 ± 0.56 |
|                            | Baseline         | + Full Online H           | 62.39 (5.60)        | 41.72     | 64.38     | 56.16 ± 0.55 |
|                            | HadaSmooth       | + MLP-Down Online H       | 60.14 (6.03)        | 43.00     | 64.47     | 55.87 ± 0.56 |

<span id="page-18-0"></span>*Table 16.* Complete 15-arm 3B-A0.5B standard MoE training telemetry (10.0B FineWeb-Edu tokens/arm, DP= 8, EP= 8). All 15 arms finish 9,536/9,536 steps with zero skipped or NaN iterations, 16/16 routers in AdamW, and FP32/FP64 EMA buffers. Steadystate median ms/step and ktok/s are averaged over steps ≥ 1,000; telemetry scalars are logged at step 9,500.

| Regime         | Arm           | Val    | Test   | Train  | Load  | Dead% | ComMode | rσ1    | ∥bdyn∥∞ | Lag    | ms     | ktok/s |
|----------------|---------------|--------|--------|--------|-------|-------|---------|--------|---------|--------|--------|--------|
| No-Aux         | Baseline      | 2.2670 | 2.2713 | 2.3199 | 5.180 | 4.79  | 0.27967 | 0.2970 | —       | —      | 2443.3 | 429.2  |
| No-Aux         | + Learn. Bias | 2.2676 | 2.2717 | 2.3202 | 5.065 | 5.18  | 0.28188 | 0.2980 | —       | —      | 2453.0 | 427.5  |
| No-Aux         | + Router H    | 2.2672 | 2.2713 | 2.3197 | 4.540 | 3.91  | 0.29286 | 0.2945 | —       | —      | 2430.6 | 431.4  |
| No-Aux         | Batch-Mean    | 2.2696 | 2.2736 | 2.3227 | 2.369 | 0.10  | 0.00000 | 0.0984 | —       | —      | 2257.9 | 464.4  |
| No-Aux         | +Router EMA   | 2.2691 | 2.2734 | 2.3221 | 2.710 | 0.00  | 0.00033 | 0.0858 | —       | 0.0341 | 2362.5 | 443.8  |
| 1-Shared+Top-7 | Base (no aux) | 2.2618 | 2.2660 | 2.3140 | 3.926 | 2.34  | 0.29600 | 0.2886 | —       | —      | 2338.7 | 448.4  |
| 1-Shared+Top-7 | +Router EMA   | 2.2628 | 2.2671 | 2.3149 | 2.599 | 0.10  | 0.00033 | 0.0806 | —       | 0.0307 | 2239.7 | 468.2  |
| Switch         | Baseline      | 2.2757 | 2.2799 | 2.3294 | 1.097 | 0.00  | 0.30032 | 0.2890 | —       | —      | 2141.9 | 489.6  |
| Switch         | +Router EMA   | 2.2754 | 2.2796 | 2.3292 | 1.142 | 0.00  | 0.00040 | 0.0748 | —       | 0.0315 | 2209.3 | 474.6  |
| Switch         | Hada.         | 2.2712 | 2.2753 | 2.3241 | 1.099 | 0.00  | 0.27093 | 0.2634 | —       | —      | 2141.7 | 489.6  |
| Switch         | Hada.+EMA     | 2.2699 | 2.2740 | 2.3233 | 1.156 | 0.00  | 0.00039 | 0.0712 | —       | 0.0305 | 2212.0 | 474.0  |
| Sig.+ALF       | Baseline      | 2.2606 | 2.2647 | 2.3133 | 1.084 | 0.00  | 0.31641 | 0.2882 | 0.960   | —      | 2144.8 | 488.9  |
| Sig.+ALF       | +Router EMA†  | 2.2770 | 2.2811 | 2.3364 | 1.314 | 0.00  | 0.00052 | 0.0710 | 1.470   | 0.0149 | 2216.3 | 473.1  |
| Sig.+ALF       | Hada.         | 2.2595 | 2.2638 | 2.3122 | 1.075 | 0.00  | 0.28367 | 0.2637 | 0.945   | —      | 2160.4 | 485.4  |
| Sig.+ALF       | Hada.+EMA†    | 2.2753 | 2.2794 | 2.3349 | 1.324 | 0.00  | 0.00052 | 0.0672 | 1.549   | 0.0145 | 2206.8 | 475.2  |

Hada. = HadaSmooth; Sig.+ALF = Sigmoid+ALF; Batch-Mean = oracle control; Com.-Mode = router ∥Gcm∥ 2 <sup>F</sup> /∥G∥ 2 F . †Zero-mean centering applied to non-invariant Sigmoid+ALF triggers collapse (Proposition [2\)](#page-2-2). Val/Test logged at step 9,536, Train/telemetry at step 9,500.

<span id="page-18-2"></span>*Table 17.* Router weight and logit statistics at step 9,536 across Sigmoid+ALF and Switch Softmax+Aux 2 × 2 factorials (1,024 real tokens; Hada. = HadaSmooth). Weight-geometry columns (∥Wr∥<sup>F</sup> , Row%, cos, bdyn) average all 16 layers matching Figure [4c](#page-6-3), while activation columns ∥µ∥<sup>2</sup> through H(˜g) report L2–L16 means. Under zero-mean centering, Sigmoid+ALF collapses to 59.7%– 60.8% row-mean weight share with uniform upward bdyn drift at within-layer per-expert divergence fraction Pra̸=b[|bdyn,a − bdyn,b| ≥ 1.0] = 0.0%, whereas Softmax stays near isotropic at 1.98%–2.95%.

| Regime         | Arm                   | Test/Val      | ∥Wr∥F Row% |      | cos                | ∥µ∥2 | w⊤e<br>µ | zeff [p05,p95]                                       |   | SNR Mid/High (%) | βeff  | bdyn (Mean/Max/Span)      |
|----------------|-----------------------|---------------|------------|------|--------------------|------|----------|------------------------------------------------------|---|------------------|-------|---------------------------|
| Sig.+ALF Base  |                       | 2.2647/2.2606 | 8.95       |      | 13.88 +0.127 15.97 |      | −3.10    | −3.10 [−5.24, −0.16] 4.55                            |   | 9.9/0.6          |       | 0.559 +0.295/+0.960/0.155 |
|                | Sig.+ALF +Router EMA† | 2.2811/2.2770 | 13.06      |      |                    |      |          | 59.74 +0.594 39.28 −41.33† −0.22 [−3.17, +4.93] 0.20 |   | 28.1/7.3         |       | 0.384 +0.851/+1.482/0.116 |
| Sig.+ALF Hada. |                       | 2.2638/2.2595 | 8.91       |      | 14.52 +0.134 15.93 |      | −3.11    | −3.11 [−5.28, −0.12] 4.47                            |   | 9.4/0.6          |       | 0.553 +0.275/+0.949/0.155 |
|                | Sig.+ALF Hada.+EMA†   | 2.2794/2.2753 | 12.97      |      |                    |      |          | 60.82 +0.606 41.03 −43.27† −0.19 [−3.20, +5.24] 0.20 |   | 28.0/7.1         |       | 0.386 +0.857/+1.557/0.127 |
| Switch         | Base                  | 2.2799/2.2757 | 3.87       | 2.94 | +0.015 16.73       |      | +0.60    | +0.60 [−0.69, +1.99] 6.67                            |   | —                | 1.000 | —                         |
| Switch         | +Router EMA           | 2.2796/2.2754 | 4.12       | 1.98 | +0.007 18.56       |      | +0.00    | +0.01 [−1.07, +1.42] 10.0                            |   | —                | 1.000 | —                         |
| Switch         | Hada.                 | 2.2753/2.2712 | 3.80       | 2.95 | +0.015             | —    | +0.50‡   | —                                                    | — | —                | 1.000 | —                         |
| Switch         | Hada.+EMA             | 2.2740/2.2699 | 4.01       | 2.00 | +0.007             | —    | −0.03‡   | —                                                    | — | —                | 1.000 | —                         |

<sup>†</sup>All-16-layer mean <sup>w</sup>⊤<sup>e</sup> <sup>µ</sup> is <sup>−</sup>38.<sup>45</sup> for +Router EMA and <sup>−</sup>40.<sup>31</sup> for Hada.+EMA. ‡Cross-arm/all-16L probe cache. Normalized routing entropy <sup>H</sup>(˜g)/ log 8: Sigmoid+ALF 0.9315 / 0.9721 / 0.9327 / 0.9725; Switch 0.9211 / 0.9153. Column Mid/High (%) gives sigmoid [0.25, 0.75] and > 0.9 fractions.

<span id="page-18-1"></span>*Table 18.* Complete 8-arm × 2-mode × 8-task 3B-A0.5B zero-shot accuracy matrix (**lm-evaluation-harness**, 0-shot, %). All 128/128 cells evaluate full benchmark splits with limit=None. Hada. + Sig.+ALF achieves the best 3B score at 47.92% bf16, while Hada.+EMA leads Switch Softmax+Aux at 47.22%. In 10B-token standard Pre-RMSNorm 3B MoE without 9B's 134B-token 4-stream hyper-connections and sandwich post-norms, RMSNorm-shielded W8A8s ∆CE is already mild and tied at +0.086 versus +0.088 and +0.124 versus +0.121 nat in Table [19a](#page-19-1). Consequently, 0.5–0.9 pp 8-task mean shifts fall within ∼ 1.5× two-arm SE<sup>8</sup> discretization noise, while residual- and head-coupled Res-I8, All-W8A8, and W8A4 ∆CE drop 1.5–6.4×.

| Regime   | Arm          | Mode  | 8-Task | ∆pp   | LAMB  | ARCC  | ARCE  | Hella | WinoG | PIQA  | BoolQ | OBQA  |
|----------|--------------|-------|--------|-------|-------|-------|-------|-------|-------|-------|-------|-------|
| Sig.+ALF | Baseline     | bf16  | 47.73  | —     | 36.72 | 29.44 | 55.47 | 43.40 | 52.25 | 68.55 | 61.44 | 34.60 |
| Sig.+ALF | Baseline     | W8A8s | 46.38  | -1.36 | 28.45 | 30.38 | 55.35 | 42.55 | 54.14 | 66.92 | 59.63 | 33.60 |
| Sig.+ALF | +Router EMA† | bf16  | 47.19  | —     | 36.46 | 30.29 | 51.73 | 42.68 | 54.06 | 68.50 | 60.61 | 33.20 |
| Sig.+ALF | +Router EMA† | W8A8s | 45.25  | -1.94 | 28.39 | 29.95 | 53.11 | 42.04 | 52.09 | 66.59 | 56.85 | 33.00 |
| Sig.+ALF | Hada.        | bf16  | 47.92  | —     | 36.25 | 29.95 | 55.93 | 43.06 | 52.96 | 68.55 | 62.23 | 34.40 |
| Sig.+ALF | Hada.        | W8A8s | 45.88  | -2.04 | 30.60 | 28.50 | 54.59 | 42.70 | 51.85 | 66.54 | 59.05 | 33.20 |
| Sig.+ALF | Hada.+EMA†   | bf16  | 47.46  | —     | 35.47 | 29.44 | 53.45 | 42.93 | 53.99 | 67.68 | 61.31 | 35.40 |
| Sig.+ALF | Hada.+EMA†   | W8A8s | 45.67  | -1.79 | 28.12 | 30.72 | 54.25 | 41.45 | 51.62 | 65.61 | 57.98 | 35.60 |
| Switch   | Baseline     | bf16  | 47.21  | —     | 35.30 | 29.18 | 55.51 | 41.96 | 52.96 | 67.30 | 60.28 | 35.20 |
| Switch   | Baseline     | W8A8s | 46.35  | -0.87 | 29.56 | 30.20 | 54.50 | 42.24 | 55.01 | 66.43 | 58.62 | 34.20 |
| Switch   | +Router EMA  | bf16  | 47.12  | —     | 35.67 | 29.52 | 53.66 | 42.43 | 52.25 | 67.85 | 61.01 | 34.60 |
| Switch   | +Router EMA  | W8A8s | 45.68  | -1.44 | 28.76 | 28.92 | 52.99 | 42.32 | 52.25 | 68.01 | 59.02 | 33.20 |
| Switch   | Hada.        | bf16  | 47.16  | —     | 36.21 | 29.01 | 53.70 | 42.49 | 53.35 | 67.95 | 61.53 | 33.00 |
| Switch   | Hada.        | W8A8s | 45.79  | -1.37 | 28.84 | 29.18 | 53.75 | 42.40 | 52.25 | 65.89 | 59.79 | 34.20 |
| Switch   | Hada.+EMA    | bf16  | 47.22  | —     | 36.08 | 28.50 | 53.58 | 42.62 | 53.04 | 68.01 | 60.37 | 35.60 |
| Switch   | Hada.+EMA    | W8A8s | 45.42  | -1.81 | 29.05 | 29.69 | 52.78 | 42.61 | 51.93 | 65.51 | 59.17 | 32.60 |

Uniform SE<sup>8</sup> = ±0.43% across all rows; † zero-centered Sigmoid+ALF; Hada. = HadaSmooth.

<span id="page-19-1"></span>Table 19. Offline 15-arm 3B-A0.5B probes (65,520 tokens/arm; Hada. = HadaSmooth): (a) dominant residual channel, 5-mode PTQ  $\Delta$ CE, and exact fold checks; (b) RoPE attention common-mode gradient share, routing mutual information, and router PTQ flip rates. Exact offline folding holds router logit error  $\leq 5.68 \times 10^{-14}$  and bf16 Hadamard KL  $\leq 6.09 \times 10^{-5}$  across all arms.

| (              | a) Dominant resid        | lual channe | l, basis spli    | t, 5-mode          | PTQ +                  | - $\Delta CE$ (no     | at); perce | ntages or | nit %; <sup>†</sup> ze | ro-centere  | ed Sigmoi  | d+ALF;     | exact fold che       | cks    |                        |
|----------------|--------------------------|-------------|------------------|--------------------|------------------------|-----------------------|------------|-----------|------------------------|-------------|------------|------------|----------------------|--------|------------------------|
| Regime         | Arm                      | Norm T1     | $\max  x $       | $\gamma_{\rm min}$ | $\mu_{\mathrm{res},1}$ | $\mu_{\text{head},1}$ | BF16       | Res-I8    | W8A8d                  | W8A8s       | W8A4       | All-8/8    | Fold                 |        | KL                     |
| No-Aux         | Baseline                 | 17.90       | 262.98           | 0.4824             | 18.78                  | 50.21                 | 2.3380     | 0.0338    | 0.0546                 | 0.0863      | 0.1120     | 0.0926     | 0                    |        | _                      |
| No-Aux         | +Bias                    | 18.00       | 263.97           | 0.5039             | 20.72                  | 48.92                 | 2.3394     | 0.0358    | 0.0590                 | 0.0917      | 0.1186     | 0.1028     | 0                    |        | _                      |
| No-Aux         | +Router H                | 6.78        | 179.11           | 0.5508             | 8.03                   | 47.58                 | 2.3394     | 0.0084    | 0.0523                 | 0.0711      | 0.0909     | 0.0659     | $2.66 \times 10^{-}$ | 15     | _                      |
| No-Aux         | Batch-Mean               | 18.05       | 253.59           | 0.4844             | 18.99                  | 48.62                 | 2.3648     | 0.0283    | 0.0543                 | 0.1027      | 0.1100     | 0.0882     | 0                    |        | _                      |
| No-Aux         | +Router EMA              | 16.58       | 250.95           | 0.5078             | 18.54                  | 48.24                 | 2.3430     | 0.0303    | 0.0571                 | 0.1075      | 0.1091     | 0.0995     | $5.33 \times 10^{-}$ | 15     | _                      |
| 1-Shared+Top-7 | Base                     | 10.67       | 272.53           | 0.5820             | 16.47                  | 46.75                 | 2.3326     | 0.0183    | 0.0417                 | 0.0832      | 0.1019     | 0.0659     | 0                    |        | _                      |
| 1-Shared+Top-7 | +Router EMA              | 14.48       | 270.97           | 0.5273             | 16.04                  | 46.78                 | 2.3335     | 0.0146    | 0.0461                 | 0.1096      | 0.1153     | 0.0648     | $7.11 \times 10^{-}$ | 15     | _                      |
| Switch         | Baseline                 | 17.67       | 247.86           | 0.5352             | 21.89                  | 48.61                 | 2.3432     | 0.0259    | 0.0713                 | 0.1244      | 0.1145     | 0.1184     | 0                    |        | _                      |
| Switch         | +Router EMA              | 17.91       | 249.23           | 0.6719             | 27.53                  | 36.84                 | 2.3467     | 0.0245    | 0.0786                 | 0.1363      | 0.1315     | 0.1163     | $5.33 \times 10^{-}$ | 15     | _                      |
| Switch         | Hada.                    | 9.78        | 198.44           | 0.2207             | 2.35                   | 50.91                 | 2.3406     | 0.0172    | 0.0666                 | 0.1135      | 0.0752     | 0.0975     | 0                    |        | $5.090 \times 10^{-5}$ |
| Switch         | Hada.+EMA                | 3.53        | 129.73           | 0.5469             | 2.58                   | 34.76                 | 2.3392     | 0.0081    | 0.0643                 | 0.1212      | 0.0687     | 0.0800     | $7.11 \times 10^{-}$ | 15     | $5.034 \times 10^{-5}$ |
| Sig.+ALF       | Baseline                 | 16.26       | 511.75           | 0.4121             | 15.19                  | 52.07                 | 2.3304     | 0.0521    | 0.0630                 | 0.0859      | 0.0983     | 0.1445     | 0                    |        | _                      |
| Sig.+ALF       | +Router EMA <sup>†</sup> | 2.33        | 687.78           | 0.9492             | 1.00                   | 55.09                 | 2.3462     | 0.0832    | 0.1840                 | 0.1892      | 0.1216     | 0.4190     | $5.68 \times 10^{-}$ | 14     | _                      |
| Sig.+ALF       | Hada.                    | 5.48        | 264.00           | 0.2852             | 2.71                   | 52.99                 | 2.3313     | 0.0082    | 0.0613                 | 0.0875      | 0.0645     | 0.0769     | 0                    | ļ      | $5.012 \times 10^{-5}$ |
| Sig.+ALF       | Hada.+EMA <sup>†</sup>   | 0.61        | 213.64           | 0.8516             | 0.79                   | 54.69                 | 2.3474     | 0.0407    | 0.2116                 | 0.2595      | 0.1187     | 0.4239     | $5.68 \times 10^{-}$ |        | $6.086 \times 10^{-5}$ |
| (b             | ) RoPE attention o       | common-mo   | ode gradien      | t share (          | $ G_{cm}  _F^2$        | $  G  _F^2$           | , %), roui | ing mutu  | al informa             | ıtion, load | l skew, an | d router l | PTQ flip rates       | (%)    |                        |
| Regime         | Arm                      | $W_Q$       | $W_K^{\rm RoPE}$ | $W_V$              | - I(                   | E;X)                  | NMI        | MaxC      | ov >                   | 50/90       | Step C     | V Hea      | nd CV INT            | Γ8 Fli | ip FP8 Flip            |
| No-Aux         | Baseline                 | 31.02       | 19.12            | 70.8               | 2 0                    | .5110                 | 12.29      | 65.9      | 2 1.7                  | 5 / 0.44    | 0.5543     | 0.9        | 9693 (               | ).53   | 1.11                   |
| No-Aux         | +Bias                    | 31.56       | 18.68            | 70.4               | 0 0                    | .5113                 | 12.29      | 64.1      | 0 1.3                  | 8 / 0.44    | 0.5609     | 0.9        | 9666 (               | ).55   | 1.09                   |
| No-Aux         | +Router H                | 30.88       | 19.12            | 70.5               |                        | .5135                 | 12.35      | 57.5      |                        | 8 / 0.31    | 0.5286     |            |                      | ).49   | 1.11                   |
| No-Aux         | Batch-Mean               | 33.39       | 20.70            | 70.7               |                        | .4908                 | 11.80      | 30.8      |                        | 8 / 0.00    | 0.1864     |            |                      | ).53   | 1.21                   |
| No-Aux         | +Router EMA              | 32.51       | 20.41            | 71.3               | 0 0                    | .5259                 | 12.64      | 35.1      | 3 0.3                  | 1 / 0.00    | 0.2240     | 0.:        | 5305 (               | ).65   | 1.43                   |
| 1-Shared+Top-7 | Base                     | 34.98       | 21.99            | 73.2               | 0 0                    | .6308                 | 15.17      | 44.2      | 2 0.6                  | 9 / 0.12    | 0.4708     | 0.8        | 8334 (               | 0.58   | 1.30                   |
| 1-Shared+Top-7 | +Router EMA              | 36.22       | 23.03            | 75.7               | 6 0                    | .6191                 | 14.89      | 29.5      | 1 0.1                  | 9 / 0.00    | 0.2011     | 0.3        | 5016                 | 0.68   | 1.58                   |
| Switch         | Baseline                 | 32.00       | 19.41            | 70.2               | 3 0                    | .3827                 | 9.20       | 14.6      | 5 0.0                  | 0 / 0.00    | 0.1136     | 5 0.0      | )699 (               | ).78   | 1.76                   |
| Switch         | +Router EMA              | 35.68       | 22.23            | 75.3               |                        | .4340                 | 10.43      | 15.2      |                        | 0 / 0.00    | 0.1150     |            | 0858 (               | 0.80   | 1.78                   |
| Switch         | Hada.                    | 29.94       | 19.50            | 69.3               |                        | .3872                 | 9.31       | 14.5      |                        | 0 / 0.00    | 0.1176     |            |                      | ).76   | 1.76                   |
| Switch         | Hada.+EMA                | 32.64       | 21.96            | 72.3               | 7 0                    | .4209                 | 10.12      | 15.0      | 5 0.0                  | 0 / 0.00    | 0.1040     | 0.0        | 0856 (               | ).78   | 1.78                   |
| Sig.+ALF       | Baseline                 | 35.14       | 23.04            | 72.5               |                        | .7659                 | 18.42      | 14.7      |                        | 0.00        | 0.1429     |            |                      | ).66   | 1.40                   |
| Sig.+ALF       | +Router EMA              |             | 52.23            | 96.9               |                        | .2302                 | 5.54       | 17.3      |                        | 0 / 0.00    | 0.0834     |            |                      | 1.55   | 4.28                   |
| Sig.+ALF       | Hada.                    | 32.54       | 20.43            | 71.7               |                        | .7800                 | 18.75      | 14.9      |                        | 0 / 0.00    | 0.1436     |            |                      | ).57   | 1.37                   |
| Sig.+ALF       | Hada.+EMA <sup>†</sup>   | 66.86       | 49.65            | 97.1               | 3 0                    | .2339                 | 5.62       | 17.1      | 0.0                    | 0 / 0.00    | 0.0875     | 0.         | 1230                 | 1.46   | 4.33                   |

<span id="page-19-0"></span>Table 20. FP64 attention backward common-mode gradient share probe across synthetic verification, 163M NoPE, 9B MLA, and 3B RoPE MHA on 16 disjoint validation sequences. All 648 per-layer 163M/9B entries and 720 3B projections satisfy the exact decomposition identity to  $<10^{-14}$  with zero NaNs. Pre-softmax attention-score projections are separated from downstream post-softmax value and shared-latent linear paths. Unrotated keys  $W_K$  NoPE and  $W_{UK}$  cancel to numerical precision, while rotary keys  $W_K^{\rm RoPE}$  and  $W_{KR}$ , queries, values, and shared  $W_{DKV}$  remain nonzero.

| Model / Arm                                | Projection(s)                      | Common-Mode $\ G_{\rm cm}\ _F^2/\ G\ _F^2$  | $\ \bar{\delta}\ _2/\mathrm{rms}(\delta)$ / Floor | Notes                                 |
|--------------------------------------------|------------------------------------|---------------------------------------------|---------------------------------------------------|---------------------------------------|
| Pre-softmax attention-score projections (V | $W_Q, W_K, W_{UQ}, W_{UK}, W_{KR}$ | $W_{DQ}$                                    |                                                   |                                       |
| Synthetic FP64                             | MHA $W_K$ (NoPE)                   | $1.14 \times 10^{-30}$                      | $1.27 \times 10^{-16}$                            | Verified exact zero                   |
| Synthetic FP64                             | MLA $W_{UK}$                       | $1.24 \times 10^{-31}$                      | $7.10 \times 10^{-17}$                            | Verified exact zero                   |
| 163M NoPE (Base)                           | $W_Q$ / $W_K$ (NoPE)               | $17.62\% / 5.28 \times \mathbf{10^{-13}}$   | $W_K: 7.41 \times 10^{-9}$                        | Max $W_K$ : $3.68 \times 10^{-12}$    |
| 163M NoPE (Bias-0)                         | $W_Q$ / $W_K$ (NoPE)               | $18.40\%$ / $3.40 \times \mathbf{10^{-13}}$ | $W_K: 7.18 \times 10^{-9}$                        | Max $W_K$ : $1.06 \times 10^{-12}$    |
| 9B MLA (Base)                              | $W_{UK}$ (NoPE) / $W_{KR}$ (RoPE)  | $4.19 \times 10^{-7} / 11.46\%$             | bf16 floor / nonzero                              | $W_{DQ} \ 35.86\%$                    |
| 9B MLA (Base)                              | $W_{UQ}$ (nope / rope / full)      | 57.16% / $57.23%$ / $57.30%$                | nonzero                                           | 24L mean, 16 seqs                     |
| 9B MLA (HadaSmooth)                        | $W_{UK}$ (NoPE) / $W_{KR}$ (RoPE)  | $4.35 \times \mathbf{10^{-7}} / 10.43\%$    | bf16 floor / nonzero                              | $W_{DQ} \ 33.06\%$                    |
| 9B MLA (HadaSmooth)                        | $W_{UQ}$ (nope / rope / full)      | 57.46% / $58.19%$ / $57.99%$                | nonzero                                           | 24L mean, 16 seqs                     |
| 9B MLA (Stop-Grad)                         | $W_{UK}$ (NoPE) / $W_{KR}$ (RoPE)  | $5.09 \times \mathbf{10^{-7}} / 9.03\%$     | bf16 floor / nonzero                              | $W_{DQ} 34.90\%$                      |
| 9B MLA (Stop-Grad)                         | $W_{UQ}$ (nope / rope / full)      | 56.54% / 57.05% / 57.00%                    | nonzero                                           | 24L mean, 16 seqs                     |
| 3B RoPE MHA (13 arms)                      | $W_Q$ / $W_K^{\rm RoPE}$           | 29.9-36.2% / 18.7-23.0%                     | nonzero                                           | Non-collapsed range (Table 19b)       |
| 3B RoPE MHA (Sig.+EMA <sup>†</sup> )       | $W_Q$ / $W_K^{RoPE}$               | 66.9 – 68.6% / 49.7 – 52.2%                 | nonzero (inflated)                                | $2.5\times$ trunk $\ \mu\ _2$ growth  |
| Post-softmax value & shared-latent linear  | paths (downstream of attention we  | ights; not pre-softmax logit projection     | ns)                                               |                                       |
| 163M NoPE (Base / Bias-0)                  | $W_V$                              | 50.45% / 48.88%                             | nonzero                                           | Passes $\mu$ forward                  |
| 9B MLA (Base / Hada. / Stop-Grad)          | $W_{UV}$                           | 32.30% / $34.80%$ / $38.01%$                | nonzero                                           | 24L mean, 16 seqs                     |
| 9B MLA (Base / Hada. / Stop-Grad)          | $W_{DKV}$ (shared K/V latent)      | 64.36% / 64.28% / 63.17%                    | nonzero                                           | Shared latent path                    |
| 3B RoPE MHA (13 non-collapsed arms)        | $W_V$                              | 69.3 – 75.8%                                | nonzero                                           | Non-collapsed range (Table 19b)       |
| 3B RoPE MHA (Sig.+EMA <sup>↑</sup> )       | $W_V$                              | 97.0 – 97.1%                                | nonzero (inflated)                                | $2.5 \times$ trunk $\ \mu\ _2$ growth |

#### <span id="page-20-0"></span>E. Architecture, Implementation, and Evaluation Details

Real-hardware CUTLASS INT8 latency benchmark. Table 21 reports end-to-end 24-layer 9B MoE latency on an idle single GPU without native FP4 support using Py-Torch 2.11 CUTLASS INT8 GEMMs, Triton 3.6.0 static quantizers, and HadamardRotator kernels. Across decode  $N \in \{1, 16, 64\}$  and prefill  $N \in \{512, 2,048, 4,096\}$ , folded HadaSmooth matches the unmodified INT8 graph with zero overhead. Rotating the 47 MLP down-projections online adds +1.7–4.5% for  $N \geq 16$ , versus +7.4–18.7% and +53.0% at N = 1 for 215 online rotations.

**9B MoE pretraining setup.** The 9B model has 24 layers with d = 1,280, 128 experts, top-8 routing, MLA, and 4stream residuals of width 5,120. Layer 1 is dense; layers 2– 24 use DeepSeek-style Sigmoid+ALF routing on AdamW, so HadaSmooth acts at the LM head without router centering. It uses sandwich norms with post-branch scale 0.003, one MTP head, untied embeddings, and a bias-free LM head with V = 129,280. We train from scratch on 32 GPUs for 16,000 steps totaling 134.2B tokens with sequence length 4,096, batch 2,048, 2,000-step warmup, constant peak LR through step 10,000, cosine decay to 16,000, and gradient clip 1.0. Muon updates 2D trunk matrices at RMS 0.2; AdamW updates embeddings, norms, routers, and the LM head with  $\eta = 5.9 \times 10^{-4}$ ,  $\lambda = 0.1$ , and  $\varepsilon = 10^{-8}$ . An independent unmonitored HadaSmooth run matches at 16k steps with final val 2.0695, top-1 0.00285, and peak |x| = 9.9.

Evaluation protocol and orthogonal probe. Megatron logs periodic validation passes plus a final pass 0.0033-0.0034 nat lower across 16k runs. Table 3 lists final passes, Table 9 reconciles both, and Figure 2a plots periodic deltas. Probes evaluate 64 sequences totaling 261,899 tokens with bootstrap 95% CIs. Evaluations use lm-evaluation-harness v0.4.13 with folded  $W_{\text{deploy}} \leftarrow WH$  across eight tasks: LAMBADA with 5,153, ARC-C with 1,172, ARC-E with 2,376, HellaSwag with 10,042, WinoGrande with 1,267, PIQA with 1,838, BoolQ with 3,270, and OpenBookQA with 500. The online monitor samples 8 of 16 micro-batches totaling 4.19M tokens every 50 steps at 0.16\% overhead. Random directions v attenuate common-mode gradients by  $|\mu^+ v|/|\mu|_2 \sim$  $\mathcal{O}(d^{-1/2})$ , or 84–130× empirically. Figure 5b therefore tests orthogonal controls  $v \perp u$  with  $\max |u^{\top}v| \leq 7.5 \times 10^{-3}$  $10^{-9}$  on 16 disjoint validation sequences totaling 65,457 tokens.

Companion dense controls and code release. Untied 163M models use 12 GPT-2 layers with d=768 and V=50,257 on FineWeb for 4,000 steps totaling 2.1B tokens, with Muon  $\eta=2.12\times 10^{-4}$  and AdamW  $\eta=6\times 10^{-4}$ . Matched bias controls train on disjoint FineWeb-Edu shards. RowAdam replaces per-entry moments  $v_{j,k}$  with row means  $v_j=\frac{1}{d}\sum_{k=1}^d g_{j,k}^2$  on the

<span id="page-20-1"></span>Table 21. Single-GPU CUTLASS INT8 and Triton Hadamard 9B MoE latency (ms,  $\Delta$  vs. Folded). 25 warmup and 100 CUDA-event iterations on an idle GPU (24 layers, top-8 MoE, MLA SDPA, 2,048-token cache, 129,280-way head). At d=1,280 and N=32,768, Triton  $H_{20} \otimes H_{64}$  takes 133.3  $\mu$ s fwd (1.22× vs. 162.8  $\mu$ s dense Q) and 256.5  $\mu$ s fwd+bwd (1.77× vs. 454.8  $\mu$ s). At N=4,096, it takes 69.5  $\mu$ s fwd (0.50× vs. 34.9  $\mu$ s cuBLAS) and 167.9  $\mu$ s fwd+bwd (0.57× vs. 95.0  $\mu$ s). Lowest per row in bold

| Tokens N     | Folded (0 online $H$ ) | MLP-Down H (47) | Full Online H (215) |
|--------------|------------------------|-----------------|---------------------|
| 1 (Dec.)     | 66.12 (0.0%)           | 72.59 (+9.8%)   | 101.13 (+53.0%)     |
| 16 (Dec.)    | 172.78 (0.0%)          | 180.61 (+4.5%)  | 205.16 (+18.7%)     |
| 64 (Dec.)    | 241.45 (0.0%)          | 249.37 (+3.3%)  | 275.59 (+14.1%)     |
| 512 (Pre.)   | 331.63 (0.0%)          | 341.16 (+2.9%)  | 359.20 (+8.3%)      |
| 2,048 (Pre.) | 381.60 (0.0%)          | 397.89 (+4.3%)  | 431.38 (+13.0%)     |
| 4,096 (Pre.) | 450.08 (0.0%)          | 457.66 (+1.7%)  | 483.51 (+7.4%)      |

LM head to preserve O(d) equivariance. Tied 110M controls use 12 pre-RMSNorm layers with d=768,  $V=32{,}000$ , E=W, and  $H_{768}=H_{12}\otimes H_{64}$  on FineWeb-Edu. Megatron-LM code, Triton kernels, PTQ hooks, and PyTorch scripts: We release code, evaluation scripts, and pretrained checkpoints at https://github.com/BellXP/IncoherentFeedback.

**3B-A0.5B Standard MoE setup.** We train 15 16-layer Pre-RMSNorm MoE runs with RoPE, SwiGLU, d=1,024, E=64, top-K=8, and  $d_{\rm ff}=896$ . Models use an untied LM head with  $H_{1024}=H_2^{\otimes 10}$  and omit hyper-connections, sandwich norms, MLA, and MTP. Each run uses DP= 8, EP= 8, sequence length 4,096, global batch 256, and 9,536 steps totaling 10.0B FineWeb-Edu tokens. Regimes cover No-Aux Softmax with 5 arms, 1-Shared + Top-7 Softmax with 2 arms, Switch Softmax+Aux at  $10^{-2}$  in a  $2\times 2$  factorial, and Sigmoid+ALF with sequence auxiliary weight  $10^{-4}$  in a  $2\times 2$  factorial. Muon updates 2D trunk weights; AdamW updates embeddings, norms, the LM head, and all 16 routers with  $\eta=6\times 10^{-4}$ , cosine decay to  $6\times 10^{-5}$ , 400 warmup steps,  $\beta_2=0.95$ , and  $\lambda=0.1$ .

Baseline hyperparameter provenance. All baselines use fixed literature defaults without sweeps. Muon (Jordan et al., 2024; Liu et al., 2025a) uses spectral-scale v1 with matched AdamW-RMS scale 0.2; AdamW (Loshchilov & Hutter, 2019) uses  $\beta_2 = 0.95$ ,  $\lambda = 0.1$ , and  $\varepsilon = 10^{-8}$ . Switch balancing (Fedus et al., 2022) sets auxiliary weight  $10^{-2}$ , and DeepSeek Sigmoid+ALF (Wang et al., 2024; DeepSeek-AI, 2024b) applies post-sigmoid bias  $b_{\rm dyn}$  with sequence auxiliary weight  $10^{-4}$ . RowAdam (Zhang et al., 2025) pools row second moments; Sink-Free Attention (Xiao et al., 2024) adds learnable k, v biases. SmoothQuant (Xiao et al., 2023) migrates with  $\alpha = 0.5$  calibrated on 8 disjoint sequences totaling 32,768 tokens and folds offline. QuaRot-style Hadamard transforms (Ashkboos et al., 2024; Liu et al., 2025b) apply Kronecker rotations to 47 MLP down-projection or 215 linear inputs. Neither HadaSmooth nor router EMA introduces tuned hyperparameters.