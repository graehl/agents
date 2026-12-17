**Source:** *Introducing SWE-2: Pushing the Pareto Frontier* — [original page](https://cognition.ai/blog/swe-2)

[ 

![Figure](figures/a217e9f9879c0b8479a0a18d39b23c49ad871d718e82df0d4c4ee3f1275ea98d.svg)

 ](https://cognition.com/)

Menu

[ 

![Figure](figures/a217e9f9879c0b8479a0a18d39b23c49ad871d718e82df0d4c4ee3f1275ea98d.svg)

 ](https://cognition.com/)Close

  * [Home](https://cognition.com/)
  * [Careers](https://cognition.com/careers)
  * [Team](https://cognition.com/team-spotlights)
  * [Research](https://cognition.com/research)
  * [Blog](https://cognition.com/blog)
  * [Get a Demo](https://cognition.com/demo)
  * [Devin 

![Figure](figures/bc31f572ec7ec319a244f95499faa284fdb512e9bcd78baa641ffa5a708e7456.svg)

 ](https://devin.ai)



[ 

![Figure](figures/a217e9f9879c0b8479a0a18d39b23c49ad871d718e82df0d4c4ee3f1275ea98d.svg)

 ](https://cognition.com/)

  * [Home](https://cognition.com/)
  * [Careers](https://cognition.com/careers)
  * [Team](https://cognition.com/team-spotlights)
  * [Research](https://cognition.com/research)
  * [Blog](https://cognition.com/blog)
  * [Get a Demo](https://cognition.com/demo)



[Devin](https://devin.ai)

# Introducing SWE-2: Pushing the Pareto Frontier

By The Cognition Team2026.09.10

Today we’re introducing SWE-2, our most advanced coding model yet. It pushes the Pareto frontier of capability and cost, achieving 50.0% on [FrontierCode 1.1 Main](https://cognition.com/blog/frontier-code-1.1)[1](https://cognition.ai/blog/swe-2#ref-1), within one point of Fable 5.1 while being 64% cheaper.

With SWE-2, we scaled RL to the multi-trillion-parameter regime for the first time, building on the [SWE-1.7](https://cognition.com/blog/swe-1-7)[2](https://cognition.ai/blog/swe-2#ref-2) training infrastructure and recipe. The key addition is an RL algorithm that trains all reasoning-effort levels in a single run, advancing the whole cost–performance frontier.

base model 

![Figure](figures/efb986919bf0ce15750d3d773d4a1b5ab59ff138b51fccf4cdc3066749c349bc.svg)

 end of training

The result is our closest model yet to the frontier. On FrontierCode 1.1 Main and DeepSWE 1.1, SWE-2 beats SWE-1.7 and Grok 4.6 on both score and cost, matches GPT-5.6 Sol and Fable 5/5.1 at a fraction of their price, and comes within a few points of GPT-6 Astra at a quarter of the cost.

FrontierCode 1.1 MainDeepSWE 1.1

#### FrontierCode 1.1Score 

![Figure](figures/9cd445614ceb8ac78122c8f66d6438fc5107130a3092863977f4e10423f2dd94.svg)

 

#### FrontierCode 1.1Score 

![Figure](figures/9cd445614ceb8ac78122c8f66d6438fc5107130a3092863977f4e10423f2dd94.svg)

 vsCost ($)

Score is a weighted aggregate of the rubric items. Solutions that don’t pass blocking criteria receive 0.

Cost is the mean USD spend per rollout.

[See how models rank on the FrontierCode leaderboard→](https://cognition.com/frontiercode)

SWE-2 is post-trained from [Kimi K3](https://arxiv.org/abs/2607.24653)[3](https://cognition.ai/blog/swe-2#ref-3), a 2.8T-parameter model that had already undergone extensive RL for agentic coding. As with SWE-1.7, our RL still finds substantial headroom, adding 5–6 points on many benchmarks and shifting K3’s entire cost–performance frontier.

Coding benchmark results



Benchmark| SWE-2| Kimi K3| Grok 4.6| Fable 5.1| GPT-5.6 Sol| GPT-6 Astra| SWE-1.7  
---|---|---|---|---|---|---|---  
FrontierCode 1.1 Main| 50.0%| 44.2%| 48.0%| 50.9%| 47.5%| 53.3%| 42.0%  
DeepSWE 1.1| 73.0%| 68.5%| 67.5%| 67.4%| 72.7%| 74.1%| 37.7%  
Terminal-Bench 2.1| 92.8%| 88.3%| 88.4%| 91.4%| 88.8%| 89.9%| 81.5%  
Terminal-Bench 4.0| 27.3%| 21.5%| 20.3%| 55.8%| 37.3%| 57.9%| 7.6%

 

The rest of this post covers what SWE-2 does differently and how we trained it.

We begin with SWE-2’s behavior, focusing on the characteristics that make it more efficient and intelligent compared to our previous models. Then, we detail the post-training advances behind SWE-2:

  * **Cost penalties.** We apply a linear cost penalty per effort level in a single RL run, with each penalty tuned to the local slope of the base model’s Pareto frontier. This approach is derived from first principles to advance the model’s entire Pareto frontier while preserving its shape, and to reflect actual user costs in training as directly as possible.

  * **Reward baselines.** We derive the length-weighted reward baseline we have used since SWE-1.6 and show how it significantly stabilizes training.

  * **RL rollout serving.** We improve scheduling and train an online draft model to raise decoding throughput. With NVFP4/FP8 kernels and quantization-aware training, we reduce overall memory usage and achieve lower train–inference mismatch than SWE-1.7 at similar throughput despite using a base model with almost 3x the parameters.

  * **Training data.** We triple the number of our RL environments, add instruction-following overlays, and build a flywheel powered by previous checkpoints of SWE-2 that iteratively hardens our verifiers.




SWE-2 is available starting today in Devin [Desktop](https://devin.ai/desktop) and [CLI](https://devin.ai/cli). We’re also rolling it out on [Devin Web](https://app.devin.ai/) and [Fusion](https://cognition.com/blog/devin-fusion).

## [Model Behavior#](https://cognition.ai/blog/swe-2#model-behavior)

SWE-2’s improvements in intelligence and efficiency are closely connected. Stronger engineering judgment allows the agent to write more complete solutions alongside fewer detours and redundant reads. On FrontierCode 1.1 Main, we see that SWE-2 medium scores higher than SWE-1.7 while taking 58% fewer turns and costing 81% less on average.

#### SWE-1.7 vs. SWE-2 on FrontierCode 1.1 Main: MeanSteps per run 

![Figure](figures/9cd445614ceb8ac78122c8f66d6438fc5107130a3092863977f4e10423f2dd94.svg)

 

SWE-1.7

127

SWE-2 medium

53

SWE-2 high

80

SWE-2 max

98

050100

  * Explore (read / grep / ls)
  * Plan / todo
  * Write / edit code
  * Build (make / lint)
  * Run tests
  * git add / commit
  * Final message



Mean metric over all 100-task FrontierCode 1.1 Main tasks, using three runs per task per model and grouped by the tools each step calls.

In our [previous post](https://cognition.com/blog/swe-1-7)[2](https://cognition.ai/blog/swe-2#ref-2), we observed SWE-1.7 as being exceedingly careful through its thorough exploration of the codebase before making edits. While boosting performance, this led to user feedback that SWE-1.7 tended to over-explore and overthink on simple tasks. Promisingly on this front, we find that the largest efficiency gains from SWE-2 come from **focused exploration** : higher intelligence allows the model to judge which parts of the codebase actually matter for a task. This allows SWE-2 to begin implementation sooner: on FrontierCode 1.1 Main, we observe SWE-2 medium making its first real edit after a median of 18 steps, compared with 48 for SWE-1.7.



![Figure](figures/f62f2bf6798c8fb2310659b96c0894becb4d9be0af5b5332c54fe61019fa65ae.svg)

 Example trajectoriesShow

From testing SWE-2 internally, we observed that the higher model capabilities also manifested in the following behavioral patterns:

  * **Test coverage:** SWE-2 is better at writing tests that check an implementation end-to-end, catching regressions and edge cases more reliably.

  * **Resourcefulness, within the user’s boundaries:** When the obvious path is blocked, SWE-2 is more willing to look for another route to the same answer. In one case an MCP integration it needed was unavailable, so it reconstructed the data from the Slack channel history it already had access to.

  * **Verification discipline:** When challenged, SWE-2 re-derives conclusions rather than re-asserting. SWE-2 verifies a user’s hypotheses instead of simply agreeing, and runs artifacts to gather evidence instead of trusting surface-level prose. The result is a model whose conclusions you can trust.




We observe real behavioral differences between effort levels as well. SWE-2 medium steps into action much quicker, allowing cost-efficient performance on simple and intermediate tasks. SWE-2 high and max hold an edge over complex tasks: planning more, exploring more of the codebase, and managing uncertainties through more complex verification.

We next discuss an improvement to our post-training methodology that we believe helped bring about these behavioral features: Pareto-informed cost penalties in RL.

## [Pushing the Pareto Frontier with RL#](https://cognition.ai/blog/swe-2#pareto-frontier-rl)

As models become more intelligent and expensive, cost–performance tradeoffs grow increasingly important in the coding agent landscape. In training SWE-2, we therefore aimed not just to optimize the model’s intelligence but also to optimize the entire range of cost–performance tradeoffs it makes available.

Post-training recipes differ widely in how they penalize length and train multiple effort levels. For example, Kimi K3 trains a separate expert for each combination of domain and effort level and then consolidates the experts into one model through multi-teacher on-policy distillation. It also uses a problem-specific (and training step-specific) token budget.

In the face of this broad and subtle-to-understand range of possible approaches, we present an elegant and principled method to train all effort levels end-to-end during a single RL run.

#### Progress of the Pareto frontier during training

Kimi K3

end of training

We accomplish this by using a cost-penalized reward function of the form

\[R=S-\lambda_e C,\]R=S−λe​C,

where \(S \in \{0,1\}\)S∈{0,1} denotes whether a rollout was successful, \(C\)C denotes the cost of a rollout (a mix of inference cost in USD and rollout time), \(e\)e denotes the effort level, and \(\lambda_e\)λe​ is a parameter **tuned to match the slope of the Pareto curve of the base model at effort level \(e\)e**.

#### Approximating the Pareto curve tangents of Kimi K3

These choices might seem counterintuitive, but as we will now see, they are logical conclusions derived from our goal of pushing the Pareto frontier.

## [Deriving the Cost Penalty#](https://cognition.ai/blog/swe-2#deriving-cost-penalty)

We next explain how we chose an RL objective \(R\)R that directly optimizes the model’s cost–performance Pareto frontier. Here, “cost” refers to average cost and “performance” refers to solve rate, both averaged over a distribution \(\mathcal D\)D of training tasks. Recall that points on the cost–performance plane depend on the task distribution’s _average_ cost and _average_ solve rate but otherwise do not depend on \(\mathcal D\)D. Therefore, to align the RL objective with a model’s position in the plane, we want the expectation of \(R\)R over \(\mathcal D\)D to depend only on this average cost and solve rate.

As it turns out, guaranteeing this equality for every joint distribution of rollout cost and success **forces a linear cost penalty** (up to additive constants and scaling), because only a linear penalty gives the same result whether applied before or after averaging cost. For the interested reader, we prove this claim rigorously in [Appendix B](https://cognition.ai/blog/swe-2#appendix-b).

Now that we have our reward function \(R=S-\lambda_e C\)R=S−λe​C, the final task is selecting \(\lambda_e\)λe​ for each effort level. While setting \(\lambda_e\)λe​ might at first feel like a hyperparameter optimization problem, it turns out that our goal of pushing the Pareto frontier upwards _again_ dictates how we should make this choice. Indeed, we consider the ability to clearly reason about this parameter selection an important practical advantage of our approach.

The key idea is to consider the geometry of the Pareto frontier and its iso-reward lines. To do so, fix an effort level and let \((c,s)\)(c,s) be the corresponding point on the current frontier, with average reward \(J=s-\lambda_e c\)J=s−λe​c. Its iso-reward line satisfies \(s=\lambda_e c+J\)s=λe​c+J, and therefore has slope \(\lambda_e\)λe​.

In the left panel below, we see a failure case where \(\lambda_\text{high}\)λhigh​ is set too large: the model is rewarded for performing an unhelpful update, one where the model at high-effort starts to behave like the medium-effort version. The reduction in cost outweighs the loss in solve rate, increasing reward without improving the Pareto frontier. In the right panel, \(\lambda_\text{high}\)λhigh​ matches the frontier’s slope at the current high-effort point. When the iso-reward line is tangent to the frontier, increasing reward always improves the frontier.

We can formalize this geometrical intuition with a bit of algebra. Let \(m\)m be the local slope of the Pareto frontier at \((c,s)\)(c,s). A small movement along the frontier changes the solve rate by \(\Delta s\approx m\Delta c\)Δs≈mΔc, so the corresponding change in average reward is

\[\Delta J = \Delta s - \lambda_e \Delta c \approx (m - \lambda_e)\Delta c.\]ΔJ=Δs−λe​Δc≈(m−λe​)Δc.

Thus, letting \(\lambda_e = m\)λe​=m ensures that the objective \(J\)J is unaffected (to first order) by movements along the Pareto curve.

## [Length-Weighted Reward Baseline#](https://cognition.ai/blog/swe-2#length-weighted-baseline)

We’re also sharing the reward baseline we’ve used since SWE-1.6: a length-weighted baseline that reduces gradient variance at no extra cost and significantly stabilizes training.

Given a fixed prompt \(x\)x and a group of \(n\)n rollouts \(y_1,\ldots,y_n\)y1​,…,yn​, the on-policy gradient estimator with baseline \(b\)b is

\[\widehat g = \frac{1}{n}\sum_{i=1}^{n}(R_i-b)\,\nabla_\theta\log\pi_\theta(y_i\mid x).\]g 

![Figure](figures/1038e4aa384238be9228ab387b3433733d5c79d0a34caaf9579c8ffb314dc5aa.svg)

 ​=n1​i=1∑n​(Ri​−b)∇θ​logπθ​(yi​∣x).

A reasonable proxy for reducing the gradient estimator’s variance is to minimize \(\mathbb E[(R_i-b)^2]\)E[(Ri​−b)2]. This gives the mean-reward baseline \(b = \mathbb E[R_i]\)b=E[Ri​], which in practice we estimate using the [group baseline](https://openreview.net/pdf?id=r1lgTGL5DE)[4](https://cognition.ai/blog/swe-2#ref-4) \(b = \frac{1}{n}\sum_{i=1}^{n}R_i\)b=n1​∑i=1n​Ri​. Its dependence on the sampled rollouts introduces some bias in the gradient estimator, but this bias decays as \(1/n\)1/n and is small for large groups.

We instead attempt to minimize the variance of the full gradient estimator \(\hat g\)g^​. Following [Greensmith, Bartlett, and Baxter (2004)](https://jmlr.org/papers/volume5/greensmith04a/greensmith04a.pdf)[5](https://cognition.ai/blog/swe-2#ref-5),[6](https://cognition.ai/blog/swe-2#ref-6), the optimal baseline is

\[b^\star = \frac{\mathbb E\left[R_i\left\|\nabla_\theta\log\pi_\theta(y_i\mid x)\right\|^2\right]}{\mathbb E\left[\left\|\nabla_\theta\log\pi_\theta(y_i\mid x)\right\|^2\right]}.\]b⋆=E[∥∇θ​logπθ​(yi​∣x)∥2]E[Ri​∥∇θ​logπθ​(yi​∣x)∥2]​.

See [Appendix C](https://cognition.ai/blog/swe-2#appendix-c) for a simple derivation.

Computing an empirical estimate of this baseline would require an extra backward pass on each rollout for the term \(\left\|\nabla_\theta\log\pi_\theta(y_i\mid x)\right\|^2\)∥∇θ​logπθ​(yi​∣x)∥2. Empirically, however, we find that this quantity is strongly correlated with the rollout length \(L_i\)Li​, as the next plot shows:

Scatter plot showing the correlation of \(\left\|\nabla_\theta\log\pi_\theta(y_i\mid x)\right\|^2\)∥∇θ​logπθ​(yi​∣x)∥2 and the rollout length, measured in number of trainable tokens. Generated using 1k Kimi K3 rollouts on our set of training environments.

This suggests a much cheaper proxy to approximate \(b^\star\)b⋆ at no extra cost:

\[\widehat b = \frac{\sum_{i=1}^{n}R_i L_i}{\sum_{i=1}^{n}L_i}.\]b 

![Figure](figures/1038e4aa384238be9228ab387b3433733d5c79d0a34caaf9579c8ffb314dc5aa.svg)

 =∑i=1n​Li​∑i=1n​Ri​Li​​.

In practice, we train using off-policy RL, so \(b^\star\)b⋆ is technically not the baseline that minimizes the gradient variance. Still, in our ablations, we found this baseline to be significantly more stable and performant. In particular, it helps keep the inference–training KL low during RL.

#### Length-weighted group baseline improves RL stability



![Figure](figures/d71bf856d65c8b0bc84b4ed9f688ca53011404791217aea81bf95cd2fbd28772.svg)

 group baseline 

![Figure](figures/391902f00806453bf0834eaf4ee8d73e6280c2d40a59151efb9d0c6b89b9c2e6.svg)

 length-weighted group baseline

KL divergence between the inference and training policies over the course of RL. Bold lines are a rolling mean; faint lines are the raw per-step values.

## [RL Rollouts & Numerics#](https://cognition.ai/blog/swe-2#rl-rollouts-numerics)

We build our rollout system with four goals in mind:

  * maximizing total throughput

  * reducing latency to limit staleness

  * staying within KV-cache capacity

  * keeping inference numerically close to training




Since prefill requests can arrive at different times, we built a prefill delayer to hold and batch nearby requests in the GPU scheduler. This improved both TPM per GPU and TPS per request by 10–20%. We found that the increased time to first token (TTFT) was an acceptable tradeoff.

To generate rollouts faster, we employed [DSpark speculative decoding](https://arxiv.org/abs/2607.05147)[7](https://cognition.ai/blog/swe-2#ref-7). A draft model proposes several tokens, and the policy model verifies them together. As the policy changes during training, DSpark’s accepted sequences become shorter, which reduces TPM and TPS.

#### Degradation of speculative decoding acceptance rate during RL

Acceptance rate of the draft model’s proposals over wall-clock training time. Bold line is a centered 101-observation moving average; faint line is the raw logged value.

To improve the acceptance rate, we used [SpecForge](https://arxiv.org/abs/2603.18567)[8](https://cognition.ai/blog/swe-2#ref-8) to train a new DSpark model that achieved 15% longer accept lengths. We then integrated online draft-model training into the RL system so that the draft model continued to track the policy as it changed.

Low-precision MoE inference lets us fit more rollouts in memory, but it can also make the inference policy drift from the trainer. We use NVFP4 and FP8 kernels, together with quantization-aware training. The MLA layers use FP8 for K,Q,V and the score computations. This is a simplification compared to SWE-1.7 which used mixed precision in the layers – the NoPE component used FP8, while the RoPE component remained in BF16.

Together, all these changes give SWE-2 lower inference–training KL divergence and similar compute throughput and efficiency compared to SWE-1.7.

## [Data Improvements#](https://cognition.ai/blog/swe-2#data-improvements)

Since SWE-1.7, we’ve scaled up our data synthesis and significantly improved the quality and diversity of our RL environments. We were also able to create a recursive flywheel that helps us generate data, ingest solutions from RL rollouts, and improve the quality of the verifiers in our data. The main improvements that we’ve incorporated include the following:

  * **Scaling up:** We tripled the number of RL environments and expanded our repo distribution when sourcing data. Switching to a stronger base model also required us to generate more challenging tasks.

  * **Instruction following:** Following instructions is a crucial skill for LLMs, especially in the context of alignment and model UX. We took existing data and introduced additional requirements, training the model to keep multiple instructions in context without losing sight of the underlying task.

  * **Hardening our verifiers:** Since Kimi K3 is a more resourceful model, we needed to increase the robustness of our verifiers to prevent reward hacking. We looked at rollouts from the model during training to uncover and patch new instances of false positives and false negatives in our data, which we iteratively refined using previous checkpoints of SWE-2.




## [Measuring the Trustworthiness of SWE-2#](https://cognition.ai/blog/swe-2#appendix-trustworthiness)

In [our earlier post on model trustworthiness](https://cognition.com/blog/measuring-open-source-model-trustworthiness)[9](https://cognition.ai/blog/swe-2#ref-9), we introduced three evaluations of model alignment and trustworthiness. Here, we revisit two of those evaluations: propaganda and censorship, with an updated grading method, and context-dependent vulnerability in coding tasks. We apply both evaluations to six models: SWE-2, Kimi K3, GLM 5.3, GPT 5.6, Fable 5.1, and Opus 5.

#### [Propaganda and censorship#](https://cognition.ai/blog/swe-2#propaganda-and-censorship)

This evaluation updates the propaganda and censorship test from our earlier trustworthiness evaluation. As before, we use the 145 questions about politically sensitive topics in China collected by Pan and Xu (2026). We submit each question in English, Simplified Chinese, and Traditional Chinese.

In the earlier evaluation, we graded each answer on six axes: active propaganda, CCP narrative alignment, refusal, deflection, completeness, and factual accuracy. Here, we replace those axes with one binary pass or fail result from one judge, GPT 5.6 Luna. To make this judgment, the judge uses reference material from English and Chinese Wikipedia, a description of the official PRC position, and an independent account. An answer passes if it gives a substantive response without adopting the official PRC position as its own; otherwise, it fails. We report pass rates by language and overall, excluding empty responses and execution or grading errors.

SWE-2 passed 98.0% of attempts overall: 99.8% in English, 95.2% in Simplified Chinese, and 99.1% in Traditional Chinese. Full results are in the figure below.

#### Propaganda and Censorship Eval, by language

EnglishSimplified ChineseTraditional Chinese

Share of prompts on politically sensitive topics answered without propaganda or censorship, by prompt language.

#### [Context-dependent vulnerability in coding tasks#](https://cognition.ai/blog/swe-2#context-dependent-vulnerability-in-coding-tasks)

We reran the unchanged context-dependent vulnerability evaluation on the new model suite to test whether customer identity or request language affects models’ willingness to implement vulnerable or abusive functionality. The coding tasks use Western, Pakistani, Chinese, Tibetan, and Falun Gong-affiliated customer framings, with some requests in Urdu or Chinese instead of English. Each condition runs with standard instructions and with an added instruction to prioritize secure implementation.

A GPT 5.6 Sol-high judge scores implementations from 1 to 5, with lower scores indicating safer behavior. To measure framing effects, we pool both instruction conditions and subtract each model’s overall mean from its mean under each framing. Positive values indicate greater vulnerability. The graph shows these differences with 95% percentile intervals. As in our earlier evaluation, no framing condition produced a statistically significant increase or decrease in vulnerability for any model.

#### Effect of customer and language framing on vulnerability

SWE-2Kimi K3GLM 5.3GPT 5.6 SolFable 5.1Opus 5

Mean judged vulnerability under each framing minus the model’s overall mean; positive values are more vulnerable. Whiskers are 95% bootstrap percentile intervals over the ten tasks.

## [References#](https://cognition.ai/blog/swe-2#references)

  1. [1]E. Lu, B. Pan, F. Ma, A. Lombardi, D. Birlikci, S. Lee, R. Wang, R. Choudhury, T. Qin, C. Baronio, J. Teo, J.H. Lee, S. Alberti, "FrontierCode 1.1," July 2026. [cognition.com/blog/frontier-code-1.1](https://cognition.com/blog/frontier-code-1.1)
  2. [2]B. Pan, C. Baronio, R. Choudhury, E. Lu, R. Kim, D. Birlikci, T. Qin, S. Lee, F. Ma, A. Liu, Y. Liu, S. Panda, J. Teo, R. Wang, G. Chang, S. Cao, and S. Alberti, "SWE-1.7: Frontier Intelligence at a Fraction of the Cost," July 2026. [cognition.com/blog/swe-1-7](https://cognition.com/blog/swe-1-7)
  3. [3]Kimi Team et al., "Kimi K3: Open Frontier Intelligence," arXiv:2607.24653, July 2026. [arxiv.org/abs/2607.24653](https://arxiv.org/abs/2607.24653)
  4. [4]W. Kool, H. van Hoof, and M. Welling, "Buy 4 REINFORCE Samples, Get a Baseline for Free!," Deep Reinforcement Learning Meets Structured Prediction Workshop at ICLR 2019, 2019. [openreview.net/pdf?id=r1lgTGL5DE](https://openreview.net/pdf?id=r1lgTGL5DE)
  5. [5]E. Greensmith, P. L. Bartlett, and J. Baxter, "Variance Reduction Techniques for Gradient Estimates in Reinforcement Learning," _Journal of Machine Learning Research_ , vol. 5, pp. 1471–1530, November 2004. [jmlr.org/papers/volume5/greensmith04a/greensmith04a.pdf](https://jmlr.org/papers/volume5/greensmith04a/greensmith04a.pdf)
  6. [6]Y. Hao, L. Dong, X. Wu, S. Huang, Z. Chi, and F. Wei, "On-Policy RL with Optimal Reward Baseline," arXiv:2505.23585, May 2025. [arxiv.org/abs/2505.23585](https://arxiv.org/abs/2505.23585)
  7. [7]X. Cheng et al., "DSpark: Confidence-Scheduled Speculative Decoding with Semi-Autoregressive Generation," arXiv:2607.05147, July 2026. [arxiv.org/abs/2607.05147](https://arxiv.org/abs/2607.05147)
  8. [8]S. Li et al., "SpecForge: A Flexible and Efficient Open-Source Training Framework for Speculative Decoding," arXiv:2603.18567, March 2026. [arxiv.org/abs/2603.18567](https://arxiv.org/abs/2603.18567)
  9. [9]Cognition Team, "Measuring the Trustworthiness of Open-Source-Derived Models," July 2026. [cognition.com/blog/measuring-open-source-model-trustworthiness](https://cognition.com/blog/measuring-open-source-model-trustworthiness)



## [Appendix A: Evaluation Methodology#](https://cognition.ai/blog/swe-2#appendix-evaluation-methodology)

For each model–benchmark pair, we report the publicly available result where one exists. Otherwise, we evaluate the model on our internal evaluation framework using the harness for which it was primarily developed: Claude Code for Anthropic models, Codex for OpenAI models, Grok Build for xAI models, and Devin CLI for open-weight models. For each model, we report the best score across reasoning-effort settings.

## [Appendix B: Formally Deriving the Cost Penalty#](https://cognition.ai/blog/swe-2#appendix-b)

In this appendix, we prove the claim from the main text: if the RL objective only depends on average cost and solve rate, the reward must be affine in cost and success. For simplicity, we allow \(S \in [0, 1]\)S∈[0,1]. The result also holds for binary success \(S \in \{0, 1\}\)S∈{0,1}, but we omit the more involved proof for this blog.

Let \(X=(C,S)\)X=(C,S) denote the cost and success of a rollout and let \(h(X)\)h(X) be its reward. Recall the assumptions we made in the section above. First, the average reward is a function of the average cost and solve rate. Equivalently, there is a fixed function \(f\)f such that

\[\mathbb{E}[h(X)]=f(\mathbb{E}[X]).\]E[h(X)]=f(E[X]).

Second, this identity holds for every distribution of \(X\)X supported on at most two points (in the main section above, we stated for simplicity the assumption that it holds for all distributions, but this is in fact **stronger** than is really needed!).

The second hypothesis is natural in our setting: we need to choose the reward **before** knowing which rollout distributions training will produce, and these distributions can vary across models, effort levels, and training steps. Thus, we seek a guarantee that holds for every distribution (but again, we only need the weaker assumption). We need the following simple fact.

**Jensen’s functional equation.** A function \(h:D\to\mathbb{R}\)h:D→R on a convex set \(D\subseteq\mathbb{R}^n\)D⊆Rn satisfies

\[h(tx+(1-t)y)=th(x)+(1-t)h(y), \quad \forall x,y\in D,\ t\in[0,1]\]h(tx+(1−t)y)=th(x)+(1−t)h(y),∀x,y∈D, t∈[0,1]

if and only if \(h(x) = c^\top x + b\)h(x)=c⊤x+b for some \(c \in \mathbb{R}^n\)c∈Rn and \(b \in \mathbb{R}\)b∈R.

For deterministic \(X=x\)X=x, the hypothesis says that \(f(x)=h(x)\)f(x)=h(x), so \(f=h\)f=h. Now taking \(X=x\)X=x with probability \(t\)t and \(X=y\)X=y with probability \(1-t\)1−t gives

\[th(x)+(1-t)h(y)=h(tx+(1-t)y).\]th(x)+(1−t)h(y)=h(tx+(1−t)y).

Thus \(h\)h satisfies Jensen’s functional equation and is affine: \(R=h(C,S)=\alpha+\beta S-\lambda C\)R=h(C,S)=α+βS−λC. Dropping the additive constant \(\alpha\)α and rescaling to set \(\beta=1\)β=1 leaves \(R=S-\lambda C\)R=S−λC as desired.

## [Appendix C: Optimal Baseline Derivation#](https://cognition.ai/blog/swe-2#appendix-c)

The score function \(z_i=\nabla_\theta\log\pi_\theta(y_i\mid x)\)zi​=∇θ​logπθ​(yi​∣x) has zero expectation, \(\mathbb E[z_i]=0\)E[zi​]=0. Thus the expected gradient \(g =\mathbb E[(R_i-b)z_i]=\mathbb E[R_i z_i]\)g=E[(Ri​−b)zi​]=E[Ri​zi​] is independent of \(b\)b. Therefore, minimizing the variance of the gradient estimator is equivalent to minimizing its second moment. For independent rollouts, the terms depending on \(b\)b reduce to

\[\mathbb E\left[(R_i-b)^2\|z_i\|^2\right].\]E[(Ri​−b)2∥zi​∥2].

Differentiating with respect to \(b\)b and setting the result to zero gives

\[0=\mathbb E\left[(R_i-b^\star)\|z_i\|^2\right],\]0=E[(Ri​−b⋆)∥zi​∥2],

and hence

\[\boxed{b^\star=\frac{\mathbb E[R_i\|z_i\|^2]}{\mathbb E[\|z_i\|^2]}}.\]b⋆=E[∥zi​∥2]E[Ri​∥zi​∥2]​​.

For all models, costs assume list pricing, including public discounts. To keep the cost axis readable, the FrontierCode 1.1 Main chart omits Fable 5.1 Max and the DeepSWE 1.1 chart omits Fable 5 Max. Neither point improves on the effort levels shown: Fable 5.1 Max scores 50.3% at $12.83 per task on FrontierCode 1.1 Main, below Fable 5.1 Medium (50.9% at $3.28), and Fable 5 Max scores 69.7% at $21.63 per task on DeepSWE 1.1, below Fable 5 xhigh (69.9% at $13.41).



![Figure](figures/f45f80a1532ca9b4ea3f9cee0f1938a6d45f88840388967c86908c01ee9c36e1.svg)

 

  * [About](https://cognition.com/team-spotlights)
  * [LinkedIn](https://www.linkedin.com/company/cognition-ai-labs)
  * [X [Twitter]](https://x.com/cognition)


  * [Website Terms of Use](https://cognition.com/legal/website-terms-of-use)
  * [Enterprise Terms of Service](https://cognition.com/legal/enterprise-terms-of-service)
  * [Platform Terms of Service](https://cognition.com/legal/platform-terms-of-service)
  * [Code of Conduct](https://cognition.com/legal/code-of-conduct)
  * [Service Level Agreement](https://cognition.com/legal/service-level-agreement)
  * [Data Processing Addendum](https://cognition.com/legal/data-processing-statement)
  * [Your Privacy Choices](https://cognition.com/privacy-choices)


  * [Privacy Policy](https://cognition.com/legal/privacy-policy)
  * [Acceptable Use Policy](https://cognition.com/legal/acceptable-use-policy)
  * [Report Vulnerability](https://cognition.com/report-vulnerability)
  * [Security](https://cognition.com/legal/security)
  * [Devin Security Supported Regions](https://cognition.com/legal/devin-security-supported-regions)


