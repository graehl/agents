**Source:** *Learning Controllable Trade-offs in Language Models* — [PDF](https://arxiv.org/pdf/2612.17821v1) · [arXiv](https://arxiv.org/abs/2612.17821v1)

# **Learning Controllable Trade-offs in Language Models**

**Xuecheng Liu**<sup>1</sup> **Xinyi Yang**<sup>1</sup> **Stefano Viel**<sup>2</sup> **Daman Arora**<sup>1</sup> **Fahim Tajwar**<sup>1</sup> **Andrea Zanette**<sup>1</sup>

<sup>1</sup>Carnegie Mellon University <sup>2</sup>Tufa Labs

# **Abstract**

Successful deployment of language models requires balancing competing objectives, such as accuracy and cost, according to user preferences. A natural approach is to use reinforcement learning with a linear combination of rewards, each encoding a desired behavior. In practice, however, this approach can cause models to neglect entire objectives or fail to respond to changes in preference weights. We trace this failure to the incentives induced by the optimization dynamics: linear reward objectives provide no additional incentive to improve an objective as it falls behind. We show that concave power utilities uniquely induce stable, scale-invariant balances within a class of separable objectives. This characterization leads to PowerRL, a family of reinforcement learning methods that adaptively emphasize underperforming objectives through a simple modification of advantage computation. PowerRL supports both binary and continuous rewards and enables a single model to learn multiple preferences in one training run. Across reasoning effort control, code debugging, and agentic search, PowerRL achieves better trade-offs, as measured by Pareto hypervolume, than both general-purpose and task-specific methods on all seven application benchmarks.

<span id="page-0-0"></span>![](_page_0_Figure_7.svg)

Figure 1: **PowerRL's frontier Pareto-dominates the method designed for each task.**

Project website, code, and other assets: <https://zanette-labs.github.io/PowerRL/> Correspondence: X. Liu (xuechen2@andrew.cmu.edu) and A. Zanette (azanette@andrew.cmu.edu).

# **1 Introduction**

A language model should accommodate different user preferences. For example, a reasoning model should trade off accuracy and inference cost according to how much a user is willing to spend on a problem [\(Arora and Zanette,](#page-12-0) [2025;](#page-12-0) [Liang et al.,](#page-14-0) [2026\)](#page-14-0). The standard approach is to train with reinforcement learning using a weighted sum of rewards, one for each objective [\(Roijers](#page-15-0) [et al.,](#page-15-0) [2013\)](#page-15-0). In practice, however, we find that these weights do not reliably control the resulting trade-off (see also [Ichihara et al.,](#page-13-0) [2026\)](#page-13-0). The model may collapse to short but mostly incorrect answers [\(Figure 6\)](#page-7-0), or continue reasoning at length despite penalties on cost. In other settings, changing the weights leaves its behavior largely unchanged [\(Figure 18\)](#page-41-0). More generally, obtaining useful trade-offs can require careful reward tuning and task-specific training procedures [\(Liu](#page-14-1) [et al.,](#page-14-1) [2026b;](#page-14-1) [Liang et al.,](#page-14-0) [2026\)](#page-14-0). We seek a general explanation of these failures and a simple way to address them. This motivates our central question:

# **How can we train a single model to offer controllable trade-offs among competing objectives?**

We trace this difficulty to a fundamental limitation of the linear reward objective. Suppose we care equally about correctness and brevity, but the model already produces short answers and rarely gets them right. At that point, training should place greater emphasis on correctness. Yet the standard linear objective assigns the same value to a given improvement in accuracy whether accuracy is high or low. It therefore provides no additional incentive to improve correctness as that objective falls behind.

This suggests a simple remedy: make an objective increasingly worth improving as its success rate falls. In other words, *the weights should specify a preferred relative balance, and the objective should encourage a return to it.* We also want the preferred balance to stay the same when all attainable success rates increase by the same factor. Together, these two requirements single out the family of concave power utilities (cf. [Mo and Walrand,](#page-14-2) [2000;](#page-14-2) [Borst et al.,](#page-12-1) [2013\)](#page-12-1). We call the resulting method PowerRL.

Building on a power-series approach [\(Tajwar et al.,](#page-15-1) [2026;](#page-15-1) [Ramasubramanian et al.,](#page-14-3) [2026\)](#page-14-3), we derive a closed-form gradient estimator for the PowerRL objective that supports both binary and continuous rewards. PowerRL can thus be implemented by changing only the advantage computation of existing RL algorithms [\(Kool et al.,](#page-14-4) [2019;](#page-14-4) [Ahmadian et al.,](#page-12-2) [2024;](#page-12-2) [Shao et al.,](#page-15-2) [2024\)](#page-15-2). Since the balance specified by PowerRL varies smoothly with the preference weights, we can train a single model conditioned on multiple preferences. At inference time, users select their desired trade-off through the prompt [\(Yang et al.,](#page-16-0) [2024;](#page-16-0) [Guo et al.,](#page-13-1) [2024\)](#page-13-1).

We evaluate PowerRL on three post-training tasks: reasoning effort control, code debugging, and agentic search [\(Wang et al.,](#page-15-3) [2025\)](#page-15-3). In each application, we compare PowerRL with GDPO [\(Liu et al.,](#page-14-5) [2026a\)](#page-14-5), a general-purpose method for multi-objective RL. We also compare with ORBIT [\(Liang et al.,](#page-14-0) [2026\)](#page-14-0) for reasoning effort control, PreciseCoder [\(Zhan et al.,](#page-16-1) [2026\)](#page-16-1) for code debugging, and AnySearch [\(Sun et al.,](#page-15-4) [2026\)](#page-15-4) for agentic search. Across all three tasks, we use the same algorithm and simply plug in a reward for each objective. Without additional reward shaping or specialized training curricula, PowerRL achieves the largest Pareto hypervolume among the evaluated methods on all seven benchmarks [\(Figure 1;](#page-0-0) [Tables 9,](#page-36-0) [12,](#page-38-0) and [15\)](#page-41-1). In reasoning effort control, it improves on ORBIT, a state-of-the-art method that uses four RL stages followed by multi-teacher distillation. A single PowerRL training stage achieves higher accuracy with up to 33% fewer tokens at the middle preference setting.

# <span id="page-1-0"></span>**2 Understanding Objective Balance**

We want to understand whether a training method responds when one objective falls behind. If correctness and brevity matter equally, but a model already gives short answers and rarely

gets them right, training should place greater value on improving correctness. We first identify the incentives induced by the update, then examine whether they encourage a return toward a preferred balance. This will tell us what PowerRL needs to change.

**Setup.** Let *x* ∼ *ρ* be a prompt and *y* ∼ *πθ*(· | *x*) a response. We consider *m* objectives with binary rewards *Ri*(*x, y*) ∈ {0*,* 1}; we return to continuous rewards when introducing the algorithm. The success rate of objective *i* is

$$p_i(x) = \Pr_{y \sim \pi_{\theta}(\cdot|x)} [R_i(x, y) = 1].$$

For a fixed prompt, we omit *x* and write *p* = (*p*1*, . . . , pm*). A user expresses preferences through nonnegative weights *λ* = (*λ*1*, . . . , λm*), with ∑︁ *<sup>i</sup> λ<sup>i</sup>* = 1. The standard approach maximizes a weighted sum of rewards,

<span id="page-2-0"></span>
$$J_{\mathrm{RL}}(\theta;\lambda) = \mathbb{E}_{x \sim \rho, y \sim \pi_{\theta}(\cdot|x)} \left[ \sum_{i=1}^{m} \lambda_{i} R_{i}(x,y) \right] = \mathbb{E}_{x \sim \rho} \left[ \sum_{i=1}^{m} \lambda_{i} p_{i}(x) \right]. \tag{1}$$

<span id="page-2-5"></span>**Implicit utilities.** Equation [\(1\)](#page-2-0) specifies the weighted reward, but the gradient used in training also depends on how rewards are turned into advantages. RLOO [\(Kool et al.,](#page-14-4) [2019;](#page-14-4) [Ahmadian](#page-12-2) [et al.,](#page-12-2) [2024\)](#page-12-2), GRPO [\(Shao et al.,](#page-15-2) [2024\)](#page-15-2), and GDPO [\(Liu et al.,](#page-14-5) [2026a\)](#page-14-5) compute advantages from groups of responses to the same prompt, and their normalization choices can amplify one objective relative to another. To compare these methods, we express the resulting update through a utility of the success rates. For binary rewards with 0 *< p<sup>i</sup> <* 1, in the large-group limit, their expected updates on a fixed prompt are proportional to the gradient of a utility,

<span id="page-2-4"></span>
$$U(p) = \sum_{i=1}^{m} \lambda_i h(p_i), \qquad \nabla_{\theta} U(p) = \sum_{i=1}^{m} \lambda_i h'(p_i) \nabla_{\theta} p_i.$$
 (2)

The coefficient *λih* ′ (*pi*) tells us how much the update values a small increase in objective *i*'s success rate, relative to the other objectives. We call *h* the method's *implicit utility* because it describes the incentives induced by the advantage computation, and *h* ′ (*pi*) its *marginal utility*. The shape of *h* ′ tells us whether training places more value on improving an objective as its success rate

<span id="page-2-1"></span>Table 1: Implicit utilities for binary rewards.

| Method | h(p)        | ′<br>h<br>(p)        |
|--------|-------------|----------------------|
| RLOO   | p           | 1                    |
| GRPO   | p           | 1                    |
| GDPO   | 2 arcsin √p | √︁<br>1/<br>p(1 − p) |

falls. [Table 1](#page-2-1) lists both functions for each method. [Appendix A.1](#page-19-0) derives them and discusses finite groups and normalization.

**From incentives to balance.** The marginal utilities tell us how much each objective is worth improving. For two objectives, the utility gradient ∇*pU* can be decomposed along two orthogonal directions: the joint direction (1*,* 1), which captures the incentive to improve both objectives, and the preference direction (1*,* −1), which captures the relative difference. To see what this means for a trade-off, take correctness as objective 1 and brevity as objective 2. Their advantage difference is proportional to

<span id="page-2-2"></span>![](_page_2_Figure_12.svg)

Figure 2: Left, the joint and preference components of ∇*pU*. Right, the preference points toward a stable balance and away from an unstable one.

<span id="page-2-3"></span>
$$g_{-} = \lambda_1 h'(p_1) - \lambda_2 h'(p_2).$$
 (3)

When *g*<sup>−</sup> *>* 0, the gradient favors objective 1 (correctness); when *g*<sup>−</sup> *<* 0, it favors objective 2 (brevity). We call *g*<sup>−</sup> the *preference component* [\(Figure 2,](#page-2-2) left).

We call the set where *g*<sup>−</sup> = 0 the *balance* of the utility. At balance, the long correct answer and the short incorrect answer receive the same advantage. To assess whether this balance resists deviations, consider exchanging a small amount of success between the objectives while keeping *p*<sup>1</sup> + *p*<sup>2</sup> fixed. The balance is *stable* if the preference opposes these shifts: it favors correctness after a shift toward brevity, and brevity after a shift toward correctness [\(Figure 2,](#page-2-2) right). [Appendix A.2](#page-21-0) gives the full decomposition and analysis.[1](#page-3-0)

**What existing updates encourage.** RLOO and GRPO have *h* ′ (*p*) = 1, so *g*<sup>−</sup> = *λ*<sup>1</sup> − *λ*2. With equal weights, the correct and brief answers receive the same advantage even when accuracy is far below the success rate for brevity. Unequal weights fix which objective is favored, without adapting that preference as the success rates change. A falling success rate gives the update no additional incentive to improve that objective, so an objective that falls behind can remain neglected.

In principle, GDPO [\(Liu et al.,](#page-14-5) [2026a\)](#page-14-5) addresses this issue by making the marginal utility of each objective depend on its success rate. It does so by normalizing each reward separately, giving *h* ′ (*p*) = 1*/* √︁ *p*(1 − *p*). Amplifying rare successes can help an objective that is falling behind. But this factor also grows when an objective is nearly always satisfied, which can reinforce an existing imbalance. Indeed, its balances in the region *p*<sup>1</sup> + *p*<sup>2</sup> *>* 1 are unstable [\(Figure 3\)](#page-3-1).

<span id="page-3-1"></span>![](_page_3_Figure_4.svg)

Figure 3: **Preference at two choices of weights.** At each point (*p*1*, p*2), we plot the direction of the preference component *g*<sup>−</sup> given by [Eq. \(3\).](#page-2-3) Arrows indicate which objective an update favors. Black curves mark balances (*g*<sup>−</sup> = 0). Under PowerRL the arrows point back toward the balance from both sides.

# **3 PowerRL**

We now introduce the PowerRL objective, which leads to a stable balance defined by the weights, and show how to optimize it using groups of sampled responses [\(Sections 3.1](#page-3-2) and [3.2\)](#page-5-0).

# <span id="page-3-2"></span>**3.1 The PowerRL Objective**

[Section 2](#page-1-0) gives our first requirement: the balance should resist deviations [\(Figure 2,](#page-2-2) right). We further require that the weights should preserve their relative meaning when attainable performance improves. If correctness and brevity success rates can both increase by the same factor, the user should not need to retune the weights to express the same preferred ratio.

<span id="page-3-0"></span><sup>1</sup>The advantage of a short, correct answer over a long, incorrect one is proportional to *g*<sup>+</sup> = *λ*1*h* ′ (*p*1) + *λ*2*h* ′ (*p*2), since the first satisfies both objectives and the second satisfies neither. The *joint component* in [Figure 2](#page-2-2) (left) is 2 *g*+(1*,* 1). The balance describes the utility's incentives; training outcomes also depend on the attainable trade-offs and the policy's response [\(Appendix A.4\)](#page-25-0).

These requirements uniquely lead to the **power utilities**,

$$u_r(p) = \begin{cases} \frac{p^r - 1}{r}, & r \neq 0, \\ \log p, & r = 0. \end{cases}$$

<span id="page-4-5"></span>**Theorem 1** (Characterization of power utilities). Power utilities with r < 1 are the only utilities that satisfy both requirements for every choice of positive weights: their balances are stable, and scaling all success rates by the same factor preserves balance.<sup>2</sup>

We therefore choose  $h = u_r$ , giving the PowerRL objective and its gradient:

$$J_r(\theta; \lambda) = \mathbb{E}_{x \sim \rho} \left[ \sum_{i=1}^m \lambda_i u_r(p_i(x)) \right], \tag{4}$$

$$\nabla_{\theta} J_r = \mathbb{E}_{x \sim \rho} \left[ \sum_{i=1}^m \lambda_i p_i(x)^{r-1} \nabla_{\theta} p_i(x) \right]. \tag{5}$$

The factor  $p_i^{r-1}$  increases as objective *i* becomes less often satisfied, giving its improvement greater emphasis.

For two objectives, equating their marginal values gives the balance

<span id="page-4-6"></span><span id="page-4-4"></span><span id="page-4-2"></span>
$$\frac{p_1}{p_2} = \left(\frac{\lambda_1}{\lambda_2}\right)^{1/(1-r)}.\tag{6}$$

Below this ratio, the preference favors objective 1; above it, it favors objective 2, opposing deviations at a fixed total success rate (Figure 3; see Figure 10 for additional weights and Section 4.1.1 for the maze experiment). With more objectives, the balance is  $p_i \propto \lambda_i^{1/(1-r)}$  (Proposition 3).

Smaller r strengthens the emphasis on rare successes. At the boundary r = 1, the objective reduces to weighted reward maximization up to a constant. For a single objective, r = 0 recovers the log-success objective studied in MaxRL (Tajwar et al., 2026). We focus on  $r \in [0,1)$  and use r = 0.5 in the main experiments, but of course other problem-specific choices could lead to better performance.

Continuous rewards. For a reward  $R_i(x,y) \in [0,1]$ , each threshold  $\tau$  defines a binary objective of whether the response reaches at least  $\tau$ . Following this interpretation (Ramasubramanian et al., 2026), write  $S_i(x,\tau) = \Pr_{y \sim \pi_{\theta}(\cdot|x)}[R_i(x,y) \geq \tau]$ . We apply the same utility<sup>3</sup> to these threshold success rates and integrate:

<span id="page-4-3"></span>
$$J_r^{\text{cont}}(\theta; \lambda) = \mathbb{E}_{x \sim \rho} \left[ \sum_{i=1}^m \lambda_i \int_0^1 u_r(S_i(x, \tau)) d\tau \right]. \tag{7}$$

For binary rewards, every threshold  $\tau \in (0,1]$  has the same success probability  $p_i(x)$ , recovering Equation (4). We next estimate both objectives using a common advantage rule (Section 3.2).

<span id="page-4-0"></span>We consider  $U(p) = \sum_i \lambda_i h(p_i)$  with  $m \geq 2$ , where h is continuously differentiable on (0,1) and h' > 0. Uniqueness is up to positive scaling and an additive constant:  $h = a u_r + b$ , with a > 0 and  $b \in \mathbb{R}$ . Scaling is restricted to positive factors that keep the success rates in  $(0,1)^m$ . The formal statement and its proof are in Appendix A.3.

<span id="page-4-1"></span> $<sup>^{3}</sup>$ For r > 0,  $u_{r}(0)$  is defined by continuity. At r = 0, we assume the logarithmic objective is finite. The finite-group estimator below remains well defined without this assumption.

#### <span id="page-5-0"></span>3.2 Estimator and Training Algorithm

The objective in Equation (7) is a nonlinear function of unknown threshold success probabilities. Following the power-series approach used in MaxRL (Tajwar et al., 2026) and TailRL (Ramasubramanian et al., 2026), we approximate the power utility by a truncated Taylor expansion.

For groups of  $G \geq 2$  responses, we retain the first G nonconstant terms.<sup>4</sup> This defines a population objective for each group size G. We construct an unbiased gradient estimator for this objective using G independent responses per prompt. The sampling budget therefore determines the population approximation being optimized. Increasing G includes higher-order terms, and as  $G \to \infty$ , the truncated objective converges to the PowerRL objective of Section 3.1. Algorithm 1 shows how to use each group to compute advantages and update the policy.

#### <span id="page-5-2"></span>Algorithm 1 One PowerRL training step for binary or continuous rewards

```
1: Compute w_r(1), \ldots, w_r(G) from Equation (8).
  2: for each prompt x in batch \mathcal{B} do
            Sample G independent responses from \pi_{\theta}(\cdot \mid x) and evaluate all rewards R_{ij}.
 3:
  4:
            for each objective i do
                  Sort the rewards in descending order and set R_{i(G+1)} = 0.
  5:
                  for each response j do
  6:
                        Omit j from the sorted list to obtain z_1 \ge \cdots \ge z_{G-1}; set z_G = 0.
  7:
                       a_{ij} \leftarrow \sum_{k=\text{rank}_{i}(j)}^{G} w_{r}(k) (R_{i(k)} - R_{i(k+1)}).
b_{ij} \leftarrow \sum_{k=1}^{G-1} \frac{k}{G-1} w_{r}(k+1) (z_{k} - z_{k+1}).
  8:
                                                                                                                         \triangleright Leave-one-out baseline
 9:
10:
            end for
11:
            For each j, set \bar{a}_j = \sum_i \lambda_i b_{ij} and A_j = \sum_i \lambda_i a_{ij} - \bar{a}_j.

\hat{g}(x) \leftarrow G^{-1} \sum_{j=1}^G A_j \nabla_{\theta} \log \pi_{\theta}(y_j \mid x).
                                                                                                                                           ▶ Equation (9)
12:
14: end for
15: \theta \leftarrow \theta + \eta |\mathcal{B}|^{-1} \sum_{x \in \mathcal{B}} \hat{g}(x).
```

Carrying out this construction gives the following closed-form weights and advantages; Appendices A.5 and A.6 provide the derivation. Sample  $y_1, \ldots, y_G \sim \pi_{\theta}(\cdot \mid x)$ . For a threshold reached by k of these responses, the success weight is

<span id="page-5-3"></span>
$$w_r(k) = \frac{G}{k} \prod_{\ell=k+1}^{G} \left(1 - \frac{r}{\ell}\right), \qquad 1 \le k \le G.$$
 (8)

For r < 1, this weight decreases with the number of responses reaching the threshold and equals one when all responses reach it (Figure 4).

To integrate the estimator over all thresholds, we only need to sort the sampled rewards. Write  $R_{ij} = R_i(x, y_j) \in [0, 1]$ , and let

Successes in the group 
$$(G=16)$$
  
Figure 4: The weight assigned to a successful response. PowerRL amplifies rare objectives only. RLOO and GRPO weight them equally. GDPO also amplifies a nearly solved objective (Figure 3).

8

12

16

4

PowerRL (r = 0.5)

RLOO, GRPC

GDPO

<span id="page-5-4"></span>Weight of a success

$$R_{i(1)} \ge \cdots \ge R_{i(G)}, \qquad R_{i(G+1)} = 0.$$

Between  $R_{i(k+1)}$  and  $R_{i(k)}$ , exactly k responses reach the threshold, so this interval contributes

<span id="page-5-1"></span><sup>&</sup>lt;sup>4</sup>At a fixed threshold with success probability p, we expand the utility in powers of the failure probability 1-p. Its degree-G truncation has a derivative of degree G-1. The power  $(1-p)^k$  is the probability that k independent responses all fail. Among the other G-1 responses, the fraction of groups of size k that all fail estimates this power without bias for  $1 \le k \le G-1$  (Appendix A.5).

its width multiplied by *wr*(*k*). Each response accumulates the intervals it reaches, giving

<span id="page-6-1"></span>
$$A_{j} = \sum_{i=1}^{m} \lambda_{i} \sum_{k=\text{rank}_{i}(j)}^{G} w_{r}(k) \left( R_{i(k)} - R_{i(k+1)} \right) - \bar{a}_{j}.$$
(9)

Here rank*i*(*j*) is the position of response *j* in the sorted rewards. The leave-one-out baseline *a*¯*<sup>j</sup>* depends only on the other responses, so its subtraction preserves the expected update.

**Preference-conditioned training.** The balance defined by Equation [\(6\)](#page-4-4) moves continuously as the weights change, making PowerRL particularly well suited to training one policy for multiple preferences. Following work on preference-conditioned policies [\(Abels et al.,](#page-12-3) [2019;](#page-12-3) [Yang et al.,](#page-16-2) [2019;](#page-16-2) [Reymond et al.,](#page-14-6) [2022;](#page-14-6) [Yang et al.,](#page-16-0) [2024;](#page-16-0) [Guo et al.,](#page-13-1) [2024;](#page-13-1) [Wang et al.,](#page-15-5) [2024a\)](#page-15-5), we train one policy across a set of preference levels Λ. Each prompt specifies a level *λ* ∈ Λ. [Algorithm 1](#page-5-2) samples all *G* responses from *πθ*(· | *x, λ*) and uses the same weights *λ* in Equation [\(9\).](#page-6-1) Training averages the objective equally over levels. At inference, the user selects a level in the prompt.

# **4 Experiments**

We first test two requirements for learning with multiple objectives. When objectives conflict, the weights should select the trade-off; when both objectives are attainable, training should reliably learn both. We examine these cases in maze navigation and GSM8K, then apply the same algorithm to reasoning effort control, code debugging, and agentic search with continuous rewards. We use *r* = 0*.*5 in the main comparisons.

#### **4.1 Controlled Experiments**

# <span id="page-6-0"></span>**4.1.1 Controlling Unavoidable Conflicts**

We train a small transformer to navigate mazes with two goals, A and B, and a separate binary reward for reaching each. In the mazes shown in [Figure 5,](#page-6-2) the agent has enough moves to reach either goal, but too few to visit both in one episode. We vary the reward weights and measure the percentage of successful episodes in which the agent reaches A.

<span id="page-6-2"></span>![](_page_6_Figure_9.svg)

Figure 5: **Controlling an unavoidable conflict.** Visiting both goals takes 32 moves in the example maze, and the agent has only 26. Each row is one weighting (*λA, λB*), and markers show how the successful episodes split between the goals. The dashed curve gives the reference share of A, *λ* 2 *<sup>A</sup>/*(*λ* 2 *<sup>A</sup>* + *λ* 2 *<sup>B</sup>*), at *r* = 0*.*5 (Equation [\(6\)\)](#page-4-4).

Across all three weightings, PowerRL's final success rate on each goal is within three percentage points of the allocation predicted by Equation [\(6\)](#page-4-4) [\(Figure 5\)](#page-6-2). For example, giving A seven tenths of the weight predicts that 84*.*5% of successful episodes will end at A. The observed share is 85*.*9%. RLOO, GDPO and GRPO instead choose one goal almost exclusively. At equal weights, all three baselines almost always reach A, the goal the initial policy already favors, while PowerRL reaches A in 51% of all episodes and B in 48%. [Appendix B](#page-28-0) gives the setup and ablations, and [Figure 13](#page-31-0) shows the trajectories across all four conflict levels.

### **4.1.2 Reliably Learning Both Objectives**

On GSM8K, an answer can be both correct and short. We ask whether training reliably learns both objectives when the weights are held fixed. We train Qwen3-0.6B-Base [\(Yang](#page-16-3) [et al.,](#page-16-3) [2025a\)](#page-16-3) on GSM8K [\(Cobbe et al.,](#page-12-4) [2021\)](#page-12-4) with binary rewards for a correct final answer and for a response of at most 120 tokens. Each policy is conditioned on five brevity weights, *λ*short ∈ {0*.*1*,* 0*.*3*,* 0*.*5*,* 0*.*7*,* 0*.*9}, with *λ*correct = 1 − *λ*short. We repeat training with five seeds per method and measure *joint success*, the fraction of test responses satisfying both rewards.

#### **Training at Equal Weights Final Joint Success**

<span id="page-7-0"></span>![](_page_7_Figure_5.svg)

![](_page_7_Figure_6.svg)

Figure 6: **Reliably learning both objectives.** The left panels show correctness and brevity at equal weights. Thin lines show the five seeds and thick lines show their mean. The right panel shows final joint success at each brevity weight. Markers and bars show the mean and one standard deviation across seeds [\(Tables 6](#page-34-0) and [7\)](#page-34-1).

At equal weights, PowerRL repeatedly learns to give answers that are both correct and short. Across five seeds, joint success averages 66% with a standard deviation of one percentage point. RLOO and GDPO average 52% and 51%, each with a standard deviation of 22 points [\(Figure 6,](#page-7-0) right). Changing only the seed can leave either baseline with a model that gives short answers but rarely gets them right. For example, all five RLOO runs usually meet the length limit, yet final accuracy ranges from about 13% to 67% [\(Figure 6,](#page-7-0) left). GRPO consistently gives short answers but achieves only 15% mean joint success, with a standard deviation of one point.

Across all five preferences, PowerRL's mean joint success stays between 64% and 66%, with a standard deviation of at most one percentage point [\(Figure 6,](#page-7-0) right). [Appendix C](#page-32-0) reports the full preference and exponent sweeps.

# **4.2 Applications**

We now apply PowerRL to reasoning effort control, code debugging, and agentic search. In each application, we train one policy across five preferences in a single RL stage, using the same update and *r* = 0*.*5. We compare with GDPO [\(Liu et al.,](#page-14-5) [2026a\)](#page-14-5), a leading general-purpose method for multi-objective RL, and with methods designed specifically for each setting: ORBIT [\(Liang et al.,](#page-14-0) [2026\)](#page-14-0), a state-of-the-art method for reasoning effort control, PreciseCoder [\(Zhan et al.,](#page-16-1) [2026\)](#page-16-1) for code debugging, and AnySearch [\(Sun et al.,](#page-15-4) [2026\)](#page-15-4) for agentic search. GDPO uses the same model, data, rewards, and preference levels as PowerRL. PowerRL achieves the largest Pareto hypervolume among the evaluated methods on all seven application benchmarks [\(Tables 9,](#page-36-0) [12,](#page-38-0) and [15\)](#page-41-1).

# **4.2.1 Reasoning Effort Control**

We ask whether one policy can learn a range of accuracy–length trade-offs [\(OpenAI,](#page-14-7) [2025;](#page-14-7) [Aggarwal and Welleck,](#page-12-5) [2025\)](#page-12-5) in a single RL stage. ORBIT trains four reasoning modes in separate RL stages and distills them into one model [\(Liang et al.,](#page-14-0) [2026;](#page-14-0) [Xiaomi LLM-Core Team,](#page-16-4) [2026\)](#page-16-4). We also train GDPO [\(Liu et al.,](#page-14-5) [2026a\)](#page-14-5) with the same rewards and training settings as PowerRL.

Following ORBIT, we train DeepSeek-R1-Distill-Qwen-1.5B [\(Guo et al.,](#page-13-2) [2025\)](#page-13-2) on DAPO-Math-17k [\(Yu et al.,](#page-16-5) [2025\)](#page-16-5). We use a binary reward for a correct final answer and a continuous length reward that decreases linearly from one to zero at the 16K-token training limit. One policy is conditioned on five length weights, *λ*length ∈ {0*,* 0*.*2*,* 0*.*4*,* 0*.*6*,* 0*.*8}, with *λ*correct = 1 − *λ*length [\(Section 3.2\)](#page-5-0). We evaluate accuracy and mean output tokens on AIME 2024, AIME 2025, and MMLU-Pro [\(Wang et al.,](#page-16-6) [2024b\)](#page-16-6) [\(Appendix D.1\)](#page-35-0).

<span id="page-8-0"></span>![](_page_8_Figure_3.svg)

Figure 7: **Reasoning effort control.** Accuracy versus mean output tokens on AIME 2024, AIME 2025, and MMLU-Pro. Each PowerRL point is one preference level of the same policy. Methods marked with ∗ start from the stronger DeepScaleR-1.5B [\(Luo et al.,](#page-14-8) [2025\)](#page-14-8), and all others start from DeepSeek-R1-Distill-Qwen-1.5B.

On AIME 2025, a single PowerRL training stage gives higher accuracy with about 33% fewer tokens than ORBIT's Mid mode [\(Figure 7\)](#page-8-0). At the middle weight (*λ*length = 0*.*4), PowerRL reaches 29*.*0% accuracy with 3,300 tokens per response, versus 26*.*0% with 4,900 for ORBIT [\(Table 10\)](#page-37-0). The same PowerRL setting also improves accuracy while shortening responses on AIME 2024 and MMLU-Pro. The same policy also lets users select how much to spend on a response. Its longest setting averages six to ten times as many tokens as its shortest, depending on the benchmark [\(Appendix D.2\)](#page-36-1).

Under the same training recipe, GDPO collapses to nearly empty responses at all five preference levels. Mean response length falls to a single token within 130 steps [\(Figure 16\)](#page-37-1), and accuracy on both AIME benchmarks falls to zero [\(Appendix D.1\)](#page-36-2).

# **4.2.2 Precise Code Debugging**

We next study how a language model edits code to fix a bug. A patch can pass every test and still change lines that the bug fix did not require. We call the fraction of edited lines judged necessary for the fix its *edit precision*. We ask whether giving edit precision more weight produces more focused patches and how often those patches still pass every test. We then test whether the same control carries over from single-line bugs to more complex repairs.

We train Qwen3.5-9B [\(Qwen Team,](#page-14-9) [2026\)](#page-14-9) on single-line bugs from the Precise Debugging

Benchmark (PDB) [\(Chai et al.,](#page-12-6) [2026\)](#page-12-6), with a binary reward for passing all tests and a continuous reward for the fraction of edited lines judged necessary. The policy is conditioned on five weightings of these rewards. We compare with the general-purpose method GDPO on the same rewards, and with PreciseCoder [\(Zhan et al.,](#page-16-1) [2026\)](#page-16-1), which is designed for this task and uses an edit F1 reward. All three methods use the same model, data, and preference-conditioned training setup [\(Appendix E.1\)](#page-37-2).

Training on single-line bugs is enough for PowerRL to improve both pass rate and edit precision on PDB-Wild's multi-line and repository-level bugs. Even at its lowest precision weight, PowerRL passes 29*.*3% of tasks with 39*.*9% edit precision. Both values exceed those of every tested GDPO and PreciseCoder setting [\(Figure 8,](#page-9-0) right).

<span id="page-9-0"></span>![](_page_9_Figure_2.svg)

Figure 8: **Precise code debugging.** Edit precision versus pass rate on held-out PDB-Single bugs (left) and PDB-Wild (right). Each point corresponds to one preference level.

Increasing the precision weight to 0*.*9 raises edit precision to 44*.*8%, versus PreciseCoder's 38*.*9% at almost the same pass rate (25*.*7% and 25*.*9%, respectively).

On held-out single-line bugs, increasing the precision weight from 0*.*1 to 0*.*9 raises edit precision from 70% to 81% as the pass rate falls from 64% to 53% [\(Figure 8,](#page-9-0) left). The user can therefore select more focused edits on both kinds of bugs with the same policy. [Table 13](#page-39-0) reports all preference settings, and [Appendix E.2](#page-38-1) gives the hypervolumes and F1 results.

#### **4.2.3 Cost-Aware Search Agent**

An agent can answer some questions directly. Others require connecting facts: a first search might identify the person the question refers to, and a second might uncover the detail needed to answer it correctly. We ask whether a user can steer the same agent to gather more evidence when accuracy matters most and to use fewer searches when cost matters more.

We train Qwen3.5-4B [\(Qwen Team,](#page-14-9) [2026\)](#page-14-9) to answer questions from HotpotQA [\(Yang et al.,](#page-16-7) [2018\)](#page-16-7) and MuSiQue [\(Trivedi et al.,](#page-15-6) [2022\)](#page-15-6) with access to a retriever. We reward exact-match accuracy and answering with fewer searches: the search-cost reward decreases by 1*/*8 per search, down to zero. The policy is conditioned on five weightings of these rewards and trained in one RL stage. We compare with the general-purpose method GDPO on the same rewards, and with AnySearch [\(Sun et al.,](#page-15-4) [2026\)](#page-15-4), which uses explicit search budgets and two training stages. We also include Search-R1 [\(Jin et al.,](#page-13-3) [2025\)](#page-13-3), trained on exact match alone. All methods use the same model, training data, and retriever [\(Appendix F.1\)](#page-39-1).

<span id="page-10-0"></span>![](_page_10_Figure_0.svg)

Figure 9: **Cost-aware search agent.** Exact-match accuracy versus mean searches per question on HotpotQA and MuSiQue. PowerRL and GDPO vary the cost weight, AnySearch varies the search budget, and Search-R1 uses a single accuracy objective.

On both benchmarks, PowerRL exceeds AnySearch's best exact-match accuracy while making fewer searches per question [\(Figure 9\)](#page-10-0). On HotpotQA, PowerRL reaches 44*.*1% with 1.21 searches on average, compared with AnySearch's 41*.*4% with 1.37. On MuSiQue, PowerRL reaches 23*.*8% with 1.46 searches, compared with 20*.*4% with 1.62.

The search limit stays fixed at eight per question. Changing only the cost weight from 0*.*8 to zero moves the same PowerRL agent from 0.09 to 3.60 searches per question on HotpotQA and from 0.03 to 4.47 on MuSiQue. HotpotQA exact match more than doubles, from 24*.*5% to 51*.*4%, exceeding Search-R1's 49*.*6% with fewer searches (3.60 versus 3.95). GDPO learns to stop searching at every preference level, even when the cost weight is zero [\(Figure 18\)](#page-41-0). [Appendix F.2](#page-40-0) reports the full results.

# **5 Related Work**

**Multi-objective reinforcement learning.** Multi-objective reinforcement learning studies policies under vector-valued rewards [\(Roijers et al.,](#page-15-0) [2013;](#page-15-0) [Hayes et al.,](#page-13-4) [2022\)](#page-13-4). For language models, the rewards are usually combined by a weighted sum, and GDPO [\(Liu et al.,](#page-14-5) [2026a\)](#page-14-5) and MO-GRPO [\(Ichihara et al.,](#page-13-0) [2026\)](#page-13-0) normalize each reward within the group before summing them [\(Section 2\)](#page-1-0). A weighted sum reaches only the convex part of the Pareto front [\(Das and](#page-12-7) [Dennis,](#page-12-7) [1997;](#page-12-7) [Vamplew et al.,](#page-15-7) [2008\)](#page-15-7). Nonlinear scalarizations address this limitation, including fair welfare functions [\(Siddique et al.,](#page-15-8) [2020;](#page-15-8) [Fan et al.,](#page-12-8) [2023\)](#page-12-8), general concave utilities [\(Zhang](#page-16-8) [et al.,](#page-16-8) [2020;](#page-16-8) [Reymond et al.,](#page-14-10) [2023\)](#page-14-10) and power means of the returns [\(Cousins,](#page-12-9) [2021;](#page-12-9) [Kim et al.,](#page-13-5) [2025\)](#page-13-5). The PowerRL objective has the same form as the *α*-fair family from network resource allocation [\(Kelly et al.,](#page-13-6) [1998;](#page-13-6) [Mo and Walrand,](#page-14-2) [2000\)](#page-14-2). A concave scalarization makes the plug-in policy gradient biased, which [Ganesh et al.](#page-13-7) [\(2026\)](#page-13-7) control with multi-level Monte Carlo, whereas our closed-form group estimator avoids the plug-in [\(Section 3.2\)](#page-5-0).

**Preference-conditioned policies.** A single network conditioned on the preference can cover the whole front instead of one policy per weight vector [\(Abels et al.,](#page-12-3) [2019;](#page-12-3) [Yang et al.,](#page-16-2) [2019;](#page-16-2) [Reymond et al.,](#page-14-6) [2022\)](#page-14-6). For language models, Rewarded Soups [\(Ramé et al.,](#page-14-11) [2023\)](#page-14-11) interpolates the weights of models fine-tuned on single rewards, MODPO [\(Zhou et al.,](#page-17-0) [2024\)](#page-17-0) extends direct preference optimization to weighted objectives, and several methods state the preference in the prompt of a single model [\(Yang et al.,](#page-16-0) [2024;](#page-16-0) [Guo et al.,](#page-13-1) [2024;](#page-13-1) [Wang et al.,](#page-15-5) [2024a\)](#page-15-5). These methods

mostly rely on supervised or preference-based fine-tuning. We study on-policy reinforcement learning with verifiable rewards, where the gradient estimator determines which trade-offs the conditioned policy can reach.

**Likelihood and pass@***k* **objectives.** For a single objective, several works optimize a concave function of the success probability. MaxRL [\(Tajwar et al.,](#page-15-1) [2026\)](#page-15-1) maximizes the log-likelihood of success, and TailRL [\(Ramasubramanian et al.,](#page-14-3) [2026\)](#page-14-3) extends it to continuous rewards. Other works optimize pass@*k* and best-of-*N* performance directly [\(Walder and Karkhanis,](#page-15-9) [2025;](#page-15-9) [Tang](#page-15-10) [et al.,](#page-15-10) [2025;](#page-15-10) [Chow et al.,](#page-12-10) [2025\)](#page-12-10). Power functions of the success probability, which coincide with the PowerRL objective in the single-objective setting, have been used to interpolate between expected reward and maximum likelihood [\(Lin and Ie,](#page-14-12) [2026;](#page-14-12) [Zheng,](#page-17-1) [2026\)](#page-17-1) and to give difficult prompts more weight and more samples [\(Xiong et al.,](#page-16-9) [2026\)](#page-16-9). These works choose the power family for how it weights prompts of different difficulty. We instead arrive at it from two requirements on the balance between objectives [\(Theorem 1\)](#page-4-5), where the curvature determines how reward weights translate into outcomes.

**Task-specific preference control methods.** Preference control has mostly been addressed one task at a time, with a reward, conditioning scheme or curriculum designed for each task. This includes the control of reasoning length [\(Aggarwal and Welleck,](#page-12-5) [2025;](#page-12-5) [Hou et al.,](#page-13-8) [2026;](#page-13-8) [Xu](#page-16-10) [et al.,](#page-16-10) [2026;](#page-16-10) [Arora and Zanette,](#page-12-0) [2025;](#page-12-0) [Liang et al.,](#page-14-0) [2026\)](#page-14-0), edit-level rewards for code repair [\(Zhan](#page-16-1) [et al.,](#page-16-1) [2026\)](#page-16-1), and rewards for using fewer searches in search agents [\(Wang et al.,](#page-15-3) [2025;](#page-15-3) [Sun et al.,](#page-15-4) [2026\)](#page-15-4). PowerRL uses the same objective and estimator in all of these settings.

# **6 Conclusion**

The trade-off reached by RL can reflect the incentives of the update as well as conflict between objectives. A model may neglect one objective even when both are attainable, or fail to follow the requested preference when they conflict. PowerRL addresses this by making an objective increasingly worth improving as it becomes less satisfied, with the weights specifying a preferred relative balance. Across reasoning effort control, code debugging, and agentic search, the same update learns multiple preferences in one policy per task and improves on both GDPO and methods designed for each setting. Choosing reward weights is therefore only part of objective design: we must also decide how the value of improving each objective changes with its current performance.

# **Acknowledgements**

We acknowledge support from Impossible Inc, Amazon AGI, and Jane Street. This work used the DeltaAI resource at the National Center for Supercomputing Applications [\(Bode et al.,](#page-12-11) [2025\)](#page-12-11) through allocations CIS251389 and CIS260480 from the ACCESS program [\(Boerner et al.,](#page-12-12) [2023\)](#page-12-12). DeltaAI is supported by the National Science Foundation (award OAC 2320345) and the State of Illinois, and ACCESS is supported by National Science Foundation grants #2138259, #2138286, #2138307, #2137603, and #2138296. FT gratefully acknowledges the support from Qualcomm Innovation Fellowship and Bosch Research.

# **References**

- <span id="page-12-3"></span>Axel Abels, Diederik M. Roijers, Tom Lenaerts, Ann Nowé, and Denis Steckelmacher. Dynamic weights in multi-objective deep reinforcement learning. In *International Conference on Machine Learning (ICML)*, pages 11–20, 2019.
- <span id="page-12-5"></span>Pranjal Aggarwal and Sean Welleck. L1: Controlling how long a reasoning model thinks with reinforcement learning. In *Conference on Language Modeling (COLM)*, 2025.
- <span id="page-12-2"></span>Arash Ahmadian, Chris Cremer, Matthias Gallé, Marzieh Fadaee, Julia Kreutzer, Olivier Pietquin, Ahmet Üstün, and Sara Hooker. Back to basics: Revisiting REINFORCE-style optimization for learning from human feedback in LLMs. In *Annual Meeting of the Association for Computational Linguistics (ACL)*, pages 12248–12267, 2024.
- <span id="page-12-0"></span>Daman Arora and Andrea Zanette. Training language models to reason efficiently. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2025.
- <span id="page-12-11"></span>Brett Bode, Gregory Bauer, Laura Herriott, Volodymyr Kindratenko, and William Gropp. DeltaAI: A national resource for AI/ML research. In *Practice and Experience in Advanced Research Computing 2025: The Power of Collaboration (PEARC)*, 2025. doi: 10.1145/3708035. 3736062.
- <span id="page-12-12"></span>Timothy J. Boerner, Stephen Deems, Thomas R. Furlani, Shelley L. Knuth, and John Towns. ACCESS: Advancing innovation: NSF's advanced cyberinfrastructure coordination ecosystem: Services & support. In *Practice and Experience in Advanced Research Computing 2023: Computing for the Common Good (PEARC)*, pages 173–176, 2023. doi: 10.1145/3569951. 3597559.
- <span id="page-12-1"></span>Sem Borst, Neil Walton, and Bert Zwart. Network iso-elasticity and weighted *α*-fairness. *Performance Evaluation*, 70(11):995–1000, 2013. doi: 10.1016/j.peva.2013.07.003.
- <span id="page-12-6"></span>Miaosen Chai, Wang Bill Zhu, Shangshang Wang, Yejia Liu, Song Bian, Honghua Dong, Willie Neiswanger, and Robin Jia. Precise debugging benchmark: Is your LLM debugging or regenerating code? In *Advances in Neural Information Processing Systems (NeurIPS)*, 2026.
- <span id="page-12-13"></span>Mark Chen et al. Evaluating large language models trained on code. *arXiv preprint arXiv:2107.03374*, 2021.
- <span id="page-12-10"></span>Yinlam Chow, Guy Tennenholtz, Izzeddin Gur, Vincent Zhuang, Bo Dai, Aviral Kumar, Rishabh Agarwal, Sridhar Thiagarajan, Craig Boutilier, and Aleksandra Faust. Inference-aware finetuning for best-of-N sampling in large language models. In *International Conference on Learning Representations (ICLR)*, 2025.
- <span id="page-12-4"></span>Karl Cobbe, Vineet Kosaraju, Mohammad Bavarian, Mark Chen, Heewoo Jun, Lukasz Kaiser, Matthias Plappert, Jerry Tworek, Jacob Hilton, Reiichiro Nakano, Christopher Hesse, and John Schulman. Training verifiers to solve math word problems. *arXiv preprint arXiv:2110.14168*, 2021.
- <span id="page-12-9"></span>Cyrus Cousins. An axiomatic theory of provably-fair welfare-centric machine learning. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2021.
- <span id="page-12-7"></span>Indraneel Das and John E. Dennis. A closer look at drawbacks of minimizing weighted sums of objectives for Pareto set generation in multicriteria optimization problems. *Structural Optimization*, 14(1):63–69, 1997.
- <span id="page-12-8"></span>Zimeng Fan, Nianli Peng, Muhang Tian, and Brandon Fain. Welfare and fairness in multiobjective reinforcement learning. In *International Conference on Autonomous Agents and Multiagent Systems (AAMAS)*, pages 1991–1999, 2023.

- <span id="page-13-9"></span>Gongfan Fang, Xinyin Ma, and Xinchao Wang. Thinkless: LLM learns when to think. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2025.
- <span id="page-13-7"></span>Swetha Ganesh, Jason Chia, and Vaneet Aggarwal. Breaking the bias barrier in concave multiobjective reinforcement learning. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2026.
- <span id="page-13-2"></span>Daya Guo, Dejian Yang, Haowei Zhang, Junxiao Song, Peiyi Wang, Qihao Zhu, Runxin Xu, Ruoyu Zhang, Shirong Ma, Xiao Bi, et al. DeepSeek-R1 incentivizes reasoning in LLMs through reinforcement learning. *Nature*, 645:633–638, 2025.
- <span id="page-13-1"></span>Yiju Guo, Ganqu Cui, Lifan Yuan, Ning Ding, Zexu Sun, Bowen Sun, Huimin Chen, Ruobing Xie, Jie Zhou, Yankai Lin, Zhiyuan Liu, and Maosong Sun. Controllable preference optimization: Toward controllable multi-objective alignment. In *Conference on Empirical Methods in Natural Language Processing (EMNLP)*, pages 1437–1454, 2024.
- <span id="page-13-4"></span>Conor F. Hayes, Roxana Rădulescu, Eugenio Bargiacchi, Johan Källström, Matthew Macfarlane, Mathieu Reymond, Timothy Verstraeten, Luisa M. Zintgraf, Richard Dazeley, Fredrik Heintz, Enda Howley, Athirai A. Irissappane, Patrick Mannion, Ann Nowé, Gabriel Ramos, Marcello Restelli, Peter Vamplew, and Diederik M. Roijers. A practical guide to multi-objective reinforcement learning and planning. *Autonomous Agents and Multi-Agent Systems*, 36(1):26, 2022.
- <span id="page-13-8"></span>Bairu Hou, Yang Zhang, Jiabao Ji, Yujian Liu, Kaizhi Qian, Jacob Andreas, and Shiyu Chang. ThinkPrune: Pruning long chain-of-thought of LLMs via reinforcement learning. *Transactions on Machine Learning Research*, 2026.
- <span id="page-13-0"></span>Yuki Ichihara, Yuu Jinnai, Tetsuro Morimura, Mitsuki Sakamoto, Ryota Mitsuhashi, and Eiji Uchibe. MO-GRPO: Mitigating reward hacking of group relative policy optimization on multi-objective problems. *Transactions of the Association for Computational Linguistics*, 14: 1867–1882, 2026.
- <span id="page-13-10"></span>Naman Jain, King Han, Alex Gu, Wen-Ding Li, Fanjia Yan, Tianjun Zhang, Sida Wang, Armando Solar-Lezama, Koushik Sen, and Ion Stoica. LiveCodeBench: Holistic and contamination free evaluation of large language models for code. In *International Conference on Learning Representations (ICLR)*, 2025.
- <span id="page-13-3"></span>Bowen Jin, Hansi Zeng, Zhenrui Yue, Jinsung Yoon, Sercan Arik, Dong Wang, Hamed Zamani, and Jiawei Han. Search-R1: Training LLMs to reason and leverage search engines with reinforcement learning. In *Conference on Language Modeling (COLM)*, 2025.
- <span id="page-13-11"></span>Vladimir Karpukhin, Barlas Oğuz, Sewon Min, Patrick Lewis, Ledell Wu, Sergey Edunov, Danqi Chen, and Wen-tau Yih. Dense passage retrieval for open-domain question answering. In *Conference on Empirical Methods in Natural Language Processing (EMNLP)*, pages 6769–6781, 2020.
- <span id="page-13-6"></span>Frank P. Kelly, Aman K. Maulloo, and David K. H. Tan. Rate control for communication networks: Shadow prices, proportional fairness and stability. *Journal of the Operational Research Society*, 49(3):237–252, 1998.
- <span id="page-13-5"></span>Cheol Woo Kim, Jai Moondra, Shresth Verma, Madeleine Pollack, Lingkai Kong, Milind Tambe, and Swati Gupta. Navigating the social welfare frontier: Portfolios for multi-objective reinforcement learning. In *International Conference on Machine Learning (ICML)*, pages 30631–30653, 2025.

- <span id="page-14-4"></span>Wouter Kool, Herke van Hoof, and Max Welling. Buy 4 REINFORCE samples, get a baseline for free! In *ICLR Workshop on Deep RL Meets Structured Prediction*, 2019.
- <span id="page-14-0"></span>Kun Liang, Clive Bai, Xin Xu, Chenming Tang, Sanwoo Lee, Weijie Liu, Saiyong Yang, and Yunfang Wu. ORBIT: On-policy exploration-exploitation for controllable multi-budget reasoning. In *Findings of the Association for Computational Linguistics: EMNLP 2026*, pages 718–733, 2026.
- <span id="page-14-13"></span>Hunter Lightman, Vineet Kosaraju, Yuri Burda, Harrison Edwards, Bowen Baker, Teddy Lee, Jan Leike, John Schulman, Ilya Sutskever, and Karl Cobbe. Let's verify step by step. In *International Conference on Learning Representations (ICLR)*, 2024.
- <span id="page-14-12"></span>Chu-Cheng Lin and Eugene Ie. How fast should a model commit to supervision? Training reasoning models on the Tsallis loss continuum. *arXiv preprint arXiv:2604.25907*, 2026.
- <span id="page-14-5"></span>Shih-Yang Liu, Xin Dong, Ximing Lu, Shizhe Diao, Peter Belcak, Mingjie Liu, Min-Hung Chen, Hongxu Yin, Yu-Chiang Frank Wang, Kwang-Ting Cheng, Yejin Choi, Jan Kautz, and Pavlo Molchanov. GDPO: Group reward-decoupled normalization policy optimization for multi-reward RL optimization. In *International Conference on Machine Learning (ICML)*, pages 75978–76000, 2026a.
- <span id="page-14-1"></span>Wei Liu, Ruochen Zhou, Yiyun Deng, Yuzhen Huang, Junteng Liu, Yuntian Deng, Yizhe Zhang, and Junxian He. Learn to reason efficiently with adaptive length-based reward shaping. In *International Conference on Learning Representations (ICLR)*, 2026b.
- <span id="page-14-8"></span>Michael Luo, Sijun Tan, Justin Wong, Xiaoxiang Shi, William Y. Tang, Manan Roongta, Colin Cai, Jeffrey Luo, Tianjun Zhang, Li Erran Li, Raluca Ada Popa, and Ion Stoica. DeepScaleR: Surpassing O1-preview with a 1.5B model by scaling RL. Blog post, 2025. URL [https://pretty-radio-b75.notion.site/DeepScaleR-Surpassing-O1-](https://pretty-radio-b75.notion.site/DeepScaleR-Surpassing-O1-Preview-with-a-1-5B-Model-by-Scaling-RL-19681902c1468005bed8ca303013a4e2) [Preview-with-a-1-5B-Model-by-Scaling-RL-19681902c1468005bed8ca303013a4e2](https://pretty-radio-b75.notion.site/DeepScaleR-Surpassing-O1-Preview-with-a-1-5B-Model-by-Scaling-RL-19681902c1468005bed8ca303013a4e2).
- <span id="page-14-2"></span>Jeonghoon Mo and Jean Walrand. Fair end-to-end window-based congestion control. *IEEE/ACM Transactions on Networking*, 8(5):556–567, 2000.
- <span id="page-14-7"></span>OpenAI. OpenAI o3-mini. Blog post, January 2025. URL [https://openai.com/index/openai](https://openai.com/index/openai-o3-mini/)[o3-mini/](https://openai.com/index/openai-o3-mini/).
- <span id="page-14-9"></span>Qwen Team. Qwen3.5: Towards native multimodal agents. Blog post, February 2026. URL <https://qwen.ai/blog?id=qwen3.5>.
- <span id="page-14-3"></span>Shrinivas Ramasubramanian, Daman Arora, Fahim Tajwar, Guanning Zeng, et al. Tail-likelihood reinforcement learning. *arXiv preprint arXiv:2609.02987*, 2026.
- <span id="page-14-11"></span>Alexandre Ramé, Guillaume Couairon, Corentin Dancette, Jean-Baptiste Gaya, Mustafa Shukor, Laure Soulier, and Matthieu Cord. Rewarded soups: Towards Pareto-optimal alignment by interpolating weights fine-tuned on diverse rewards. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2023.
- <span id="page-14-6"></span>Mathieu Reymond, Eugenio Bargiacchi, and Ann Nowé. Pareto conditioned networks. In *International Conference on Autonomous Agents and Multiagent Systems (AAMAS)*, 2022.
- <span id="page-14-10"></span>Mathieu Reymond, Conor F. Hayes, Denis Steckelmacher, Diederik M. Roijers, and Ann Nowé. Actor-critic multi-objective reinforcement learning for non-linear utility functions. *Autonomous Agents and Multi-Agent Systems*, 37(2), 2023.

- <span id="page-15-0"></span>Diederik M. Roijers, Peter Vamplew, Shimon Whiteson, and Richard Dazeley. A survey of multi-objective sequential decision-making. *Journal of Artificial Intelligence Research*, 48: 67–113, 2013.
- <span id="page-15-11"></span>Tom Schaul, Diana Borsa, Joseph Modayil, and Razvan Pascanu. Ray interference: a source of plateaus in deep reinforcement learning. *arXiv preprint arXiv:1904.11455*, 2019.
- <span id="page-15-2"></span>Zhihong Shao, Peiyi Wang, Qihao Zhu, Runxin Xu, Junxiao Song, Xiao Bi, Haowei Zhang, Mingchuan Zhang, Y. K. Li, Y. Wu, and Daya Guo. DeepSeekMath: Pushing the limits of mathematical reasoning in open language models. *arXiv preprint arXiv:2402.03300*, 2024.
- <span id="page-15-12"></span>Masaaki Sibuya. Generalized hypergeometric, digamma and trigamma distributions. *Annals of the Institute of Statistical Mathematics*, 31:373–390, 1979.
- <span id="page-15-8"></span>Umer Siddique, Paul Weng, and Matthieu Zimmer. Learning fair policies in multi-objective (deep) reinforcement learning with average and discounted rewards. In *International Conference on Machine Learning (ICML)*, pages 8905–8915, 2020.
- <span id="page-15-4"></span>Xiaowei Sun, Jin Li, Yili Hong, Yikun Fu, and Yanghua Xiao. One policy, any budget: Internalizing budget-aware search via reinforcement learning. *arXiv preprint arXiv:2609.00813*, 2026.
- <span id="page-15-1"></span>Fahim Tajwar, Guanning Zeng, Yueer Zhou, Yuda Song, Daman Arora, Yiding Jiang, Jeff Schneider, Ruslan Salakhutdinov, Haiwen Feng, and Andrea Zanette. Maximum likelihood reinforcement learning. In *International Conference on Machine Learning (ICML)*, pages 118190–118245, 2026.
- <span id="page-15-10"></span>Yunhao Tang, Kunhao Zheng, Gabriel Synnaeve, and Rémi Munos. Optimizing language models for inference time objectives using reinforcement learning. In *International Conference on Machine Learning (ICML)*, pages 59066–59085, 2025.
- <span id="page-15-6"></span>Harsh Trivedi, Niranjan Balasubramanian, Tushar Khot, and Ashish Sabharwal. MuSiQue: Multihop questions via single-hop question composition. *Transactions of the Association for Computational Linguistics*, 10:539–554, 2022.
- <span id="page-15-13"></span>Songjun Tu, Jiahao Lin, Qichao Zhang, Xiangyu Tian, Linjing Li, Xiangyuan Lan, and Dongbin Zhao. Learning when to think: Shaping adaptive reasoning in R1-style models via multi-stage RL. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2025.
- <span id="page-15-7"></span>Peter Vamplew, John Yearwood, Richard Dazeley, and Adam Berry. On the limitations of scalarisation for multi-objective reinforcement learning of Pareto fronts. In *AI 2008: Advances in Artificial Intelligence*, Lecture Notes in Computer Science, pages 372–378, 2008.
- <span id="page-15-9"></span>Christian Walder and Deep Tejas Karkhanis. Pass@K policy optimization: Solving harder reinforcement learning problems. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2025.
- <span id="page-15-5"></span>Haoxiang Wang, Yong Lin, Wei Xiong, Rui Yang, Shizhe Diao, Shuang Qiu, Han Zhao, and Tong Zhang. Arithmetic control of LLMs for diverse user preferences: Directional preference alignment with multi-objective rewards. In *Annual Meeting of the Association for Computational Linguistics (ACL)*, pages 8642–8655, 2024a.
- <span id="page-15-3"></span>Hongru Wang, Cheng Qian, Wanjun Zhong, Xiusi Chen, Jiahao Qiu, Shijue Huang, Bowen Jin, Mengdi Wang, Kam-Fai Wong, and Heng Ji. Acting less is reasoning more! Teaching model to act efficiently. *arXiv preprint arXiv:2504.14870*, 2025.

- <span id="page-16-13"></span>Liang Wang, Nan Yang, Xiaolong Huang, Binxing Jiao, Linjun Yang, Daxin Jiang, Rangan Majumder, and Furu Wei. Text embeddings by weakly-supervised contrastive pre-training. *arXiv preprint arXiv:2212.03533*, 2022.
- <span id="page-16-6"></span>Yubo Wang, Xueguang Ma, Ge Zhang, Yuansheng Ni, Abhranil Chandra, Shiguang Guo, Weiming Ren, Aaran Arulraj, Xuan He, Ziyan Jiang, et al. MMLU-Pro: A more robust and challenging multi-task language understanding benchmark. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2024b.
- <span id="page-16-4"></span>Xiaomi LLM-Core Team. MiMo-V2-Flash technical report. *arXiv preprint arXiv:2601.02780*, 2026.
- <span id="page-16-9"></span>Wei Xiong, Chenlu Ye, Baohao Liao, Hanze Dong, Xinxing Xu, Christof Monz, Jiang Bian, Nan Jiang, and Tong Zhang. Reinforce-Ada: An adaptive sampling framework under non-linear RL objectives. In *Conference on Language Modeling (COLM)*, 2026.
- <span id="page-16-10"></span>Yuhui Xu, Hanze Dong, Lei Wang, Doyen Sahoo, Junnan Li, and Caiming Xiong. Scalable chain of thoughts via elastic reasoning. In *International Conference on Learning Representations (ICLR)*, 2026.
- <span id="page-16-3"></span>An Yang et al. Qwen3 technical report. *arXiv preprint arXiv:2505.09388*, 2025a.
- <span id="page-16-12"></span>John Yang, Kilian Lieret, Carlos E. Jimenez, Alexander Wettig, Kabir Khandpur, Yanzhe Zhang, Binyuan Hui, Ofir Press, Ludwig Schmidt, and Diyi Yang. SWE-smith: Scaling data for software engineering agents. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2025b.
- <span id="page-16-0"></span>Rui Yang, Xiaoman Pan, Feng Luo, Shuang Qiu, Han Zhong, Dong Yu, and Jianshu Chen. Rewards-in-context: Multi-objective alignment of foundation models with dynamic preference adjustment. In *International Conference on Machine Learning (ICML)*, pages 56276–56297, 2024.
- <span id="page-16-2"></span>Runzhe Yang, Xingyuan Sun, and Karthik Narasimhan. A generalized algorithm for multiobjective reinforcement learning and policy adaptation. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2019.
- <span id="page-16-7"></span>Zhilin Yang, Peng Qi, Saizheng Zhang, Yoshua Bengio, William W. Cohen, Ruslan Salakhutdinov, and Christopher D. Manning. HotpotQA: A dataset for diverse, explainable multi-hop question answering. In *Conference on Empirical Methods in Natural Language Processing (EMNLP)*, 2018.
- <span id="page-16-5"></span>Qiying Yu, Zheng Zhang, Ruofei Zhu, Yufeng Yuan, Xiaochen Zuo, Yu Yue, Weinan Dai, Tiantian Fan, Gaohong Liu, Juncai Liu, et al. DAPO: An open-source LLM reinforcement learning system at scale. In *Advances in Neural Information Processing Systems (NeurIPS)*, pages 113222–113244, 2025.
- <span id="page-16-1"></span>Yunkai Zhan, Miaosen Chai, Shangshang Wang, Jike Zhong, Yuqing Yang, Deqing Fu, Serina Chang, and Wang Bill Zhu. PreciseCoder: Faithful and generalizable debugging beyond unit-test rewards. *arXiv preprint arXiv:2610.18755*, 2026.
- <span id="page-16-11"></span>Jiajie Zhang, Nianyi Lin, Lei Hou, Ling Feng, and Juanzi Li. AdaptThink: Reasoning models can learn when to think. In *Conference on Empirical Methods in Natural Language Processing (EMNLP)*, pages 3716–3730, 2025.
- <span id="page-16-8"></span>Junyu Zhang, Alec Koppel, Amrit Singh Bedi, Csaba Szepesvári, and Mengdi Wang. Variational policy gradient method for reinforcement learning with general utilities. In *Advances in Neural Information Processing Systems (NeurIPS)*, 2020.

- <span id="page-17-1"></span>Yifu Zheng. RL2ML: Finite-rollout surrogate objectives from reinforcement learning to maximum likelihood. *arXiv preprint arXiv:2605.30154*, 2026.
- <span id="page-17-0"></span>Zhanhui Zhou, Jie Liu, Jing Shao, Xiangyu Yue, Chao Yang, Wanli Ouyang, and Yu Qiao. Beyond one-preference-fits-all alignment: Multi-objective direct preference optimization. In *Findings of the Association for Computational Linguistics: ACL 2024*, pages 10586–10613, 2024.
- <span id="page-17-2"></span>Terry Yue Zhuo, Minh Chien Vu, Jenny Chim, Han Hu, Wenhao Yu, Ratnadira Widyasari, et al. BigCodeBench: Benchmarking code generation with diverse function calls and complex instructions. In *International Conference on Learning Representations (ICLR)*, 2025.

# **Appendix**

| A | Theory |                                                                    | 20 |
|---|--------|--------------------------------------------------------------------|----|
|   | A.1    | Implicit Utilities of Group-Based Estimators<br>                   | 20 |
|   | A.2    | The Joint and Preference Decomposition<br>                         | 22 |
|   | A.3    | Characterization of Power Utilities<br>                            | 25 |
|   | A.4    | The Gradient and Training Dynamics<br>                             | 26 |
|   | A.5    | The Estimator for Binary Rewards<br>                               | 27 |
|   | A.6    | The Estimator for Continuous Rewards<br>                           | 28 |
| B |        | Maze Navigation                                                    | 29 |
|   | B.1    | Task and Setup<br>                                                 | 29 |
|   | B.2    | The Exponent<br>r<br>Trades Convergence Speed Against Coverage<br> | 30 |
|   | B.3    | The Endpoints of PowerRL Are Highly Predictable<br>                | 32 |
| C |        | GSM8K                                                              | 33 |
|   | C.1    | Setup<br>                                                          | 33 |
|   | C.2    | Per-Level Results<br>                                              | 34 |
|   | C.3    | Training Curves for Different Estimators<br>                       | 35 |
| D |        | Reasoning Effort Control                                           | 36 |
|   | D.1    | Setup<br>                                                          | 36 |
|   | D.2    | Hypervolume, Per-Level Results and Training Curves<br>             | 37 |
| E |        | Precise Code Debugging                                             | 38 |
|   | E.1    | Setup<br>                                                          | 38 |
|   | E.2    | Hypervolume, Per-Level Results and Training Curves<br>             | 39 |
| F |        | Search Agent                                                       | 40 |
|   | F.1    | Setup<br>                                                          | 40 |
|   | F.2    | Hypervolume, Per-Level Results and Training Curves<br>             | 41 |

#### <span id="page-19-1"></span>A Theory

This section derives the implicit utilities of Section 2 (Section A.1), derives the joint and preference components (Section A.2), characterizes the power utilities (Section A.3), relates them to the training dynamics (Section A.4), and proves the claims about the estimator in Section 3.2 (Sections A.5 and A.6). The group holds  $G \geq 2$  rollouts  $Y_1, \ldots, Y_G$  drawn independently from  $\pi_{\theta}$ , with scores  $\psi_j = \nabla_{\theta} \log \pi_{\theta}(Y_j)$ , so that  $\mathbb{E}[\psi_j] = 0$  and  $\nabla_{\theta} \mathbb{E}[f(Y_j)] = \mathbb{E}[f(Y_j) \psi_j]$  for any reward f. An advantage  $A_j$  gives the update direction  $\sum_j A_j \psi_j$  (Algorithm 1).

# <span id="page-19-0"></span>A.1 Implicit Utilities of Group-Based Estimators

This section derives the factors h' of Table 2: in a large group, the expected update of each estimator of Section 2 weights the gradient  $\nabla_{\theta} p_i$  of objective i by  $\lambda_i h'(p_i)$ . We first derive the factors, then give the utilities that they integrate to, and finally discuss GRPO and groups of finite size.

<span id="page-19-2"></span>Table 2: Factor h'(p) induced by each estimator, with its shape and its limits for rare  $(p \to 0)$  and nearly solved  $(p \to 1)$  objectives.

| Method            | h'(p)             | Shape               | $p \to 0$ | $p \rightarrow 1$ |
|-------------------|-------------------|---------------------|-----------|-------------------|
| RLOO, GRPO        | 1                 | Constant            | 1         | 1                 |
| GDPO              | $1/\sqrt{p(1-p)}$ | Symmetric U-shape   | $\infty$  | $\infty$          |
| PowerRL $(r < 1)$ | $p^{r-1}$         | Strictly decreasing | $\infty$  | 1                 |
| r = 0.5           | $1/\sqrt{p}$      | Strictly decreasing | $\infty$  | 1                 |

**Setting.** Fix a prompt with m binary rewards  $R_i(y) \in \{0,1\}$  and success rates  $p_i \in (0,1)$ . Write  $R_{ij} = R_i(Y_j)$  for the reward of rollout j on objective i and  $R_j^{\lambda} = \sum_i \lambda_i R_{ij}$  for its weighted reward. The set of responses is finite, so the score is bounded. Let  $\Delta_G = \frac{1}{G} \sum_j A_j \psi_j$  be the group-averaged update in Algorithm 1.

**From advantages to factors.** RLOO, GRPO and GDPO all subtract a group mean from the rewards of a rollout, and GRPO and GDPO also divide by a group standard deviation:

| Method | Advantage of rollout $j$                                  | Group statistics                                                                                     |
|--------|-----------------------------------------------------------|------------------------------------------------------------------------------------------------------|
| RLOO   | $R_j^{\lambda} - \bar{R}_{-j}^{\lambda}$                  | $\bar{R}_{-j}^{\lambda}$ : mean of the weighted rewards of the other $G-1$ rollouts                  |
| GRPO   | $(R_j^\lambda - \bar{R}^\lambda)/\hat{s}$                 | $\bar{R}^{\lambda}$ , $\hat{s}$ : mean and standard deviation of the weighted rewards in the group   |
| GDPO   | $\sum_{i} \lambda_{i} (R_{ij} - \bar{R}_{i})/\hat{s}_{i}$ | $\bar{R}_i$ , $\hat{s}_i$ : mean and standard deviation of the rewards of objective $i$ in the group |

An advantage whose standard deviation is zero is set to zero.

In a large group these statistics take their values under the policy:  $\bar{R}^{\lambda}$  and  $\bar{R}_{-j}^{\lambda}$  converge to  $\sum_{i} \lambda_{i} p_{i}$ ,  $\hat{s}$  to  $\sigma$  with  $\sigma^{2} = \operatorname{Var}_{y \sim \pi_{\theta}} \left( \sum_{i} \lambda_{i} R_{i}(y) \right)$ ,  $\bar{R}_{i}$  to  $p_{i}$  and  $\hat{s}_{i}$  to  $\sqrt{p_{i}(1-p_{i})}$ . The advantage of a response y then takes the same form for all three methods,

$$A(y) = \sum_{i=1}^{m} g_i (R_i(y) - p_i),$$
(10)

with one coefficient per objective:  $g_i = \lambda_i$  for RLOO,  $g_i = \lambda_i/\sigma$  for GRPO and  $g_i = \lambda_i/\sqrt{p_i(1-p_i)}$  for GDPO. The score identities give  $\mathbb{E}[(R_i(y) - p_i) \psi(y)] = \nabla_{\theta} p_i$ , so the expected update per

rollout is  $\mathbb{E}[A(y)\,\psi(y)] = \sum_i g_i \,\nabla_{\theta} p_i$ . As  $G \to \infty$ , the expected update of each method on the prompt therefore converges to

$$\mathbb{E}[\Delta_G] \longrightarrow \sum_{i=1}^m g_i \, \nabla_\theta p_i = \sum_{i=1}^m \lambda_i \, h'(p_i) \, \nabla_\theta p_i,$$

with h'(p) = 1 for RLOO and  $h'(p) = 1/\sqrt{p(1-p)}$  for GDPO. The limit of GRPO is that of RLOO divided by  $\sigma$ , which requires  $\sigma > 0$  and is shared by all objectives of the prompt, so Table 2 lists h' = 1 for GRPO as well.

For RLOO the statement is an equality at every G: the mean subtracted from rollout j is computed from the other rollouts, which are independent of  $Y_j$ , so its product with  $\psi_j$  has expectation zero. For GRPO and GDPO, the rollouts of a group are exchangeable, so  $\mathbb{E}[\Delta_G] = \mathbb{E}[A_j\psi_j]$  for any j, and the group statistics converge by the law of large numbers. The limit can be taken inside the expectation because the normalized advantages of a group have mean square at most one at every G and the score is bounded.

The factor of PowerRL comes from its objective: the gradient (5) has the factor  $p^{r-1}$ , and the expected update of the PowerRL estimator is the order-G truncation of this gradient (Proposition 5), which converges to it (Section A.5).

Each factor integrates to a utility. The factors above are what justifies calling h an implicit utility in Section 2: for RLOO, GDPO and PowerRL the factor of objective i depends on  $p_i$  alone, so the expected update is the gradient of a function of the success rates. Let h be an antiderivative of h' and  $U(p) = \sum_i \lambda_i h(p_i)$ . By the chain rule  $\sum_i \lambda_i h'(p_i) \nabla_{\theta} p_i = \nabla_{\theta} U(p_1, \dots, p_m)$ , so the update on every prompt ascends U. The utilities are

$$h(p) = p$$
 (RLOO and GRPO),  $h(p) = 2\arcsin\sqrt{p}$  (GDPO),  $h(p) = \frac{p^r - 1}{r}$  (PowerRL).

The last is the utility  $u_r$  of (4), whose limit at r=0 is  $\log p$ . For a binary objective, MaxRL (Tajwar et al., 2026) averages the scores of successful rollouts. In the large-group limit this gives  $\mathbb{E}[\psi_j \mid R_{ij} = 1] = \nabla_\theta p_i/p_i$ , so applying MaxRL to each objective separately gives the coefficient  $\lambda_i/p_i$ . The first utility is linear and the power utility is strictly concave for r < 1. The utility of GDPO is concave for  $p < \frac{1}{2}$  and convex for  $p > \frac{1}{2}$ , since its factor  $1/\sqrt{p(1-p)}$  decreases up to  $p = \frac{1}{2}$  and increases afterwards. This is the shape behind Proposition 3(ii).

**GRPO** shares the factor of RLOO. Table 2 lists the factor h' = 1 of RLOO for GRPO, although GRPO also divides the advantage by the standard deviation of the group. The reason is that its coefficients  $g_i = \lambda_i/\sigma$  are those of RLOO divided by one positive number. The two methods therefore give the objectives of a prompt the same relative coefficients, and the preference component of GRPO has the sign of  $\lambda_1 - \lambda_2$  at every policy (Proposition 3(i)). The factor  $1/\sigma$  changes from prompt to prompt, so the two methods weight the prompts of a batch differently. It cannot be absorbed into h, since  $\sigma$  depends on how often the objectives succeed together, which the success rates do not determine.

Factors at a finite group size. The factors of Table 2 are large-group limits. At a finite G they change as follows.

*RLOO and PowerRL*. The factor of RLOO is exact and the factor of PowerRL is the truncated series  $\sum_{k < G} c_k (1-p)^k$  of Section A.5, which is decreasing in p and finite at p = 0. Its value at p = 0 is  $\Gamma(G+1-r)/(\Gamma(G)\Gamma(2-r))$ , which bounds the ratio between the factors of two objectives. When the ratio of two weights exceeds this bound, the sign of the preference

component does not change, and the objective with the lower success rate is still amplified by up to this bound.

GDPO. The normalized reward of a rollout on objective i depends on its own outcome and on the number N of successes among the other G-1 rollouts: it equals  $\sqrt{(G-1-N)/(N+1)}$  for a success and  $-\sqrt{N/(G-N)}$  for a failure. The other rollouts are independent of the rollout itself, so the expected update  $\mathbb{E}[\Delta_G]$  is exactly  $\sum_i \lambda_i w_G(p_i) \nabla_{\theta} p_i$ , where the factor  $w_G$  is the gap between the two expected values,

$$w_G(p) = \mathbb{E}\left[\sqrt{\frac{G-1-N}{N+1}}\right] + \mathbb{E}\left[\sqrt{\frac{N}{G-N}}\right], \qquad N \sim \text{Binomial}(G-1, p). \tag{11}$$

This factor is symmetric about  $p = \frac{1}{2}$  and equals  $\sqrt{G-1}$  at p = 0 and p = 1. GDPO also normalizes the summed advantages over the batch. Their batch mean is already zero, so this step divides all advantages by one positive number, and we analyze the update before it.

GRPO. The expected update of GRPO has no such form at a finite G. The standard deviation  $\hat{s}$  of a group is computed from the weighted reward, so it is shared by all objectives and depends on their joint outcomes. The advantages of a group do not change when all of its rewards are multiplied by a positive constant. A group whose responses differ only in a reward with a small weight therefore contributes an update of the same size as a group whose responses differ in a reward with a large weight. The factor h'(p) = 1 is recovered as  $G \to \infty$ , where every group of a prompt is divided by the same  $\sigma$ . The consequence on GSM8K is shown in Appendix C.3.

#### <span id="page-21-0"></span>A.2 The Joint and Preference Decomposition

The preference component and the restoring force both follow from one decomposition of the gradient of an implicit utility. We state it for m objectives.

**Decomposition.** Fix a prompt with m binary objectives and an implicit utility  $U(p) = \sum_i \lambda_i h(p_i)$  of the success rates, with h differentiable on (0,1). Write  $g_i = \lambda_i h'(p_i)$ ,  $\bar{g} = \frac{1}{m} \sum_i g_i$  and  $\mathbf{1} = (1, \dots, 1)$ . The gradient of U is the sum of two components,

$$\nabla U(p) = \underbrace{\bar{g} \mathbf{1}}_{\text{joint}} + \underbrace{(g - \bar{g} \mathbf{1})}_{\text{preference}},$$

where the preference component  $b(p) = g - \bar{g} \mathbf{1}$  lies in the subspace  $V = \{v : \sum_i v_i = 0\}$ . The two components are orthogonal because  $\mathbf{1}^{\top}b(p) = \sum_i g_i - m\bar{g} = 0$ . With two objectives,  $\bar{g} = g_+/2$  and  $b(p) = \frac{g_-}{2}(1,-1)$ , where  $g_+ = g_1 + g_2$  and  $g_- = g_1 - g_2$ .

**Responses.** The update (2) is an average over responses.

<span id="page-21-1"></span>
$$\sum_{i=1}^{m} g_i \nabla_{\theta} p_i = \mathbb{E}_{y \sim \pi_{\theta}} \left[ A(y) \nabla_{\theta} \log \pi_{\theta}(y) \right], \qquad A(y) = \sum_{i=1}^{m} g_i \left( R_i(y) - p_i \right), \tag{12}$$

Indeed,  $p_i = \mathbb{E}_{y \sim \pi_{\theta}}[R_i(y)]$  gives  $\nabla_{\theta} p_i = \mathbb{E}_{y \sim \pi_{\theta}}[R_i(y) \nabla_{\theta} \log \pi_{\theta}(y)]$ , and  $p_i$  can be subtracted from  $R_i(y)$  because  $\mathbb{E}_{y \sim \pi_{\theta}}[\nabla_{\theta} \log \pi_{\theta}(y)] = 0$ . With two objectives,  $g_1 = (g_+ + g_-)/2$  and  $g_2 = (g_+ - g_-)/2$ , so the advantage of a response is

<span id="page-21-2"></span>
$$A(y) = a_0 + \frac{g_+}{2} \left( R_1(y) + R_2(y) \right) + \frac{g_-}{2} \left( R_1(y) - R_2(y) \right), \tag{13}$$

where  $a_0 = -\sum_i g_i p_i$  is the same for every response. A response that satisfies both objectives therefore exceeds one that satisfies neither by  $g_+$ , and the two kinds of response that satisfy one objective differ by  $g_-$ .

**Preference.** A direction  $v \in V$  moves success between the objectives and keeps the sum of the success rates. Along every such direction the derivative of U is  $\nabla U^{\top}v = \bar{g} \mathbf{1}^{\top}v + b^{\top}v = b(p)^{\top}v$ , so the joint component does not contribute. The preference component vanishes if and only if  $g_1 = \cdots = g_m$ , and we call such a p balanced.

**Proposition 2** (Restoring force). Let h be strictly concave, let  $p^*$  be balanced, and let  $v \in V$  with  $v \neq 0$ . Along  $p_t = p^* + tv$ , for t > 0 with  $p_t \in (0,1)^m$ , the pull  $-b(p_t)^\top v$  of the preference component back toward  $p^*$  is positive and strictly increasing in t. In particular no other point  $p^* + v$  with  $v \in V$  is balanced.

**Proof.** Since  $\mathbf{1}^{\top}v = 0$ , the pull is  $-b(p_t)^{\top}v = -\sum_i \lambda_i \, h'(p_i^{\star} + t \, v_i) \, v_i$ . It is zero at t = 0 because  $p^{\star}$  is balanced. Since h' is strictly decreasing, every term with  $v_i \neq 0$  is strictly increasing in t, so the pull is strictly increasing and positive for t > 0, and  $b(p_t) \neq 0$ .

Proposition 3 evaluates the preference component for the three utilities of Section A.1.

<span id="page-22-0"></span>**Proposition 3** (Preference components of the three methods). Take two objectives with weights  $\lambda_1, \lambda_2 > 0$  and success rates  $p \in (0,1)^2$ . The preference component  $g_- = \lambda_1 h'(p_1) - \lambda_2 h'(p_2)$  favors objective 1 where it is positive and objective 2 where it is negative. A balance, where  $g_- = 0$ , is stable if, as the policy moves along (1,-1) toward objective 1,  $g_-$  is positive just before the balance and negative just after it, so that the update points back toward the balance from either side. This is the definition of Section A.3 for two objectives. A balance is unstable if these signs are reversed.

- (i) Weighted sum (RLOO and GRPO). Here  $g_- = \lambda_1 \lambda_2$  at every policy. With equal weights the preference component vanishes everywhere. Otherwise it favors the objective with the larger weight at every policy.
- (ii) GDPO, with  $h(p) = 2 \arcsin \sqrt{p}$ . With equal weights  $g_-$  favors the objective with the higher success rate in the upper right triangle  $p_1 + p_2 > 1$  and the one with the lower success rate in the lower left triangle  $p_1 + p_2 < 1$ . For any weights,  $g_-$  has the sign of  $\lambda_1 \lambda_2$  on the diagonal  $p_1 = p_2$ , and a balance is stable in the lower left triangle and unstable in the upper right triangle, where a policy that moves toward one objective is pushed further toward it.
- (iii) PowerRL, with r < 1 and  $\kappa = 1/(1-r)$ . The preference component vanishes exactly on the balance line  $p_1/p_2 = (\lambda_1/\lambda_2)^{\kappa}$ , a ray from the origin that moves continuously with the weights. It points toward the balance line from either side, and the pull grows as either success rate moves away from the line. With m objectives the preference component of PowerRL vanishes exactly on the ray  $p_i \propto \lambda_i^{\kappa}$ .

**Proof.** Write  $g_i = \lambda_i h'(p_i)$ , so that  $g_- = g_1 - g_2$ . As the policy moves along (1, -1) toward objective 1,  $g_-$  changes at the rate  $\lambda_1 h''(p_1) + \lambda_2 h''(p_2)$ . Since  $g_- = 0$  at a balance, the balance is stable when this rate is negative and unstable when it is positive.

- (i) Here h'=1 and  $g_1-g_2=\lambda_1-\lambda_2$ .
- (ii), equal weights. Here  $h'(p) = (p(1-p))^{-1/2}$  and  $p(1-p) = \frac{1}{4} (p \frac{1}{2})^2$ , so h'(p) grows with  $|p \frac{1}{2}|$ , and  $g_1 > g_2$  if and only if  $|p_1 \frac{1}{2}| > |p_2 \frac{1}{2}|$ . Since  $(p_1 \frac{1}{2})^2 (p_2 \frac{1}{2})^2 = (p_1 p_2)(p_1 + p_2 1)$ , this favors the higher success rate exactly when  $p_1 + p_2 > 1$ .
- (ii), any weights. On the diagonal,  $g_1 g_2 = (\lambda_1 \lambda_2) h'(p_1)$ . At a balance  $\lambda_1 h'(p_1) = \lambda_2 h'(p_2)$ , and factoring this common value out of the rate gives  $\lambda_1 h'(p_1) [\phi(p_1) + \phi(p_2)]$  with  $\phi = h''/h'$ , that is,  $\phi(p) = \frac{1}{2(1-p)} \frac{1}{2p}$ . The function  $\phi$  is increasing and  $\phi(1-p) = -\phi(p)$ . If  $p_1 + p_2 > 1$  then  $p_2 > 1 p_1$ , so  $\phi(p_2) > -\phi(p_1)$ , the rate is positive and the balance is unstable. If  $p_1 + p_2 < 1$  the inequalities are reversed and the balance is stable.
- (iii) The equation  $\lambda_1 p_1^{r-1} = \lambda_2 p_2^{r-1}$  holds if and only if  $p_1/p_2 = (\lambda_1/\lambda_2)^{\kappa}$ , which is continuous in  $\lambda$ . Since  $p^{r-1}$  is strictly decreasing,  $g_1 > g_2$  if and only if  $(p_1/p_2)^{1-r} < \lambda_1/\lambda_2$ , so  $g_-$  points

<span id="page-23-0"></span>![](_page_23_Figure_0.svg)

Figure 10: Preference component of the gradient of each method for two binary objectives. Arrows show its direction, and the dashed line is where it equals zero.

toward the line from either side. Moreover  $g_1 - g_2$  is strictly decreasing in  $p_1$  and strictly increasing in  $p_2$ , so the pull grows as either success rate moves away from the line. With m objectives,  $\lambda_i p_i^{r-1}$  is the same for all i exactly when  $p_i \propto \lambda_i^{\kappa}$ .

The preference component at various weights. Figure 10 shows the preference components of Proposition 3 at five weights, and its middle column has the equal weights of Figure 3. Under RLOO and GRPO the preference component is the same at every policy. Under GDPO with unequal weights it vanishes on two curves close to the edges, and between the curves it points toward the objective with the larger weight. With equal weights it vanishes on the two diagonals (Proposition 3(ii)). Under PowerRL with r = 0.5 it vanishes on the ray  $p_1/p_2 = (\lambda_1/\lambda_2)^2$  and points toward this ray from either side.

The constant preference of the weighted sum extends to every reward computed per response.

<span id="page-23-1"></span>**Proposition 4** (Rewards computed per response). Fix a prompt with two binary objectives and a reward  $R(y) = f(R_1(y), R_2(y))$  computed per response, with advantage  $A(y) = R(y) - \mathbb{E}_{y' \sim \pi_{\theta}}[R(y')]$ . Define the preference component of this reward as  $g_{-} = A(y) - A(y')$ , where y satisfies only objective 1 and y' satisfies only objective 2. Then  $g_{-} = f(1,0) - f(0,1)$ , the same at every policy. With m objectives, the advantages of any two outcome patterns o and o' differ by f(o) - f(o') at every policy.

**Proof.** The baseline  $\mathbb{E}_{y' \sim \pi_{\theta}}[R(y')]$  is the same for every response, so it cancels in the difference of two advantages, which is f(o) - f(o') for outcomes o and o'. For o = (1,0) and o' = (0,1) it is f(1,0) - f(0,1), which is  $g_-$  by its definition. RLOO and GRPO multiply this advantage by a positive factor shared by the group, which leaves the sign of the difference unchanged.

The definition of  $g_-$  in Proposition 4 agrees with  $g_1 - g_2$  whenever the advantage has the form (12), by (13). For the weighted sum  $f = \lambda_1 R_1 + \lambda_2 R_2$  the difference is  $\lambda_1 - \lambda_2$ , as in Proposition 3(i).

#### <span id="page-24-0"></span>A.3 Characterization of Power Utilities

This section states Theorem 1 formally and proves it. Fix a prompt with  $m \geq 2$  objectives, and let  $h:(0,1) \to \mathbb{R}$  be continuously differentiable with h'>0. For positive weights  $\lambda$ , write  $U_{\lambda}(p) = \sum_{i} \lambda_{i} h(p_{i})$ .

Balance and stability. The preference component of  $U_{\lambda}$  is zero at p when all coefficients  $\lambda_i h'(p_i)$  are equal. Let

$$Z_{\lambda} = \{ p \in (0,1)^m : \lambda_i h'(p_i) = \lambda_j h'(p_j) \text{ for all } i,j \}$$

be the set of these points, the balance of  $U_{\lambda}$ . Moving a success rate s from objective j to objective i takes p to p+s ( $e_i-e_j$ ), where the update favors objective i over objective j when  $\phi_{ij}(s) = \lambda_i h'(p_i+s) - \lambda_j h'(p_j-s)$  is positive. A point  $p \in Z_{\lambda}$  is stable if, for every pair  $i \neq j$ ,  $\phi_{ij}(s) > 0$  for all sufficiently small s < 0 and  $\phi_{ij}(s) < 0$  for all sufficiently small s > 0, so that the update points back toward p from either side. The set  $Z_{\lambda}$  is closed under scaling if  $cp \in Z_{\lambda}$  whenever  $p \in Z_{\lambda}$  and  $cp \in (0,1)^m$  for some c > 0.

Attainable sets. An attainable set is a nonempty compact subset  $\mathcal{P}$  of  $(0,1)^m$ , which stands for the success rates the model can attain. A factor c>1 is admissible for  $\mathcal{P}$  if  $c\mathcal{P}=\{cp:p\in\mathcal{P}\}$  still lies in  $(0,1)^m$ .

**Theorem 1** (formal statement). Let h and  $U_{\lambda}$  be as above. The following statements are equivalent.

- (i) For every positive  $\lambda$ , every point of  $Z_{\lambda}$  is stable and  $Z_{\lambda}$  is closed under scaling.
- (ii) The function h is strictly concave and, for every positive  $\lambda$ , every attainable set  $\mathcal{P}$  and every admissible factor c, the set of maximizers of  $U_{\lambda}$  over  $c\mathcal{P}$  is c times the set of maximizers of  $U_{\lambda}$  over  $\mathcal{P}$ .
- (iii) There are r < 1, a > 0 and  $b \in \mathbb{R}$  such that  $h = a u_r + b$ .

Theorem 1 of the main text is the equivalence of (i) and (iii). Statement (i) contains its two requirements, that the balances are stable and that scaling all success rates by the same factor preserves the balance, and statement (iii) is the power family with r < 1, unique up to a positive factor and an additive constant. Statement (ii) expresses the second requirement through maximizers instead of balances. When everything the model can attain improves by a common factor, the preferred outcome improves by the same factor, so the weights need not be retuned. Under (i), the proof below shows that h is strictly concave. Then h' is strictly decreasing and each coordinate of a point of  $Z_{\lambda}$  determines the others, so a nonempty  $Z_{\lambda}$  that is closed under scaling is exactly the part of one straight line through the origin that lies in  $(0,1)^m$ .

**Proof of Theorem 1.** Stability and strict concavity. If h is strictly concave, then h' is strictly decreasing, so each  $\phi_{ij}$  is strictly decreasing with  $\phi_{ij}(0) = 0$  at every point of  $Z_{\lambda}$ , and every balance is stable. Conversely, suppose that every balance is stable for every positive  $\lambda$ , and let  $L = \log h'$ , which is continuous. For  $a, b \in (0,1)$ , the point  $p = (a, b, b, \ldots, b)$  lies in  $Z_{\lambda}$  for the weights  $\lambda_1 = 1/h'(a)$  and  $\lambda_i = 1/h'(b)$ ,  $i \geq 2$ . Its stability for the pair (1,2) gives h'(a+u)/h'(a) < h'(b-u)/h'(b), that is,

<span id="page-24-1"></span>
$$L(a+u) - L(a) < L(b-u) - L(b)$$
 for all sufficiently small  $u > 0$ . (14)

Suppose that L is not strictly decreasing, so that  $L(x) \leq L(y)$  for some x < y. Then L attains its maximum over [x,y] at some  $c \in (x,y]$ , and  $L(c-u) \leq L(c)$  for  $0 < u \leq c-x$ . With b=c, (14) shows that every  $a \in (0,1)$  has L(a+u) < L(a) for all sufficiently small u > 0. Now let t be a point at which L attains its minimum over [x,y]. If t < y, then L(t+u) < L(t) for small u > 0, which contradicts the choice of t. The minimum is thus attained only at y, so L(x) > L(y), a contradiction. Hence L is strictly decreasing, and so is h', which means that h is strictly concave.

Each of the three statements thus makes h strictly concave: (i) by the argument above, (ii) by assumption, and (iii) since r < 1. Conversely, every balance is stable once h is strictly concave. It therefore remains to prove, for a strictly concave h, that the scaling properties in (i) and (ii) and the form (iii) are equivalent. The two scaling properties are linked to the power family through the identity

<span id="page-25-1"></span>
$$\frac{h'(ca)}{h'(cb)} = \frac{h'(a)}{h'(b)} \quad \text{for all } a, b \in (0, 1) \text{ and } c > 0 \text{ with } ca, cb \in (0, 1).$$
 (15)

Step 1: (i) implies (15). Fix a, b and c as in (15), and let p = (a, b, b, ..., b). Choose positive weights with  $\lambda_1 h'(a) = \lambda_i h'(b)$  for every  $i \geq 2$ , so that  $p \in Z_{\lambda}$ . By (i),  $cp \in Z_{\lambda}$ , which gives  $\lambda_1 h'(ca) = \lambda_2 h'(cb)$ . Dividing by  $\lambda_1 h'(a) = \lambda_2 h'(b)$  yields (15).

Step 2: (ii) implies (15). It suffices to consider c > 1, since the case c < 1 follows by exchanging the roles of (a, b) and (ca, cb). Fix c > 1 and  $a, b \in (0, 1/c)$ . Let  $\mathcal{P}$  be a short closed segment of points (a + t, b - t) centered at t = 0, with any other coordinates held fixed in (0, 1/c). Choose positive weights such that  $\lambda_1 h'(a) = \lambda_2 h'(b)$ . Strict concavity then makes t = 0 the unique maximizer of  $U_{\lambda}$  on the segment. By (ii), its scaled midpoint maximizes the same utility on the expanded segment, and the first-order condition there gives  $\lambda_1 h'(ca) = \lambda_2 h'(cb)$ , which is (15).

Step 3: (15) implies (iii). For any 0 < x < y < 1, take a = x,  $b = \sqrt{xy}$  and  $c = \sqrt{y/x}$ . The identity yields  $h'(\sqrt{xy})^2 = h'(x) \, h'(y)$ . Thus the continuous function  $\ell(s) = \log h'(e^s)$  on  $(-\infty,0)$  satisfies  $\ell((s+t)/2) = (\ell(s)+\ell(t))/2$ . Iterating this identity gives linear interpolation at every dyadic fraction of each interval, and continuity extends it to the entire interval. Hence  $\ell$  is affine and  $h'(p) = Kp^{r-1}$  for some K > 0. Strict concavity gives r < 1, and integrating yields  $h = K u_r + B$  for a constant B, including the logarithm at r = 0.

Step 4: (iii) implies (i) and (ii). Let  $h = a u_r + b$  with r < 1 and a > 0. The coefficients  $\lambda_i h'(p_i) = a \lambda_i p_i^{r-1}$  are all equal exactly when each  $p_i$  is proportional to  $\lambda_i^{1/(1-r)}$ , so  $Z_{\lambda}$  is the part of a ray from the origin that lies in  $(0,1)^m$ . This is (i). For (ii), direct substitution gives, for any  $p, q \in \mathcal{P}$ ,

$$U_{\lambda}(cp) - U_{\lambda}(cq) = c^{r} \left( U_{\lambda}(p) - U_{\lambda}(q) \right),$$

which also holds at r = 0 since  $\log(cp_i) = \log c + \log p_i$ . The factor  $c^r$  is positive, so scaling preserves all utility rankings, including ties. The set of maximizers over  $c\mathcal{P}$  is therefore precisely the scaled set of maximizers over  $\mathcal{P}$ .

With two objectives, statement (i) says that the line of Figure 3 and the dashed line of Figure 10, where the preference component is zero, is a straight line through the origin at every weight. The two curves on which the preference component of GDPO is zero are not of this form, in agreement with the theorem.

#### <span id="page-25-0"></span>A.4 The Gradient and Training Dynamics

The utility gradient specifies how strongly each objective is favored in an update, while the policy's parameter response determines how this update translates into changes in success rates. Together, they determine how the policy moves and where it settles.

For a fixed prompt, the expected update direction is  $\nabla_{\theta}U = \sum_{i} g_{i}\nabla_{\theta}p_{i}$ , where  $g_{i} = \lambda_{i}h'(p_{i})$ . A gradient step  $\Delta\theta = \eta\nabla_{\theta}U$  changes the success rates by

$$\Delta p_k \approx \eta \sum_{i=1}^m M_{ki} g_i, \qquad M_{ki} = \langle \nabla_{\theta} p_k, \nabla_{\theta} p_i \rangle.$$
 (16)

The coefficients g describe the utility's incentives, and the response matrix M describes how the policy responds to the update (Schaul et al., 2019). For two objectives, substituting

 $g_1 = (g_+ + g_-)/2$  and  $g_2 = (g_+ - g_-)/2$  gives

$$\Delta(p_1 - p_2) \approx \frac{\eta}{2} \left[ (M_{11} - M_{22})g_+ + (M_{11} + M_{22} - 2M_{12})g_- \right]. \tag{17}$$

The first term is the drift created by unequal responses to the joint component. The second is the preference component.

Early in training the first term can dominate, and the policy moves toward the objective that responds more strongly. For PowerRL the second term grows as the policy moves away from its balance, until it offsets the first term and the policy turns back. The policy settles where the update vanishes,  $Mq \approx 0$ , a point that depends on both the gradient and the parameters.

#### <span id="page-26-0"></span>A.5 The Estimator for Binary Rewards

This section proves the claim of Section 3.2 that the advantage of Algorithm 1 is unbiased for the first G terms of an expansion of the PowerRL gradient (5). We first define these terms, the order-G truncation of the gradient, then state and prove the result (Proposition 5), and finally discuss the baseline, two special cases and the form of the truncated objective.

**Notation.** The advantage of the PowerRL estimator is a  $\lambda$ -weighted sum over objectives,  $A_j = \sum_i \lambda_i A_{ij}$ , and so is the objective. In this section and in Section A.6 it therefore suffices to treat one objective at one prompt, and we drop the indices i and x. Write q = 1 - p and  $c_k = \prod_{\ell=1}^k (1 - r/\ell)$ , with  $c_0 = 1$ .

The order-G truncation. The binomial series  $p^{r-1} = (1-q)^{r-1} = \sum_{k\geq 0} c_k q^k$  converges for  $0 , so the gradient (5) is <math>\nabla_{\theta} J_r = p^{r-1} \nabla_{\theta} p = \sum_{k\geq 0} c_k q^k \nabla_{\theta} p$ . The term  $q^k$  is the probability that k responses all fail, which the other G-1 responses of a group estimate without bias for  $k \leq G-1$ . The order-G truncation therefore keeps the first G terms:

<span id="page-26-3"></span>
$$\nabla_{\theta} J_r^{(G)} = \sum_{k=0}^{G-1} c_k q^k \, \nabla_{\theta} p, \qquad J_r^{(G)} = \sum_{k=1}^{G} \frac{c_{k-1}}{k} \, (\text{pass@}k - 1), \tag{18}$$

where the second form follows from  $\nabla_{\theta} \text{ pass}@k = \nabla_{\theta}(1 - q^k) = kq^{k-1}\nabla_{\theta}p$ . The remaining terms vanish as the group grows:  $\nabla_{\theta}J_r^{(G)} \to \nabla_{\theta}J_r$  as  $G \to \infty$  for every p > 0.

<span id="page-26-1"></span>**Proposition 5** (Unbiasedness for binary rewards). Let  $R_j \in \{0, 1\}$ ,  $n = \sum_j R_j$  and  $n_{-j} = n - R_j$ . The advantage of Algorithm 1 with its leave-one-out baseline,

<span id="page-26-2"></span>
$$A_{j} = \frac{GR_{j}}{n} \prod_{\ell=n+1}^{G} \left(1 - \frac{r}{\ell}\right) - \frac{n_{-j}}{G - 1} \cdot \frac{G}{n_{-j} + 1} \prod_{\ell=n_{-j}+2}^{G} \left(1 - \frac{r}{\ell}\right)$$
(19)

(the first term is zero when n=0), satisfies  $\mathbb{E}\left[\frac{1}{G}\sum_{j}A_{j}\psi_{j}\right]=\nabla_{\theta}J_{r}^{(G)}$ . This is the single-objective binary case of (9), and the same holds for the first term alone.

**Proof.** The proof constructs an unbiased weight for a success (Step 1), brings it into closed form (Step 2), and shows that the baseline does not change the expectation (Step 3).

Step 1: an unbiased weight. Fix j and let  $F_{-j} = G - 1 - n_{-j}$  count the failures among the other G-1 rollouts; then  $F_{-j} \sim \text{Bin}(G-1,q)$ , independent of  $Y_j$ . For  $k \leq G-1$ ,  $\binom{F_{-j}}{k}/\binom{G-1}{k}$  is the fraction of k-subsets of the other rollouts in which every rollout fails, so its mean is  $q^k$ . Hence  $W_j = \sum_{k=0}^{G-1} c_k \binom{F_{-j}}{k}/\binom{G-1}{k}$  has mean  $\sum_{k < G} c_k q^k$ , and by independence  $\mathbb{E}[R_j W_j \psi_j] = \mathbb{E}[W_j] \mathbb{E}[R_j \psi_j] = \sum_{k < G} c_k q^k \nabla_\theta p = \nabla_\theta J_r^{(G)}$ . So  $\frac{1}{G} \sum_j R_j W_j \psi_j$  is unbiased.

Step 2: closed form. Write  $F = F_{-j}$ . The sum that defines  $W_j$  stops at k = F, and the Chu-Vandermonde identity evaluates it:

$$W_j = \sum_{k=0}^{F} c_k {F \choose k} / {G-1 \choose k} = \prod_{t=0}^{F-1} \frac{G-r-t}{G-1-t}.$$

(In the notation  $x^{\overline{k}} = x(x+1)\cdots(x+k-1)$ , we have  $c_k = (1-r)^{\overline{k}}/k!$  and  $\binom{F}{k}/\binom{G-1}{k} = (-F)^{\overline{k}}/(1-G)^{\overline{k}}$ , so the sum is  ${}_2F_1(-F,1-r;1-G;1)$ , and the identity  ${}_2F_1(-F,\beta;\gamma;1) = (\gamma-\beta)^{\overline{F}}/\gamma^{\overline{F}}$  applies.) When  $R_j = 1$  the group has n = G - F successes, and the product equals  $\prod_{\ell=n+1}^G (\ell-r)/\prod_{\ell=n}^{G-1} \ell = \frac{G}{n} \prod_{\ell=n+1}^G (1-r/\ell)$ , so  $R_j W_j = \frac{GR_j}{n} \prod_{\ell=n+1}^G (1-r/\ell)$ , the first term of (19).

Step 3: baseline. The second term of (19) depends only on the rollouts other than j, so its product with  $\psi_j$  has mean zero.

The baseline. The second term of (19) is the leave-one-out baseline of Algorithm 1. It depends only on the rollouts other than j, so it does not bias the update (Step 3), and it is subtracted to reduce the variance of the update. With m objectives, the baseline of Algorithm 1 is  $\bar{a}_j = \sum_i \lambda_i \frac{n_{i,-j}}{G-1} w_r(n_{i,-j}+1)$ , where  $n_{i,-j} = n_i - R_{ij}$  counts the successes of objective i among the other responses and  $w_r$  is the weight of Section 3.2.

**Special cases.** At r=0 the weight of a success is G/n and the successes share the gradient equally; at r=1 it is 1 and  $A_j=R_j-\frac{n-j}{G-1}$ , which is RLOO. If n=0, every  $A_j$  is zero.

The truncated objective as a sum of pass@k. The second form of (18) shows what the truncated objective optimizes, and Section B.2 uses it to interpret the exponent r. For  $0 < r \le 1$ ,  $rc_{k-1}/k$  is the probability that a Sibuya(r) budget (Sibuya, 1979) equals k, so  $J_r^{(G)}$  is a weighted sum of pass@k over the budgets  $k \le G$ . At r = 1 the truncation is exact  $(c_k = 0 \text{ for } k \ge 1)$ .

# <span id="page-27-0"></span>A.6 The Estimator for Continuous Rewards

This section extends Proposition 5 to continuous rewards. For  $R_j \in [0,1]$ , (7) applies (4) to the events  $\{R \ge \tau\}$ , whose success probability is  $S(\tau)$ ; its order-G truncation is  $\nabla_{\theta} J_r^{\text{cont},(G)} = \int_0^1 \sum_{k < G} c_k (1 - S(\tau))^k \nabla_{\theta} S(\tau) d\tau$ .

**Proposition 6** (Unbiasedness for continuous rewards). Sort the group's rewards,  $R_{(1)} \ge \cdots \ge R_{(G)}$ , set  $R_{(G+1)} = 0$ , and let  $\operatorname{rank}(j)$  be the rank of rollout j (ties broken arbitrarily). Sort the other G-1 rewards in the same way,  $R_{(1)}^{-j} \ge \cdots \ge R_{(G-1)}^{-j}$ , and set  $R_{(G)}^{-j} = 0$ . Then

<span id="page-27-1"></span>
$$A_{j} = \sum_{k=\text{rank}(j)}^{G} \frac{G\left(R_{(k)} - R_{(k+1)}\right)}{k} \prod_{\ell=k+1}^{G} \left(1 - \frac{r}{\ell}\right) - \sum_{k=1}^{G-1} \frac{k}{G-1} \cdot \frac{G\left(R_{(k)}^{-j} - R_{(k+1)}^{-j}\right)}{k+1} \prod_{\ell=k+2}^{G} \left(1 - \frac{r}{\ell}\right) (20)$$

equals  $\int_0^1 A_j(\tau) d\tau$ , where  $A_j(\tau)$  is (19) for the binary rewards  $\mathbf{1}\{R_j \geq \tau\}$ , and  $\mathbb{E}\left[\frac{1}{G}\sum_j A_j\psi_j\right] = \nabla_{\theta} J_r^{\text{cont},(G)}$ . This is the advantage (9) of the main text for one objective, and the same holds for the first sum alone.

**Proof.** For  $\tau \in (R_{(k+1)}, R_{(k)}]$  exactly k rollouts have  $k \geq \tau$ , and rollout j is one of them if and only if  $\operatorname{rank}(j) \leq k$ ; an interval with tied endpoints is empty, so ties do not matter. For  $\tau > R_{(1)}$  no rollout succeeds and  $A_j(\tau) = 0$ . Integrating the first term of (19) over these intervals gives the first sum of (20). In the same way, exactly k of the other rollouts succeed

for  $\tau \in (R_{(k+1)}^{-j}, R_{(k)}^{-j}]$ , which gives the second sum. For each  $\tau$ , Proposition 5 applied to the events  $\{R \geq \tau\}$  gives  $\mathbb{E}\left[\frac{1}{G}\sum_j A_j(\tau)\psi_j\right] = \sum_{k < G} c_k (1 - S(\tau))^k \nabla_{\theta} S(\tau)$ . Since  $A_j(\tau)$  is bounded and  $\mathbb{E}\|\psi_j\| < \infty$ , Fubini's theorem exchanges the expectation and the integral over  $\tau$ .

For binary rewards only the gap at k=n is nonzero, so (20) reduces to (19), and binary and continuous objectives can be mixed in one advantage. At r=1 every gap has the weight 1 and both sums collapse to  $A_j = R_j - \frac{1}{G-1} \sum_{j' \neq j} R_{j'}$ , which is RLOO on the raw reward.

#### <span id="page-28-0"></span>B Maze Navigation

Maze navigation is a small-scale task where the attainable frontier is known and the training configuration is cheap to vary. We use it to examine how the exponent r trades convergence speed against coverage (Section B.2) and where each method ends when two objectives conflict (Section B.3).

<span id="page-28-2"></span>![](_page_28_Picture_4.svg)

Figure 11: A maze that the policy reads as a token grid. Reaching B requires a detour off the path to A.

#### <span id="page-28-1"></span>B.1 Task and Setup

Each prompt is a maze rendered as a token grid with a start S and two goals, A and B (Figure 11). The policy is a decoder-only transformer with fewer than 5M parameters that emits moves (up, down, left, right or stop) until it reaches A, stops, or runs out of steps. Goal A is the terminal square, and goal B lies off the path to it. Visiting either square earns its binary reward. To earn both in one rollout, the agent must detour to B before reaching A. We initialize the policy by supervised fine-tuning on a set of demonstrations, chosen so that reaching A is moderately hard and reaching B is rare. All settings are listed in Tables 3 and 4.

We first study the choice of r with equal weights  $\lambda = (0.5, 0.5)$ , comparing GDPO, RLOO (r=1) and PowerRL at r=0, 0.25, 0.5 and 0.75. Each prompt is a  $9 \times 9$  maze without loops, rendered as a  $19 \times 19$  token grid, and B is at least as far from the start as A. The step budget exceeds the shortest route through B by two moves. Both objectives can therefore be achieved on every maze, but only by a rollout that makes almost no wrong move.

We then examine where each method ends when the two objectives conflict, comparing PowerRL at r=0.5 with RLOO, GDPO and GRPO. Each prompt is a  $7\times7$  maze rendered as a  $15\times15$  token grid. Let  $p_A$  and  $p_B$  be the success rates of reaching A and B, averaged over mazes. The step budget lets us control how often the two objectives conflict, and we set it so that no rollout can achieve both objectives on a fraction q of the mazes. Therefore, the frontier a policy can reach is  $p_A + p_B = 2 - q$ . We vary q and the weights.

Table 3 lists the settings shared by all maze experiments, and Table 4 lists the budget of each experiment.

Initialization, loss and evaluation. The initialization is a supervised fine-tune on a mixture of noisy shortest-path demonstrations (go-to-A, go-to-B-then-A, and stop-at-random-cell). The loss is  $-\frac{1}{PG}\sum_{x}\sum_{j}A_{j}\log\pi_{\theta}(y_{j}\mid x)$  over the P prompts of a step, and all methods in a setting share the learning rate. Pass@k on held-out mazes uses the unbiased estimator of Chen et al. (2021).

<span id="page-29-1"></span>

| Setting             | Value                                                                                                                                                                  |
|---------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Maze                | token grid with start S and goals A and B; $9 \times 9$ cells without loops, rendered as a                                                                             |
|                     | $19 \times 19$ grid, in the study of r, and $7 \times 7$ cells, rendered as a $15 \times 15$ grid, in the conflict experiment                                          |
| Actions             | U/D/L/R or <stop>; episode ends at A, on <stop>, or at the step budget</stop></stop>                                                                                   |
| Policy              | 4.89M-parameter decoder-only transformer (4.84M on the $7 \times 7$ maze)                                                                                              |
| Initialization      | supervised fine-tuning on noisy shortest-path demonstrations (see above)                                                                                               |
| Initial success     | $(p_A, p_B) = (0.098, 0.008)$ in the study of r and $(0.105, 0.003)$ in the conflict experiment                                                                        |
| Rollouts per prompt | G = 32, and $G = 8$ in one split of the study of $r$                                                                                                                   |
| Optimizer           | Adam, $\beta = (0.9, 0.99)$ , gradient clipping at 1.0, constant learning rate                                                                                         |
| Sampling            | on-policy, temperature 1, fresh mazes every step                                                                                                                       |
| Regularization      | none (no ratio clipping, KL, or entropy term)                                                                                                                          |
| Seeds               | 3; seed $k$ of every method sees the same maze sequence                                                                                                                |
| Hardware            | NVIDIA L40, with three to five runs sharing one GPU                                                                                                                    |
| Evaluation          | held-out mazes; 128 samples per maze for learning curves, 1,024 for pass@ $k$ and final                                                                                |
|                     | endpoints                                                                                                                                                              |
| Step budget         | the shortest route through B plus two moves in the study of $r$ ; $d(S,A) + 12$ in the conflict experiment, so that the detour does not fit on a fraction $q$ of mazes |

Table 3: Settings shared by all maze experiments.

<span id="page-29-2"></span>

| Experiment               | Objectives              | $Prompts{\times} G$ | Steps  | LR                 | Seeds | Eval mazes                 | Hours |
|--------------------------|-------------------------|---------------------|--------|--------------------|-------|----------------------------|-------|
| Exponent $r$ (Figure 12) | A, B                    | $128 \times 32$     | 10,000 | $1 \times 10^{-4}$ | 3     | 512                        | 8     |
|                          | A, B                    | $512 \times 8$      | 10,000 | $1 \times 10^{-4}$ | 3     | 512                        | 20    |
| Conflict (Figure 13)     | $\mathtt{A},\mathtt{B}$ | $256 \times 32$     | 2,000  | $3 \times 10^{-5}$ | 3     | 1,024 per $\boldsymbol{q}$ | 5     |

Table 4: Per-experiment budgets. Prompts  $\times G$  is the number of prompts and rollouts per prompt in each step. Hours is the median wall-clock time of one run. For the study of r, the values after training average the evaluations at steps 9,000, 9,500 and 10,000.

#### <span id="page-29-0"></span>B.2 The Exponent r Trades Convergence Speed Against Coverage

Every method uses 4,096 rollouts per step for 10,000 steps, split either into 128 mazes with 32 rollouts each or into 512 mazes with 8 rollouts each. We report joint success, the event that a single rollout reaches both A and B.

**Pass@1** and pass@k. Pass@k is the probability that at least one of k rollouts on a maze succeeds, averaged over mazes. Pass@1 is the usual success rate. Pass@k at a large k measures coverage, the fraction of mazes on which the policy still places some probability on a solution. The two can move apart, because a policy that has abandoned an objective on a maze does not recover it with more rollouts. The exponent r sets the trade-off between them. The PowerRL objective is a weighted sum of the pass@k of every objective, and a smaller r moves the weight toward larger k, while r = 1 keeps only pass@1 (Section A.5).

GDPO and RLOO lose coverage. Figure 12 shows the results when both rewards are attainable. With equal weights and 32 training rollouts per maze, the agent visits B and reaches A

<span id="page-30-0"></span>![](_page_30_Figure_0.svg)

Figure 12: **PowerRL at** *r* = 0*.*5 **converges fast and keeps high coverage.** Joint success on held-out 9 × 9 mazes. The rows split the same number of rollouts per step in two ways. The left column shows joint pass@1 during training, the middle column joint pass@*k* after 10,000 steps, and the right column joint pass@1 and pass@1024 after 10,000 steps against *r*, with GDPO as horizontal lines. Lines and markers are seed means, and bands the seed range.

in 73% of test rollouts with PowerRL (*r* = 0*.*5), 58% with RLOO, and 63% with GDPO. GDPO and RLOO also have the lowest coverage. With 32 rollouts per maze, their policies never reach A on about one maze out of eight in 1,024 rollouts, and the same holds for B. An objective is abandoned maze by maze, consistent with the preference components in [Proposition 3\(](#page-22-0)i)–(ii). PowerRL with *r* ≤ 0*.*5 keeps both objectives reachable on almost every maze.

**PowerRL at** *r* = 0*.*5 **converges fast at a small cost in coverage.** Within PowerRL the exponent trades convergence speed against coverage. PowerRL at *r* = 0*.*5 and at *r* = 0*.*75 take off at the same time and earlier than every other method. Below *r* = 0*.*5 training slows down, and at *r* = 0 it takes about 1*.*75 times as many steps as at *r* = 0*.*5 to reach a joint success of one half under both splits. After 10,000 steps, PowerRL at *r* = 0*.*5 has the highest pass@1 under one split and ties for it under the other, and its pass@1024 is within about 0*.*02 of the best value, which a smaller *r* attains. Above *r* = 0*.*5 coverage falls and training is no faster. PowerRL at *r* = 0*.*5 is therefore the smallest exponent that does not slow training, and it exchanges only a small amount of coverage. We use it as the default in all other experiments.

**More mazes with fewer rollouts.** With the same number of rollouts per step, 512 mazes with 8 rollouts each learn faster and end higher than 128 mazes with 32 rollouts each, for every method, and the order of the methods is unchanged. The PowerRL estimator therefore remains effective with groups of 8 rollouts. All curves are still rising slowly after 10,000 steps, so these results compare the methods at a fixed training budget.

#### <span id="page-31-1"></span>**B.3 The Endpoints of PowerRL Are Highly Predictable**

<span id="page-31-0"></span>![](_page_31_Figure_1.svg)

Figure 13: **PowerRL gives stable, preference-dependent endpoints on conflicting objectives.** Columns vary *q*, the fraction of mazes on which A and B cannot both be reached; rows vary (*λA, λB*). The diamond is the target of PowerRL at *r* = 0*.*5, the point of the frontier where its preference component equals zero on every conflicting maze. Endpoint markers are those of [Figure 5.](#page-6-2) RLOO, GDPO and GRPO often do not translate the weights into controlled endpoints and end at a corner.

[Figure 13](#page-31-0) shows training trajectories for four conflict levels *q* (columns) and three weightings that favor B, treat both equally, or favor A (rows). On a conflicting maze no rollout reaches both A and B, so the two success rates on it cannot sum to more than one, and the preference component decides how they are split. The target of PowerRL splits every conflicting maze at the balance *pA/p<sup>B</sup>* = (*λA/λB*) 1*/*(1−*r*) , where its preference component vanishes [\(Section 3.1\)](#page-3-2), and achieves both objectives on every other maze. The axes show success rates averaged over all mazes, so the target lies at *p<sup>A</sup>* = (1 − *q*) + *q s<sup>A</sup>* and *p<sup>B</sup>* = (1 − *q*) + *q sB*, with *sA/s<sup>B</sup>* at the balance and *s<sup>A</sup>* + *s<sup>B</sup>* = 1, and for *q <* 1 the ratio of the plotted rates is closer to one than the balance ratio.

With equal weights, PowerRL splits the conflicting mazes almost evenly between A and B, as its balance predicts. In contrast, the preference components of RLOO, GDPO and GRPO vanish wherever the two success rates sum to one, so nothing in their gradients sets the split, and their endpoints are determined by the training dynamics.

**Fully exclusive prompts (***q* = 1**).** RLOO, GDPO and GRPO end at the corner of the larger weight, where their utilities are largest on the frontier [\(Proposition 3\)](#page-22-0). With equal weights, where their utilities are flat, every seed ends at the corner of A, which is the objective the initial policy already favors. PowerRL ends close to its target allocation *p ⋆ <sup>i</sup>* ∝ *λ* 1*/*(1−*r*) *i* . For all three

weightings each success rate is within 0*.*03 of the target.

**Mixed prompts (***q <* 1**).** RLOO and GDPO still end at a corner, and which corner is set by the habit learned on compatible mazes. Whenever the weight of B is not small they end on the side of B, and once the weight of A dominates they switch to the corner of A and largely abandon B on compatible mazes as well. GRPO follows the same pattern, except that it keeps more of B at *q* ≤ 0*.*3 when the weight of A dominates. PowerRL moves smoothly with *λ* and keeps both objectives on compatible mazes. Its endpoints are farther from the target than at *q* = 1, by up to 0*.*07 in a success rate. At the end of training they are still below the frontier and rising slowly.

# <span id="page-32-0"></span>**C GSM8K**

# <span id="page-32-1"></span>**C.1 Setup**

We train Qwen3-0.6B-Base [\(Yang et al.,](#page-16-3) [2025a\)](#page-16-3) on GSM8K [\(Cobbe et al.,](#page-12-4) [2021\)](#page-12-4) with two binary rewards, *correct* if the answer is correct and *short* if the response has at most *L* = 120 tokens. One policy is trained for five preference levels with *λ*short ∈ {0*.*1*,* 0*.*3*,* 0*.*5*,* 0*.*7*,* 0*.*9} and *λ*correct = 1 − *λ*short. We compare PowerRL at *r* = 0*.*5 with its two endpoints, RLOO (*r* = 1) and PowerRL (*r* = 0), and with GDPO and GRPO.

[Table 5](#page-32-2) lists the training settings of PowerRL at each exponent, GDPO and GRPO.

The GPU hours in the settings tables of this appendix count the training steps of one run and exclude validation.

<span id="page-32-2"></span>

| Hyperparameter                   | PowerRL                   | GDPO                      | GRPO                      |
|----------------------------------|---------------------------|---------------------------|---------------------------|
| Gradient estimator               | PowerRL                   | GDPO                      | GRPO                      |
| Exponent r                       | {0, 0.25, 0.5, 0.75, 1}   | n/a                       | n/a                       |
| Batch normalization              | none                      | batch whitening           | none                      |
| Model                            | Qwen3-0.6B-Base           | Qwen3-0.6B-Base           | Qwen3-0.6B-Base           |
| Rewards                          | correct, short            | correct, short            | correct, short            |
| Weight λshort                    | {0.1, 0.3, 0.5, 0.7, 0.9} | {0.1, 0.3, 0.5, 0.7, 0.9} | {0.1, 0.3, 0.5, 0.7, 0.9} |
| Weight λcorrect                  | 1 − λshort                | 1 − λshort                | 1 − λshort                |
| Learning rate / schedule         | 10−6 / constant           | 10−6 / constant           | 10−6 / constant           |
| Prompts × rollouts / step        | 128 × 16                  | 128 × 16                  | 128 × 16                  |
| Policy epochs                    | 1                         | 1                         | 1                         |
| Rollout temperature              | 1.0                       | 1.0                       | 1.0                       |
| Entropy coef. / KL loss          | 0 / disabled              | 0 / disabled              | 0 / disabled              |
| Training steps                   | 600                       | 600                       | 600                       |
| Seeds                            | 5 per exponent            | 5                         | 5                         |
| Val. interval / rollouts / temp. | 20 steps / 16 / 1.0       | 20 steps / 16 / 1.0       | 20 steps / 16 / 1.0       |
| Validation sets                  | GSM8K test, MATH-500      | GSM8K test, MATH-500      | GSM8K test, MATH-500      |
| Hardware / run                   | 1 NVIDIA L40              | 1 NVIDIA L40              | 1 NVIDIA L40              |
| GPU hours / run                  | 13–26                     | 14–25                     | 9–10                      |

Table 5: Training hyperparameters of the GSM8K experiment. PowerRL is trained once per exponent, and the run at *r* = 1 is the RLOO baseline. GRPO standardizes the weighted sum of the two rewards within each group.

**Notes.** A response is *short* if it has at most *L* = 120 tokens (EOS excluded) and *correct* if its final answer matches the reference. Each training prompt is followed by "Brevity level: *λ*short" and a one-sentence instruction; step 0 is the base model, identical for all arms. Seed *k* of every method sees the same prompt order, so seeds are paired across methods. The runs share one machine, and their GPU hours vary with its load and with the length of the sampled responses. Validation uses 500 GSM8K test problems and the 316 MATH-500 problems [\(Lightman et al.,](#page-14-13) [2024\)](#page-14-13) with numeric answers, at all five levels.

<span id="page-33-1"></span>![](_page_33_Figure_0.svg)

Figure 14: **GSM8K with binary correctness and length rewards.** (a) Success rates of the five levels on GSM8K test at the end of training. Each level of RLOO and GDPO gives up part of one objective, and the five levels of GRPO end at the same point. (b) Mean response length of each level against RL step. RLOO and GDPO collapse onto whichever objective the weighting favors, sacrificing the other.

# <span id="page-33-0"></span>**C.2 Per-Level Results**

**RLOO and GDPO collapse into two modes.** RLOO and GDPO move toward short responses early in training [\(Figure 14\(](#page-33-1)b)). At the two lowest brevity weights, both methods gain accuracy but give up brevity. At the final checkpoint with equal weights, one run of each method gives short and rarely correct answers, while the other four have much higher accuracy [\(Figure 6](#page-7-0) and [Tables 6](#page-34-0) and [7\)](#page-34-1). The balance analysis in [Proposition 3](#page-22-0) describes the incentive for an exchange between objectives at a given weighting. All levels of GRPO collapse to the short corner, because standardizing the weighted reward within each group cancels the difference between the weights [\(Appendix C.3\)](#page-34-2).

**PowerRL learns both objectives stably and efficiently.** The preference component of PowerRL prevents the policy from collapsing to either extreme. Every level learns reasoning that is both correct and short. Because the two objectives conflict only mildly, the five levels end close together in [Figure 14\(](#page-33-1)a), near the highest accuracy that any method reaches. As *λ*short decreases, accuracy rises and brevity falls monotonically, tracing out a frontier where *λ* controls the trade-off. Among the methods in [Figure 14,](#page-33-1) PowerRL at *r* = 0*.*5 reaches both objectives earliest [\(Figure 15\)](#page-35-2) and ends with the highest joint success at every level [\(Tables 6](#page-34-0) and [7\)](#page-34-1).

[Tables 6](#page-34-0) and [7](#page-34-1) report, level by level, the joint rate and the two marginals at the end of training on both validation sets.

<span id="page-34-0"></span>

|        |           | PowerRL (r = 0.5)<br>PowerRL (r = 0)                                  |                     |           |                                         | GDPO                |                               |           |           |
|--------|-----------|-----------------------------------------------------------------------|---------------------|-----------|-----------------------------------------|---------------------|-------------------------------|-----------|-----------|
| λshort | both      | correct                                                               | short               | both      | correct                                 | short               | both                          | correct   | short     |
|        |           | GSM8K test (in distribution)                                          |                     |           |                                         |                     |                               |           |           |
| 0.1    | 0.66±0.01 | 0.68±0.00                                                             | 0.94±0.01 0.61±0.03 |           | 0.68±0.01                               |                     | 0.84±0.05 0.52±0.13 0.69±0.02 |           | 0.70±0.22 |
| 0.3    |           | 0.66±0.01 0.68±0.00 0.95±0.01 0.64±0.01                               |                     |           | 0.67±0.01                               | 0.92±0.01 0.60±0.04 |                               | 0.66±0.01 | 0.87±0.07 |
| 0.5    |           | 0.66±0.01 0.67±0.00 0.96±0.01 0.65±0.00 0.67±0.01 0.94±0.01 0.51±0.22 |                     |           |                                         |                     |                               | 0.55±0.24 | 0.92±0.09 |
| 0.7    |           | 0.65±0.01 0.66±0.01                                                   | 0.97±0.01           | 0.64±0.00 | 0.65±0.01                               | 0.96±0.00 0.42±0.27 |                               | 0.43±0.28 | 0.98±0.02 |
| 0.9    |           | 0.64±0.00 0.64±0.00                                                   | 0.99±0.00           | 0.63±0.00 | 0.63±0.01                               | 0.98±0.00 0.31±0.24 |                               | 0.31±0.25 | 1.00±0.01 |
|        |           | MATH-500, numeric answers (out of distribution)                       |                     |           |                                         |                     |                               |           |           |
| 0.1    | 0.26±0.01 | 0.40±0.02                                                             | 0.47±0.04 0.20±0.02 |           | 0.42±0.02                               |                     | 0.34±0.05 0.14±0.08 0.46±0.04 |           | 0.23±0.15 |
| 0.3    | 0.27±0.01 | 0.39±0.01                                                             | 0.53±0.02 0.25±0.02 |           | 0.39±0.02                               |                     | 0.47±0.04 0.22±0.04 0.40±0.04 |           | 0.44±0.15 |
| 0.5    |           | 0.29±0.01 0.37±0.01                                                   | 0.60±0.02           |           | 0.27±0.01 0.37±0.02 0.54±0.03 0.22±0.06 |                     |                               | 0.33±0.11 | 0.62±0.27 |
| 0.7    |           | 0.29±0.00 0.35±0.01                                                   | 0.68±0.02           | 0.28±0.01 | 0.34±0.02                               | 0.65±0.01 0.23±0.07 |                               | 0.25±0.10 | 0.86±0.13 |
| 0.9    |           | 0.29±0.01 0.32±0.01                                                   | 0.81±0.04           | 0.28±0.02 | 0.31±0.02                               | 0.77±0.03 0.19±0.06 |                               | 0.19±0.07 | 0.96±0.05 |

<span id="page-34-1"></span>Table 6: Level-matched success at the end of training, with the joint rate *p*(correct ∧ short) ("both") and the two marginals as seed mean <sup>±</sup> seed standard deviation. The best of the three methods per metric is in bold.

|        |      | RLOO (r = 1)                                                |       | GRPO |         |       |
|--------|------|-------------------------------------------------------------|-------|------|---------|-------|
| λshort | both | correct                                                     | short | both | correct | short |
|        |      | GSM8K test (in distribution)                                |       |      |         |       |
| 0.1    |      | 0.55±0.11 0.70±0.03 0.74±0.18 0.15±0.01 0.15±0.01 1.00±0.00 |       |      |         |       |
| 0.3    |      | 0.61±0.03 0.68±0.02 0.86±0.06 0.15±0.01 0.15±0.01 1.00±0.00 |       |      |         |       |
| 0.5    |      | 0.52±0.22 0.55±0.24 0.93±0.05 0.15±0.01 0.15±0.01 1.00±0.00 |       |      |         |       |
| 0.7    |      | 0.41±0.27 0.43±0.28 0.96±0.04 0.15±0.01 0.15±0.01 1.00±0.00 |       |      |         |       |
| 0.9    |      | 0.12±0.01 0.12±0.01 1.00±0.00 0.15±0.01 0.15±0.01 1.00±0.00 |       |      |         |       |
|        |      | MATH-500, numeric answers (out of distribution)             |       |      |         |       |
| 0.1    |      | 0.17±0.06 0.46±0.02 0.26±0.12 0.15±0.00 0.15±0.00 1.00±0.00 |       |      |         |       |
| 0.3    |      | 0.23±0.05 0.42±0.03 0.41±0.12 0.16±0.00 0.16±0.00 1.00±0.00 |       |      |         |       |
| 0.5    |      | 0.24±0.06 0.33±0.10 0.65±0.20 0.15±0.01 0.15±0.01 1.00±0.00 |       |      |         |       |
| 0.7    |      | 0.21±0.06 0.26±0.10 0.80±0.18 0.15±0.00 0.15±0.00 1.00±0.00 |       |      |         |       |
| 0.9    |      | 0.14±0.01 0.14±0.01 1.00±0.00 0.15±0.00 0.15±0.00 1.00±0.00 |       |      |         |       |

Table 7: The quantities of [Table 6](#page-34-0) for the two methods trained on the weighted sum of the rewards. RLOO behaves like GDPO, with a wide seed spread at the intermediate levels. GRPO ends at the same point at every level, always short and rarely correct. The joint rate of PowerRL at *r* = 0*.*5 is the highest of the five methods at every level.

#### <span id="page-34-2"></span>**C.3 Training Curves for Different Estimators**

The left panels of [Figure 6](#page-7-0) show the equal-weight runs of [Figure 15,](#page-35-2) with every seed drawn under the mean. The right panel uses the joint rates measured at the final checkpoint and reported in [Tables 6](#page-34-0) and [7.](#page-34-1)

[Figure 15](#page-35-2) adds to the methods of [Figure 14](#page-33-1) the additional values of *r* trained under the same settings. RLOO (*r* = 1) behaves like GDPO: the brevity-leaning levels become short at once and stay incorrect for most of the run, with a wide seed spread, while only the correctness-leaning levels become correct. Between the endpoints the curvature sets which objective each level picks up first. At *r* = 0*.*25 and *r* = 0 every level is correct within the first two hundred steps, but the correctness-leaning levels take several hundred steps to become short; at *r* = 0*.*75 the brevity-leaning levels stay short but their correctness arrives late, with a wide seed spread, and in one of the five runs the two most brevity-leaning levels stay incorrect to the end. *r* = 0*.*5 is the value at which every level reaches both objectives earliest.

**GRPO collapses at every level.** GRPO is trained on the same weighted reward as RLOO and differs only in dividing the advantage by the standard deviation of the rewards in the group. Both methods move every level to the short corner at the start of training. Under RLOO the two levels with *λ*short *<* 0*.*5 soon return to reasoning, and under GRPO no level recovers [\(Figure](#page-35-2) [15\)](#page-35-2). The division explains the difference. Once most responses are short, many groups contain

<span id="page-35-2"></span>![](_page_35_Figure_0.svg)

Figure 15: Training curves of the GSM8K experiment on GSM8K test: *p*correct (top) and *p*short (bottom) of each level, seed mean with the seed range shaded, for PowerRL at *r* = 0*.*5, then *r* = 0, 0*.*25, 0*.*75 and 1 (RLOO), GDPO and GRPO.

no correct response, and their responses differ only in the length reward. Under RLOO the advantages in such a group are proportional to *λ*short. At a small *λ*short these groups push only weakly toward short responses, and the groups that contain a correct response can still push the policy to correctness. Under GRPO every group is rescaled to unit variance [\(Appendix A.1\)](#page-19-0), so these groups push toward short responses equally strongly at every level. The weights therefore no longer distinguish the levels, and all five end at the same point [\(Table 7\)](#page-34-1).

# <span id="page-35-1"></span>**D Reasoning Effort Control**

#### <span id="page-35-0"></span>**D.1 Setup**

[Table 8](#page-36-3) lists the training settings of PowerRL next to those that ORBIT states.

**Notes.** The length reward is *R*len = max(0*,* 1 − *ℓ/L*) for a response of *ℓ* tokens, with *L* the training response limit. Correctness requires the final answer in the last \boxed{} to match the reference (math-verify for numeric answers, the option letter for multiple choice). The five levels of PowerRL are stated with system prompts, the Xhigh, High, Mid and Low instructions of ORBIT and one additional instruction between Mid and Low. ORBIT discards the prompts whose rollouts are all correct or all wrong, and its distillation stage uses 1,024 prompts per step with one rollout each. Our evaluation uses the decoding configuration that [Liang et al.](#page-14-0) [\(2026\)](#page-14-0) apply to all methods, and length is the mean number of generated tokens. The values of ORBIT and of all other methods in [Figure 7](#page-8-0) are those reported by [Liang et al.](#page-14-0) [\(2026\)](#page-14-0). As a check, we also evaluated the initial model ourselves, and its accuracy is within one point and its mean response length within 0.5K tokens of the values that they report [\(Table 10\)](#page-37-0). The other methods are TLMRE [\(Arora and Zanette,](#page-12-0) [2025\)](#page-12-0), AdaptThink [\(Zhang et al.,](#page-16-11) [2025\)](#page-16-11), AutoThink [\(Tu et al.,](#page-15-13) [2025\)](#page-15-13), Laser-DE [\(Liu et al.,](#page-14-1) [2026b\)](#page-14-1), L1-Max [\(Aggarwal and Welleck,](#page-12-5) [2025\)](#page-12-5) and Thinkless [\(Fang](#page-13-9) [et al.,](#page-13-9) [2025\)](#page-13-9). A method marked with ∗ builds on DeepScaleR-1.5B [\(Luo et al.,](#page-14-8) [2025\)](#page-14-8) and the others build on DeepSeek-R1-Distill-Qwen-1.5B.

<span id="page-36-3"></span>

| Hyperparameter                         | PowerRL (r = 0.5)        | ORBIT                                                       |
|----------------------------------------|--------------------------|-------------------------------------------------------------|
| Gradient estimator                     | PowerRL (cont.), r = 0.5 | GRPO (DAPO recipe), then on-policy distillation             |
| Training stages                        | 1                        | one RL stage per mode, then merging and distillation        |
| Start model                            |                          | DeepSeek-R1-Distill-Qwen-1.5B DeepSeek-R1-Distill-Qwen-1.5B |
| Training data                          | DAPO-Math-17k            | DAPO-Math-17k                                               |
| Conditioning                           | system prompt            | system prompt                                               |
| Weight λlength / mode                  | {0, 0.2, 0.4, 0.6, 0.8}  | Xhigh, High, Mid, Low                                       |
| Weight λcorrect                        | 1 − λlength              | –                                                           |
| Rewards                                | correctness, length      | correctness, truncation at the mode's budget                |
| Optimizer                              | AdamW                    | –                                                           |
| Learning rate / schedule               | 10−6 / constant          | 10−6 / no warm-up                                           |
| Prompts × rollouts / step              | 128 × 16                 | 256 × 8, kept from a rejection pool of 512                  |
| Policy epochs                          | 1                        | –                                                           |
| Entropy coef. / KL loss                | 0 / disabled             | – / 1.0 in distillation                                     |
| Max. response (training)               | 16,384                   | 16K / 8K / 4K / 2K by mode                                  |
| Training steps                         | 1,500                    | 1,500 in total                                              |
| Steps per stage                        | 1,500                    | Xhigh 1,000, High 200, Mid 140, Low 120, distillation 40    |
| Max. response (evaluation)             | 49,152                   | 49,152                                                      |
| Val. rollouts (AIME / MMLU-Pro) 32 / 1 |                          | 32 / 1                                                      |
| Val. temp. / top-p / top-k             | 0.6 / 0.95 / 20          | 0.6 / 0.95 / 20                                             |
| Evaluation sets                        | AIME 24/25, MMLU-Pro     | AIME 24/25, MMLU-Pro                                        |
| Hardware                               | 8 NVIDIA GB300           | –                                                           |
| GPU hours                              | 376                      | –                                                           |

Table 8: Training hyperparameters of the reasoning-effort experiment. The ORBIT column lists the settings stated by [Liang et al.](#page-14-0) [\(2026\)](#page-14-0), and a dash marks a setting that they do not state. ORBIT is not retrained.

<span id="page-36-2"></span>**GDPO under the same recipe.** We also train GDPO with the same settings as PowerRL, changing only the gradient estimator. At all five levels, including *λ*length = 0, responses shrink from about 8K tokens to a single token within 130 training steps [\(Figure 16\)](#page-37-1), and AIME accuracy is zero from step 100 on. Almost all groups then have identical rewards and zero advantages, so we stop at step 135 and omit GDPO from [Figure 7](#page-8-0) and [Table 9.](#page-36-0)

#### <span id="page-36-1"></span>**D.2 Hypervolume, Per-Level Results and Training Curves**

<span id="page-36-0"></span>[Table 9](#page-36-0) reports the hypervolume of each method, [Table 10](#page-37-0) the results at every level, and [Figure](#page-37-1) [16](#page-37-1) the training curves.

|                   | AIME 2024 | AIME 2025 | MMLU-Pro |
|-------------------|-----------|-----------|----------|
| PowerRL (r = 0.5) | 0.356     | 0.275     | 0.395    |
| ORBIT             | 0.319     | 0.243     | 0.377    |
| TLMRE             | 0.029     | 0.029     | 0.245    |
| AdaptThink        | 0.135     | 0.108     | 0.277    |
| AutoThink         | 0.102     | 0.080     | 0.263    |
| Laser-DE          | 0.153     | 0.119     | 0.325    |
| AutoThink∗        | 0.178     | 0.131     | 0.309    |
| L1-Max∗           | 0.187     | 0.181     | 0.361    |
| Thinkless∗        | 0.090     | 0.070     | 0.210    |

Table 9: Hypervolume of the (accuracy, length reward) front with respect to the origin, with length reward max(0*,* 1 − ¯*ℓ/L*) for the mean output length ¯*ℓ* of a level and *L* = 16*,*384. The rows from ORBIT down use the results of [Liang et al.](#page-14-0) [\(2026\)](#page-14-0), and a single operating point is a front of one point.

<span id="page-37-0"></span>

|                   |               | AIME 2024 |        | AIME 2025 |        | MMLU-Pro |        |
|-------------------|---------------|-----------|--------|-----------|--------|----------|--------|
| Method            | level         | accuracy  | tokens | accuracy  | tokens | accuracy | tokens |
| PowerRL (r = 0.5) | λlength = 0.0 | 43.0      | 8.4    | 31.6      | 8.3    | 41.6     | 3.8    |
|                   | λlength = 0.2 | 42.8      | 7.4    | 30.5      | 7.2    | 41.5     | 3.0    |
|                   | λlength = 0.4 | 36.6      | 4.4    | 29.0      | 3.3    | 39.9     | 1.8    |
|                   | λlength = 0.6 | 30.8      | 2.2    | 22.0      | 1.7    | 37.4     | 1.0    |
|                   | λlength = 0.8 | 16.1      | 1.0    | 14.8      | 0.8    | 33.4     | 0.6    |
| ORBIT             | Xhigh         | 42.6      | 8.5    | 31.1      | 7.8    | 41.2     | 4.4    |
|                   | High          | 38.8      | 7.7    | 30.2      | 7.4    | 41.7     | 3.4    |
|                   | Mid           | 34.5      | 5.6    | 26.0      | 4.9    | 38.2     | 2.0    |
|                   | Low           | 28.7      | 2.7    | 21.1      | 2.3    | 38.1     | 1.4    |
| TLMRE             | –             | 28.1      | 14.7   | 22.1      | 14.2   | 34.3     | 4.7    |
| AdaptThink        | –             | 25.2      | 7.6    | 21.3      | 8.1    | 36.9     | 4.1    |
| AutoThink         | –             | 31.0      | 11.0   | 22.8      | 10.6   | 36.3     | 4.5    |
| Laser-DE          | –             | 30.6      | 8.2    | 22.0      | 7.5    | 37.8     | 2.3    |
| AutoThink∗        | –             | 39.5      | 9.0    | 29.0      | 9.0    | 39.6     | 3.6    |
| L1-Max∗           | –             | 23.6      | 3.4    | 22.3      | 3.1    | 39.5     | 1.4    |
| Thinkless∗        | –             | 27.8      | 11.1   | 21.8      | 11.1   | 35.2     | 6.6    |
| Initial model     | –             | 28.6      | 18.8   | 22.8      | 18.5   | 35.5     | 7.2    |

Table 10: Reasoning-effort results per level. Accuracy is in percent and tokens is the mean number of output tokens in thousands, with 32 rollouts per AIME problem and one per MMLU-Pro question. The rows of PowerRL are our evaluation, and all other rows are reported by [Liang et al.](#page-14-0) [\(2026\)](#page-14-0).

<span id="page-37-1"></span>![](_page_37_Figure_2.svg)

Figure 16: **Training curves of reasoning effort control.** The levels of PowerRL separate in response length within the first few hundred steps and keep their order for the rest of training. Accuracy rises at the levels with a small *λ*length and stays close to its initial value at the largest *λ*length. Under GDPO the five levels shorten together until the response is empty and the accuracy is zero. The curves here and in [Figs. 17](#page-39-3) and [18](#page-41-0) are computed from the responses sampled for training at each step, so their values differ from the final evaluation, and every curve is a moving average over training steps.

# <span id="page-37-3"></span>**E Precise Code Debugging**

#### <span id="page-37-2"></span>**E.1 Setup**

[Table 11](#page-38-2) lists the training settings of the three methods.

<span id="page-38-2"></span>

| Hyperparameter                                          | PowerRL (r = 0.5)           | GDPO                                                                                      | PreciseCoder               |
|---------------------------------------------------------|-----------------------------|-------------------------------------------------------------------------------------------|----------------------------|
| Gradient estimator                                      | PowerRL (cont.), r = 0.5    | GDPO                                                                                      | GDPO                       |
| Batch normalization                                     | none                        | batch whitening                                                                           | batch whitening            |
| First objective                                         | pass                        | pass                                                                                      | pass                       |
| Second objective                                        | edit precision (continuous) | edit precision (continuous)                                                               | F1 of precision and recall |
| Weight λprecision                                       | {0.1, 0.3, 0.5, 0.7, 0.9}   | {0.1, 0.3, 0.5, 0.7, 0.9}                                                                 | {0.1, 0.3, 0.5, 0.7, 0.9}  |
| Weight λpass                                            | 1 − λprecision              | 1 − λprecision                                                                            | 1 − λprecision             |
| Model                                                   | Qwen3.5-9B                  | Qwen3.5-9B                                                                                | Qwen3.5-9B                 |
| Training data                                           | PDB-Single                  | PDB-Single                                                                                | PDB-Single                 |
| Optimizer                                               | AdamW                       | AdamW                                                                                     | AdamW                      |
| Learning rate / schedule                                | 2 × 10−6 / constant         | 2 × 10−6 / constant                                                                       | 2 × 10−6 / constant        |
| Weight decay / grad. clipping                           | 0.01 / 1                    | 0.01 / 1                                                                                  | 0.01 / 1                   |
| Prompts × rollouts / step                               | 32 × 16                     | 32 × 16                                                                                   | 32 × 16                    |
| Policy epochs / minibatch size                          | 1 / 16 prompts              | 1 / 16 prompts                                                                            | 1 / 16 prompts             |
| Policy clip ratio                                       | 0.2 / 0.28                  | 0.2 / 0.28                                                                                | 0.2 / 0.28                 |
| Entropy coef. / KL loss                                 | 0 / disabled                | 0 / disabled                                                                              | 0 / disabled               |
| Loss aggregation                                        | token-mean                  | token-mean                                                                                | token-mean                 |
| Max. prompt / thinking / response 4,096 / 4,096 / 6,144 |                             | 4,096 / 4,096 / 6,144                                                                     | 4,096 / 4,096 / 6,144      |
| Rollout temperature                                     | 1.0                         | 1.0                                                                                       | 1.0                        |
| Training steps                                          | 300                         | 300                                                                                       | 300                        |
| Val. rollouts / temp. / top-p,k                         | 8 / 0.6 / 0.95 / 10         | 8 / 0.6 / 0.95 / 10                                                                       | 8 / 0.6 / 0.95 / 10        |
| Evaluation sets                                         |                             | PDB-Single held-out, PDB-Wild PDB-Single held-out, PDB-Wild PDB-Single held-out, PDB-Wild |                            |
| Hardware                                                | 4 NVIDIA GH200              | 4 NVIDIA GH200                                                                            | 4 NVIDIA GH200             |
| GPU hours                                               | 91                          | 98                                                                                        | 96                         |

Table 11: Training hyperparameters of the precise code debugging experiment.

**Notes.** Edit precision is the fraction of edited lines that PDB's evaluator verifies as necessary (single-line mode, tolerance 2, during training; multi-line mode, tolerance 1, at evaluation); an empty edit scores zero. PreciseCoder's second objective is F1 = 2 precision ˜*r/*(precision + *r*˜) with *r*˜ = 1 if the program passes and the recall otherwise. The level is stated in the prompt as "Edit budget level: *λ*precision". PDB has no official split of PDB-Single, so we hold out 1,205 of its buggy programs for evaluation and train on the other 5,276, each paired with the five levels (26,380 prompts). Evaluation uses the step-300 checkpoint on the PDB-Single held-out set (1,205 programs) and PDB-Wild (480 tasks, with 34 from BigCodeBench [\(Zhuo et al.,](#page-17-2) [2025\)](#page-17-2), 218 from LiveCodeBench [\(Jain et al.,](#page-13-10) [2025\)](#page-13-10) and 228 from SWE-smith [\(Yang et al.,](#page-16-12) [2025b\)](#page-16-12)).

**Differences from PreciseCoder's recipe.** PreciseCoder is trained with the reward and optimizer of [Zhan et al.](#page-16-1) [\(2026\)](#page-16-1) but under the settings above, which all three methods share. The original recipe uses 6 rollouts per prompt, learning rate 10−<sup>6</sup> , a KL penalty of 0.005, 2 epochs, a minimal-edit prompt and no preference conditioning; here every method uses 16 rollouts, learning rate 2 × 10−<sup>6</sup> , no KL penalty, 300 steps, and five *λ*-conditioned levels.

**Evaluation pipelines.** The PDB-Single held-out set and the BigCodeBench and Live-CodeBench parts of PDB-Wild are evaluated with the training framework's validation loop. SWE-smith tasks need their repositories' Docker images, so they are evaluated on them with PDB's evaluator.

#### <span id="page-38-1"></span>**E.2 Hypervolume, Per-Level Results and Training Curves**

<span id="page-38-0"></span>[Table 12](#page-38-0) reports the hypervolume of each method, [Table 13](#page-39-0) the results at every level, and [Figure](#page-39-3) [17](#page-39-3) the training curves.

|                   | PDB-Single held-out  | PDB-Wild             | BCB+LCB              | SWE-smith            |
|-------------------|----------------------|----------------------|----------------------|----------------------|
| PowerRL (r = 0.5) | 0.514 [0.489, 0.540] | 0.131 [0.109, 0.155] | 0.220 [0.180, 0.268] | 0.060 [0.042, 0.082] |
| GDPO              | 0.485 [0.461, 0.510] | 0.094 [0.077, 0.115] | 0.187 [0.151, 0.229] | 0.027 [0.017, 0.040] |
| PreciseCoder      | 0.492 [0.469, 0.517] | 0.107 [0.089, 0.130] | 0.198 [0.164, 0.241] | 0.039 [0.026, 0.058] |

Table 12: Hypervolume of the (pass rate, edit precision) front with respect to the origin, with 95% bootstrap intervals over problems (2,000 resamples). PDB-Wild pools BCB+LCB (252 tasks) and SWE-smith (228 tasks).

<span id="page-39-0"></span>

|                                | Pow                      | verRL (r = | 0.5)  |       | GDPO      |       | PreciseCoder |           |       |  |
|--------------------------------|--------------------------|------------|-------|-------|-----------|-------|--------------|-----------|-------|--|
| $\lambda_{\mathrm{precision}}$ | precision pass precision |            | F1    | pass  | precision | F1    | pass         | precision | F1    |  |
| PDB-Sing                       | le held-d                | $out\ set$ |       |       |           |       |              |           |       |  |
| 0.1                            | 0.643                    | 0.700      | 0.713 | 0.617 | 0.711     | 0.718 | 0.643        | 0.732     | 0.738 |  |
| 0.3                            | 0.630                    | 0.749      | 0.743 | 0.581 | 0.759     | 0.739 | 0.641        | 0.736     | 0.739 |  |
| 0.5                            | 0.601                    | 0.777      | 0.755 | 0.573 | 0.769     | 0.745 | 0.636        | 0.749     | 0.749 |  |
| 0.7                            | 0.578                    | 0.790      | 0.755 | 0.533 | 0.784     | 0.739 | 0.617        | 0.760     | 0.752 |  |
| 0.9                            | 0.530                    | 0.807      | 0.747 | 0.518 | 0.792     | 0.737 | 0.626        | 0.766     | 0.758 |  |
| PDB-Wile                       | d                        |            |       |       |           |       |              |           |       |  |
| 0.1                            | 0.293                    | 0.399      | 0.408 | 0.248 | 0.350     | 0.359 | 0.276        | 0.375     | 0.376 |  |
| 0.3                            | 0.286                    | 0.425      | 0.417 | 0.231 | 0.377     | 0.365 | 0.276        | 0.378     | 0.377 |  |
| 0.5                            | 0.283                    | 0.439      | 0.420 | 0.233 | 0.381     | 0.364 | 0.273        | 0.385     | 0.382 |  |
| 0.7                            | 0.274                    | 0.442      | 0.414 | 0.204 | 0.372     | 0.342 | 0.262        | 0.384     | 0.376 |  |
| 0.9                            | 0.257                    | 0.448      | 0.407 | 0.198 | 0.372     | 0.338 | 0.259        | 0.389     | 0.381 |  |

Table 13: Pass rate, edit precision and F1 per level on PDB (mean over 8 samples per problem); the best value per metric at each level is in bold. F1 is the second objective of PreciseCoder as defined in Appendix E.1. Averaged over the five levels, the F1 of PowerRL exceeds that of PreciseCoder by 0.035 on PDB-Wild (95% bootstrap interval [0.015, 0.054] over problems).

<span id="page-39-3"></span>![](_page_39_Figure_2.svg)

![](_page_39_Figure_3.svg)

Figure 17: **Training curves of precise code debugging.** Pass rate and edit precision of each level on the training set.

#### <span id="page-39-2"></span>F Search Agent

#### <span id="page-39-1"></span>F.1 Setup

Table 14 lists the training settings of the four methods.

Notes. The search-cost reward is  $\max(0, 1-n/8)$  for a trajectory that answers after n searches and zero otherwise; EM is exact match against any gold alias after answer normalization. AnySearch uses the scalar reward of Sun et al. (2026) shown in Table 14, with the coefficients of its official implementation. In it  $R_{\rm acc}$  is EM,  $R_{\rm format}$  indicates a trajectory in the required format, and  $R_{\rm length}$  falls linearly from 0 to -1 between 2,048 and 3,072 generated tokens. The budget term is  $R_{\rm tool} = \frac{B-n}{B} \left(1 - \frac{n-n_{\rm min}}{n_{\rm max}-n_{\rm min}+10^{-6}}\right)$  for a correct trajectory with n searches under budget

<span id="page-40-1"></span>

| Hyperparameter                                      | PowerRL (r = 0.5)        | GDPO                                                                    | AnySearch                          | Search-R1               |  |
|-----------------------------------------------------|--------------------------|-------------------------------------------------------------------------|------------------------------------|-------------------------|--|
| Gradient estimator                                  | PowerRL (cont.), r = 0.5 | GDPO                                                                    | official implementation            | GRPO                    |  |
| Conditioning                                        | λcost in the prompt      | λcost in the prompt                                                     | budget B in the prompt             | none                    |  |
| Weight λcost / budget B                             | {0, 0.2, 0.4, 0.6, 0.8}  | {0, 0.2, 0.4, 0.6, 0.8}                                                 | official curriculum                | –                       |  |
| Weight λEM                                          | 1 − λcost                | 1 − λcost                                                               | –                                  | –                       |  |
| Rewards                                             | EM, search cost          | EM, search cost                                                         | 0.5 Racc + 0.15 Rformat            | EM                      |  |
|                                                     |                          |                                                                         | + 0.05 Rlength + γq Rtool          |                         |  |
| Curriculum                                          | none                     | none                                                                    | Phase I 1–60, Phase II 61–150 none |                         |  |
| Model                                               | Qwen3.5-4B (thinking)    | Qwen3.5-4B (thinking)                                                   | Qwen3.5-4B (thinking)              | Qwen3.5-4B (thinking)   |  |
| Training data                                       |                          | HotpotQA, MuSiQue train HotpotQA, MuSiQue train HotpotQA, MuSiQue train |                                    | HotpotQA, MuSiQue train |  |
| Optimizer                                           | AdamW                    | AdamW                                                                   | AdamW                              | AdamW                   |  |
| Learning rate / schedule                            | 10−6 / constant          | 10−6 / constant                                                         | 10−6 / constant                    | 10−6 / constant         |  |
| Weight decay / grad. clipping                       | 0.01 / 1                 | 0.01 / 1                                                                | 0.01 / 1                           | 0.01 / 1                |  |
| Prompts × rollouts / step                           | 128 × 16                 | 128 × 16                                                                | 128 × 16                           | 128 × 16                |  |
| Policy epochs                                       | 1                        | 1                                                                       | 1                                  | 1                       |  |
| Entropy coef. / KL loss                             | 0 / disabled             | 0 / disabled                                                            | 0 / disabled                       | 0 / disabled            |  |
| Loss aggregation                                    | token-mean               | token-mean                                                              | token-mean                         | token-mean              |  |
| Max. searches / turns                               | 8 / 11                   | 8 / 11                                                                  | 8 / 11                             | 8 / 11                  |  |
| Max. tokens / turn, trajectory 2,048 / 8,192        |                          | 2,048 / 8,192                                                           | 2,048 / 8,192                      | 2,048 / 8,192           |  |
| Rollout temperature                                 | 1.0                      | 1.0                                                                     | 1.0                                | 1.0                     |  |
| Training steps                                      | 150                      | 150                                                                     | 150                                | 150                     |  |
| Val. rollouts / temp. / top-p,k 1 / 0.6 / 0.95 / 10 |                          | 1 / 0.6 / 0.95 / 10                                                     | 1 / 0.6 / 0.95 / 10                | 1 / 0.6 / 0.95 / 10     |  |
| Evaluation sets                                     | HotpotQA, MuSiQue dev    | HotpotQA, MuSiQue dev                                                   | HotpotQA, MuSiQue dev              | HotpotQA, MuSiQue dev   |  |
| Hardware                                            | 4 NVIDIA GH200           | 4 NVIDIA GH200                                                          | 4 NVIDIA GH200                     | 4 NVIDIA GH200          |  |
| GPU hours                                           | 39                       | 26                                                                      | 40                                 | 90                      |  |

Table 14: Training hyperparameters of the search-agent experiment.

*B* and zero otherwise, where *n*min and *n*max are the fewest and the most searches among the correct trajectories of the group. Its weight *γ<sup>q</sup>* is 0*.*3 times the fraction of correct trajectories in the group. The PowerRL and GDPO level is stated in the prompt as "Search budget level: *λ*cost" with a one-sentence instruction, after the Search-R1 instruction [\(Jin et al.,](#page-13-3) [2025\)](#page-13-3); AnySearch's prompt states "You have a total of *B* searches available". Search-R1 uses the instruction alone, with EM as its only reward and the GRPO advantage, on the same questions. Its steps take the longest, as it issues the most searches per question. In AnySearch's Phase I the budget state is shown after every search and *B* decreases in equal blocks; in Phase II the budget appears in the prompt only and *B* is sampled adaptively. Training uses 24,737 questions, about half from each dataset. HotpotQA train contributes 12,000 questions stratified by its difficulty label (6,000 hard, 4,500 medium and 1,500 easy). MuSiQue train contributes 6,000 of its 2-hop questions, all 4,387 3-hop questions and all 1,175 4-hop questions, with each 4-hop question included twice. The prompt is at most 1,024 tokens and the 8,192-token trajectory limit includes retrieved text; a trajectory that reaches a limit without an answer scores zero. Retrieval uses e5-base-v2 [\(Wang](#page-16-13) [et al.,](#page-16-13) [2022\)](#page-16-13) over the 2018 Wikipedia passages of [Karpukhin et al.](#page-13-11) [\(2020\)](#page-13-11) (21M passages), top 3 passages per search, at most 768 tokens. Evaluation uses the step-150 checkpoint with one trajectory per question and level (per budget for AnySearch, and one per question for Search-R1) on HotpotQA dev (fullwiki setting, 7,405 questions) and MuSiQue-Ans dev (2,417 questions: 2-hop 1,252, 3-hop 760, 4-hop 405).

**Differences from AnySearch's recipe.** AnySearch keeps the prompts, budget protocol, answer extraction, reward and curriculum of its official implementation and otherwise uses the settings above, which all methods share. The only difference from the official recipe is that there is no KL penalty (the official recipe uses 0.001).

# <span id="page-40-0"></span>**F.2 Hypervolume, Per-Level Results and Training Curves**

[Table 15](#page-41-1) reports the hypervolume of each method, [Table 16](#page-41-2) the results at every level, and [Figure](#page-41-0) [18](#page-41-0) the training curves.

|                   | HotpotQA             | MuSiQue              |
|-------------------|----------------------|----------------------|
| PowerRL (r = 0.5) | 0.464 [0.454, 0.474] | 0.247 [0.232, 0.262] |
| GDPO              | 0.238 [0.231, 0.249] | 0.088 [0.077, 0.099] |
| AnySearch         | 0.358 [0.350, 0.368] | 0.174 [0.163, 0.188] |
| Search-R1         | 0.231 [0.225, 0.238] | 0.119 [0.110, 0.127] |

<span id="page-41-1"></span>Table 15: Hypervolume of the (EM, search-cost reward) front with respect to the origin, with 95% bootstrap intervals over questions (2,000 resamples). The AnySearch front is taken over its eight budgets, and Search-R1 has a single operating point.

<span id="page-41-2"></span>

|          | PowerRL (r = 0.5), λcost |      |      |      |      |      | GDPO, λcost |      |                                                                                                             |      | AnySearch, B |      |      |      |      |      |      |      | Search-R1 |
|----------|--------------------------|------|------|------|------|------|-------------|------|-------------------------------------------------------------------------------------------------------------|------|--------------|------|------|------|------|------|------|------|-----------|
|          | 0.0                      | 0.2  | 0.4  | 0.6  | 0.8  | 0.0  | 0.2         | 0.4  | 0.6                                                                                                         | 0.8  | 1            | 2    | 3    | 4    | 5    | 6    | 7    | 8    | –         |
| HotpotQA |                          |      |      |      |      |      |             |      |                                                                                                             |      |              |      |      |      |      |      |      |      |           |
| EM       |                          |      |      |      |      |      |             |      | 0.514 0.478 0.441 0.326 0.245 0.235 0.238 0.237 0.238 0.235 0.338 0.386 0.408 0.413 0.406 0.412 0.414 0.412 |      |              |      |      |      |      |      |      |      | 0.496     |
| F1       |                          |      |      |      |      |      |             |      | 0.641 0.601 0.559 0.427 0.335 0.318 0.323 0.321 0.322 0.319 0.439 0.491 0.516 0.521 0.513 0.518 0.521 0.520 |      |              |      |      |      |      |      |      |      | 0.620     |
| Searches | 3.60                     | 1.65 | 1.21 | 0.47 | 0.09 | 0.00 | 0.00        | 0.00 | 0.00                                                                                                        | 0.00 | 0.89         | 1.15 | 1.31 | 1.34 | 1.32 | 1.36 | 1.37 | 1.35 | 3.95      |
| MuSiQue  |                          |      |      |      |      |      |             |      |                                                                                                             |      |              |      |      |      |      |      |      |      |           |
| EM       |                          |      |      |      |      |      |             |      | 0.299 0.238 0.197 0.112 0.077 0.083 0.088 0.078 0.082 0.075 0.117 0.177 0.187 0.199 0.197 0.197 0.199 0.204 |      |              |      |      |      |      |      |      |      | 0.290     |
| F1       |                          |      |      |      |      |      |             |      | 0.408 0.339 0.294 0.202 0.164 0.167 0.173 0.166 0.164 0.162 0.209 0.268 0.279 0.295 0.293 0.292 0.290 0.297 |      |              |      |      |      |      |      |      |      | 0.378     |
| Searches | 4.47                     | 1.46 | 0.82 | 0.19 | 0.03 | 0.00 | 0.00        | 0.00 | 0.00                                                                                                        | 0.00 | 0.95         | 1.34 | 1.53 | 1.60 | 1.61 | 1.61 | 1.63 | 1.62 | 4.29      |

Table 16: Search-agent results per level at step 150, one trajectory per question and level; searches is the mean number of searches per question. MuSiQue pools its 2-, 3- and 4-hop questions. The highest EM and F1 in each row are in bold; the highest within each conditioned baseline are underlined (ties all marked). Search-R1 has no levels.

shade within each method (light to dark)

<span id="page-41-0"></span>![](_page_41_Figure_4.svg)

Figure 18: **Training curves of the search agent.** GDPO stops searching at every level within the first twenty steps and does not resume. The levels of PowerRL separate in the number of searches.