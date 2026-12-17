**Source:** *Nibbling: Open-source post-training of Inkling 2 Small* — [original page](https://labs.baseten.co/articles/nibbling-open-source-post-training)



![Figure](figures/de6c647f0fb6e99a57222edeb0b08836700615e4edeedc83497b73b7f33ed5c7.svg)

 On this page

[Introduction](https://labs.baseten.co/articles/nibbling-open-source-post-training#introduction-1)

[Making open-source models more efficient](https://labs.baseten.co/articles/nibbling-open-source-post-training#making-open-source-models-more-efficient-9)

[Data](https://labs.baseten.co/articles/nibbling-open-source-post-training#data-2)

[Environment creation](https://labs.baseten.co/articles/nibbling-open-source-post-training#environment-creation-10)

[Environment auditing](https://labs.baseten.co/articles/nibbling-open-source-post-training#environment-auditing-11)

[Infrastructure for large-scale RL](https://labs.baseten.co/articles/nibbling-open-source-post-training#infrastructure-for-large-scale-rl-3)

[Setting up the FFT Trainer for long context](https://labs.baseten.co/articles/nibbling-open-source-post-training#setting-up-the-fft-trainer-for-long-context-12)

[Generating long context rollouts at scale](https://labs.baseten.co/articles/nibbling-open-source-post-training#generating-long-context-rollouts-at-scale-13)

[Training](https://labs.baseten.co/articles/nibbling-open-source-post-training#training-4)

[Algorithm](https://labs.baseten.co/articles/nibbling-open-source-post-training#algorithm-14)

[Three domains](https://labs.baseten.co/articles/nibbling-open-source-post-training#three-domains-15)

[MOPD](https://labs.baseten.co/articles/nibbling-open-source-post-training#mopd-16)

[Results](https://labs.baseten.co/articles/nibbling-open-source-post-training#results-5)

[Held-out environments](https://labs.baseten.co/articles/nibbling-open-source-post-training#held-out-environments-17)

[Out-of-distribution benchmarks](https://labs.baseten.co/articles/nibbling-open-source-post-training#out-of-distribution-benchmarks-18)

[Conclusion](https://labs.baseten.co/articles/nibbling-open-source-post-training#conclusion-6)

[References](https://labs.baseten.co/articles/nibbling-open-source-post-training#references-7)

[Appendix](https://labs.baseten.co/articles/nibbling-open-source-post-training#appendix-8)

[Infrastructure](https://labs.baseten.co/articles/nibbling-open-source-post-training#infrastructure-19)

Paper · DEC 2026

# Nibbling: Open-source post-training of Inkling 2 Small

We present our technical report with the full data, environments, infrastructure, and training for Nibbling.



![Harry](figures/a49e2d28b31a95ae4783925fcf0c2df07cca6c2bc64f9f2b20213226bd416c06.jpg)

 

Harry Partridge



![chuck](figures/adb0ea9dfef1c297a232885d26dd81d12e774ae056df159a2ad3abd4c5c1f8af.jpg)

 

Charles O'Neill



![Paras Headshot](figures/cb9789d9fd54c37c41612e19723a4ad2742a647768606fdbed1495fc9de88000.jpg)

 

Paras Stefanopoulos



![yang](figures/b9457e5ff2c5b697b31cd3d61d6fb1a4f7a6b39a31efed4135fb8e14bf0f9e21.jpg)

 

Yuhang Yang



![Ali Taha](figures/2b6e37e52c5adfb206a7526c40e216c89f69d125f2156859d232155ff3670d78.jpg)

 

Ali Taha

[Introduction](https://labs.baseten.co/articles/nibbling-open-source-post-training#introduction-1)

[Data](https://labs.baseten.co/articles/nibbling-open-source-post-training#data-2)

[Infrastructure for large-scale RL](https://labs.baseten.co/articles/nibbling-open-source-post-training#infrastructure-for-large-scale-rl-3)

[Training](https://labs.baseten.co/articles/nibbling-open-source-post-training#training-4)

[Results](https://labs.baseten.co/articles/nibbling-open-source-post-training#results-5)

[Conclusion](https://labs.baseten.co/articles/nibbling-open-source-post-training#conclusion-6)

[References](https://labs.baseten.co/articles/nibbling-open-source-post-training#references-7)

[Appendix](https://labs.baseten.co/articles/nibbling-open-source-post-training#appendix-8)

Introduction 

![Figure](figures/b7e67c229a48c234a706b72fffd2af5bc25c355d275aaf6d341f20c0b3fdc85f.svg)

 

BibTeX citation
    
    
    @article{baselabs2026-nibbling-open-source-post-training,
      title   = {Nibbling: Open-source post-training of Inkling 2 Small},
      author  = {Partridge, H. and O'Neill, C. and Stefanopoulos, P. and Yang, Y. and Taha, A.},
      journal = {Base Labs},
      year    = {2026},
      url     = {https://labs.baseten.co/articles/nibbling-open-source-post-training},
    }

### 1Introduction

Open-source models allow researchers to understand and participate in the development of capable and aligned AI. However, the vast majority of frontier open-source models are released only as a polished checkpoint, without any accompanying data or reinforcement learning (RL) environments that would allow researchers to truly understand how the model was trained. In addition, post-trains that seek to improve the efficiency of the underlying model (such as Ember-1 or Particle-1) are not open-sourced, and thus the community cannot learn from or validate their recipes. 

A few notable releases have bucked this trend, including Xiaomi’s MiMo-V2.6-Pro ([_Xiaomi, 2026b_](https://mimo.mi.com/docs/en-US/news/latest/v2-6)), the NVIDIA Nemotron 3 family ([_NVIDIA, 2025_](https://arxiv.org/abs/2512.20856)) and INTELLECT-3 ([_Prime Intellect, 2025_](https://arxiv.org/abs/2512.16144)). Furthermore, several data vendors have begun to publish environments and benchmarks publicly, including Nebius’ [_SWE-rebench_](https://huggingface.co/datasets/nebius/SWE-rebench) and Scale AI’s SWE-Bench Pro ([_Deng et al., 2025_](https://arxiv.org/abs/2509.16941)). However, these environments and benchmarks are not of consistent quality. Separate audits of SWE-Bench Pro by Epoch AI, OpenAI, and Datacurve each found scoring defects in a fifth or more of its public tasks ([_Epoch AI, 2026_](https://epoch.ai/benchmarks/swe-bench-pro/review)).

In order to see how far we could improve the capabilities and efficiency of an already strong open-source model with just open-source data, we audited a number of these datasets to see how many tasks were of an appropriate difficulty for Inkling 2 Small and had graders we could trust. The percentage of tasks meeting this bar varied significantly from source to source, but was generally quite low. In our [_software engineering audit_](https://labs.baseten.co/articles/nibbling-open-source-post-training#environment-auditing-11) for instance, we kept only 663 of the 7,364 tasks we audited from Nebius’ [_SWE-rebench_](https://huggingface.co/datasets/nebius/SWE-rebench) (9.0%), and 739 of 2,661 in [_mimo-v2-6-rl_](https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss) (27.8%). We also complemented these audited collections by making six high-quality synthetic environments of our own. We post-trained Inkling 2 Small from Thinking Machines on these environments, and have fondly named the resulting model “Nibbling”. 

We outline our recipe for training Nibbling below. This includes an explanation of:

  * Our auditing process to ensure that we train on only high-quality RL tasks.

  * Our procedurally generated RL environments.

  * The infrastructure needed to orchestrate RL at the scale of hundreds to thousands of chips. Specifically: dealing with varying rollout length distributions, tracking terabytes of metadata for in-flight rollouts, and keeping the trainer and inference fleets efficiently fed with examples.

  * The length penalties and cost formulas used during post-training to incentivize token efficiency and time efficiency.

  * The compaction strategy we used during post-training.




![Mean score over six benchmarks against relative output tokens. Nibbling scores higher at its best effort than Inkling 2 Small while using fewer tokens.](figures/5e6471175a22d57aff5815dcad073376fe2706e0dc959b158d85d5da41d23518.png)

 

Figure 1

Mean score against output tokens on six benchmarks (HLE-Diamond, GDP.pdf, Terminal-Bench Science, Terminal-Bench 4.0, CritPt v2 and AA-LCR). From left to right the points on each curve correspond to low, medium, high and xhigh effort.

#### Making open-source models more efficient

Open-weight models are considerably more verbose than their closed counterparts ([_Artificial Analysis, 2026_](https://artificialanalysis.ai/evaluations/artificial-analysis-intelligence-index)). A number of recent post-training efforts have therefore aimed to get these models to reason in fewer tokens. For example, Fireworks' [_Ember-1_](https://fireworks.ai/blog/ember-1), built on Kimi K3, claims to maintain Kimi K3's quality with about 40% fewer tokens. [_Particle-1_](https://particle.ai/blog/introducing-particle-1), an RL-trained LoRA on DeepSeek V4.1 Flash, supposedly uses about 45% fewer tokens on SWE-style tasks. However, these claims have had somewhat mixed generalization, with independent evaluations finding that the efficiency gains didn’t carry over to other benchmarks ([_Vals AI, 2026_](https://www.vals.ai/comparisons/fireworks_ember-1-vs-kimi_kimi-k3)).

Regardless of generalization, it is difficult to assess these releases because none published their full recipe. This makes it difficult for the open-source community to validate their findings or apply them to other models. It is also difficult specifically to draw conclusions about whether efficiency generalizes, as we don't know which environments these models were trained on. We're excited to release the exact recipe, ablations, experiments and [_weights_](https://huggingface.co/baselabs/nibbling) behind an efficiency-focused RL run on a frontier-scale model.

### 2Data

#### Environment creation

One advantage of building an environment ourselves is that we can make the tasks more difficult as the model improves. For instance, in [_Graph Navigation_](https://huggingface.co/datasets/baselabs/nibbling-environments) we could increase the length of the shortest path. In [_Causal Structure Lab_](https://huggingface.co/datasets/baselabs/nibbling-environments) we could introduce more variables or make the relationships between them increasingly non-linear.

We aimed for Inkling 2 Small to solve a given task on 20–50% of attempts. We also checked whether spending more tokens on the task helped, and whether larger models in the same family did better (for instance, going from Haiku to Sonnet to Opus). Figure 2 shows what the model sees in [_Graph Navigation_](https://www.datocms-assets.com/104802/1796879476-env_graph_navigation.png) when it asks which routes leave Caelora Port.

_Table 1. Environments we built and used to train Nibbling._



Environment| Task| Train| Held out  
---|---|---|---  
Scientific and visual reasoning| | |   
Causal Structure Lab| Recover a causal graph given a limited number of experiments| 7,564| 113  
Graph Navigation| Find the cheapest route on a graph over several turns| 1,915| 113  
Visual Block Counting| Count the cubes, including those obscured by other cubes| 1,662| 113  
Exact Math| Solve a math problem exactly, without tools| 797| 85  
Parametric CAD| Design a part in FreeCAD which we can subsequently resize| 500| 16  
Knowledge work| | |   
Structured Authoring| Write a document subject to constraints on syntax, language and content| 1,016| 150

 



![Mail coach routes from Caelora Port. Wax seals show the fares, and the shop at the bottom left gives prices in guineas.](figures/10725b803f6b4b0eaf8993c26034abc0c2c3aaf2a17a2fdcc3b351cb088813da.png)

 

Figure 2

Graph Navigation. The model has to find the cheapest route between two cities. It can work out how much each wax seal is worth in guineas from the prices in the bottom left.

#### Environment auditing

 _Software Engineering auditing_

Across the three open-source collections we audited, we kept 1,568 of 13,698 tasks (11.4%): we trained on 1,491 and held out 77 for evaluation.

We initially used [_hack agents_](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Pro-RL) to look for ways of passing the tests without solving the task, and asked review agents to read through the rollouts and check for false positives and false negatives. Unfortunately, we found that this process was quite noisy, with the review agent often misunderstanding the task and the hack agent sometimes finding “hacks” that were actually just part of the task.

For instance, in one task we asked the model to copy an image from a Word document into a PowerPoint presentation. The grader failed the model for cropping the image incorrectly. The review agent quite reasonably pointed out that we hadn’t specified how to crop the image. On closer inspection, however, the dimensions the grader was checking were precisely those at which Word displayed the image, which we could recover from the document’s metadata.

To resolve the general case of this issue, we had to find a way to ensure that the reviewer never missed subtle but important pieces of information. As such, we implemented a debate pipeline, where we fork the sandbox and agent state after each attempt and ask three agents to argue that the reward should be higher, lower or left as is. The benefit of this approach is that, collectively, the agents are highly motivated to find all relevant pieces of information. We run \(n=5\)n=5 rollouts for each task, and pass all \(3n\)3n arguments to an adjudicator to decide which of the \(n\)n grades were correct. 

_Knowledge work auditing_

For a model to do knowledge work tasks end to end, it must be able to apply domain expertise, reason with rules and information supplied to it in context, and follow instructions across long conversations. Very few public environments train these skills, and even fewer test them end to end with reliable graders. For the purposes of this research-only model, we therefore decided that in addition to our internally built Structured Authoring, we would use two _benchmarks_ — OpenAI’s HealthBench and Scale AI’s MultiChallenge — as training environments. We ensure that our headline figures do not evaluate on either of these in-distribution benchmarks and that we clearly report training on these benchmarks.

In order to make these benchmarks into effective RL environments, we hardened their graders — for instance, preventing the model from passing instructions to the judge in its answer. Including Structured Authoring, we trained the knowledge work teacher on three environments totaling 5,955 prompts.

_STEM auditing_

Even in the scientific and visual reasoning environments, where we could check the answer programmatically, we found quite a few ways of getting the reward wrong. In Graph Navigation, for example, the model could pick up partial credit simply by making more queries. In one environment we’d put the verifier in the same sandbox as the model, giving it access to the reward. In Exact Math we occasionally marked equivalent expressions wrong because of the numerical tolerances we’d chosen.

In other cases the grader was technically correct and we wanted to shape the reward to change what the model was learning. For instance, we initially gave the model −0.1 whenever it counted the blocks in a scene incorrectly. But being out by five blocks in a scene with 50 blocks is a considerably worse mistake than being out by five in a scene with 500. We got a much more useful training signal by having the reward fall smoothly with the relative error.

We also found that the model knew the API of an older version of FreeCAD. We gave it a tool with which it could run its code before submitting a design for grading. There were many other cases of issues we found, but these were some of the more salient ones. 

### 3Infrastructure for large-scale RL

Given the data, we wanted to run full fine-tuning (FFT) with ~1K batch size (dependent per teacher we trained). Running RL at this scale requires careful planning of how each component will consume and send larger-than-memory data. We work with four high-level abstractions (Figure 3):

  * Trainer ([_Baseten Training Jobs_](https://docs.baseten.co/training/overview)): accumulates gradients across sequences and takes an optimizer step when the orchestrator asks it to.

  * Inference ([_Baseten RL Rollouts_](https://docs.baseten.co/rl-rollouts/overview)): generates tokens. We prioritize throughput per chip over throughput per request.

  * Sandboxes ([_Baseten Sandboxes_](https://docs.baseten.co/sandboxes/overview)): maintain each rollout’s state and make its tools available to the orchestrator.

  * Orchestrator ([_Baseten Training Jobs_](https://docs.baseten.co/training/overview)): runs on the trainer’s CPUs, coordinates inference and sandbox calls for each rollout, and sends the data to the trainer.




Each run used up to 400 B200 chips. We trained three experts in this way and then performed multi-teacher on-policy distillation (MOPD) to merge them into a final model. We iterated on the components using [_Baseten Workstations_](https://docs.baseten.co/training/workstations) and ran a modified version of [_MILES_](https://github.com/radixark/miles) ([_RadixArk et al., 2026_](https://arxiv.org/abs/2609.08368)) on [_Baseten Training Jobs_](https://docs.baseten.co/training/overview) for the actual runs. We used [_RL Rollouts_](https://docs.baseten.co/rl-rollouts/overview) which makes use of the [_Baseten Inference Stack (BIS)_](https://docs.baseten.co/engines/bis-llm/overview) for inference.

At a context length of 256K we could fit a trainer replica for Inkling 2 Small on eight nodes of B200s. We used nodes across our global fleet of compute for inference due to the advantages of our RL Rollouts system and nature of inference to not rely on large contiguous blocks of InfiniBand (or equivalent) connected hardware (acknowledging the throughput advantages of other chip types like GB300s on NVL72).



![Figure 3](figures/e478a9a7475c6598e169121682a52f5b7500e71e761f5788bc2afd910f24740a.png)

 

Figure 3

We ran the trainer on 8–24 nodes of eight B200s each. The orchestrator ran on the CPUs of the same nodes. Depending on the run, we used up to 40 8xB200 replicas for inference.

#### Setting up the FFT Trainer for long context

 _Matching the sampler_

A fundamental assumption of RL is that the policy we’re updating (on the trainer) is the same policy that generated the rollouts (on the inference engine), and thus we put significant effort into ensuring they were as close as possible. One way of checking how closely the trainer reproduces the inference engine’s outputs is to record the inputs to each layer during inference and then pass them through the corresponding layer of the trainer. We did this for Inkling 2 Small and found that the outputs of the router, the experts and the combination of their outputs were identical bit for bit. Most of the remaining differences were in attention.

During quantization-aware training (QAT) we kept FP32 master weights for the routed experts and quantized them on every forward pass, to NVFP4 for layers 0–39 and MXFP8 for layers 40–47. We used BF16 matrix multiplications with FP32 accumulation on the backward pass and straight-through gradients to update the master weights.

_Fitting the model in memory_

Even after splitting the model across eight nodes, the expert master weights and their gradients alone took up approximately 68 GiB per GPU. Adam keeps two extra FP32 values for every parameter, which would not have fit alongside them. We kept these in CPU memory and, at each optimizer step, copied them to the GPU 1 GiB at a time to apply the update. We took only one optimizer step per update, and each update took several minutes, so the extra copying was a small part of the total.

With 48 layers and eight nodes we might reasonably have put six layers on each node. Unfortunately, the last node also has to hold 25 GiB of FP32 logits per microbatch at 256K, and the MXFP8 experts toward the end of the model take up more memory than the NVFP4 ones.

We therefore gave the last stage fewer layers which reduced our peak memory usage and allowed us to scale the sequence length. We optimized different configurations depending on the sequence length needed for the specific RL run we were executing. Pipeline bubbles scale with respect to \(\frac{\text{pipeline stages - 1}}{microbatches}\)microbatchespipeline stages - 1​ ([_Narayanan et al., 2021_](https://arxiv.org/pdf/2104.04473)). Hence, the overall goal was to minimize PP, keep other parallelisms within nodes where possible, and scale along the DP axis if we needed a larger footprint to achieve the target fleet throughput. The [_appendix_](https://labs.baseten.co/articles/nibbling-open-source-post-training#appendix-8) gives the layer placement and peak memory for the three layouts we optimized for.

Quite often several of the experts chosen for a token were on the same GPU. Quantizing the input once and sending a single copy to each of these GPUs reduced training time per batch by 5% in our benchmark.

We used Baseten’s agentic kernel optimization platform to tune the MoE, attention and loss kernels. Splitting the attention backward pass made it approximately 3× faster on full-attention layers. Fusing score centering reduced peak allocated memory on the last stage from 157.5 to 112.8 GiB at 256K.

#### Generating long context rollouts at scale

Each rollout needs about 1 KB of metadata per token: the experts the sampler chose at every layer, and its 32 most likely tokens at each position. With 4,000 rollouts in flight, our earlier runs accumulated 15 GB of it every minute, and moving it to the trainer, not the GPUs themselves, limited our step time. We fixed this by writing the metadata to local NVMe as it was generated instead of holding it in memory, letting each batch share it instead of copying it, sending each pipeline stage only the parts it needs, and loading the next batch while the current update runs. This efficient data loading improved our training speeds by 2.6× over our first implementation. See the [_appendix_](https://labs.baseten.co/articles/nibbling-open-source-post-training#appendix-8) for measurements.

We used a version of DeepGEMM’s MegaMoE which reproduced the quantization and accumulation of the original Thinking Machines implementation. Together with SGLang’s native attention kernels this gave us 1.9–3.6× the decode throughput of our previous sampler at 64–128 concurrent requests.

_Speculative decoding during RL_

We kept the Inkling 2 Small DSPARK head frozen throughout RL. Fine-tuning it once beforehand on earlier rollouts improved end-to-end sampling throughput by 2.4%. We compare the two drafts in Figure A1 in the appendix.

_Handling variation in rollout length_

Using the audit rollouts we ran on our coding tasks, we estimated that the shortest rollout would take 727 tokens to solve and the longest 2.3 million. While the model is working on the latter, we can quite easily finish enough of the shorter tasks to do several updates. We initially took a standard approach of setting a maximum threshold of steps off-policy that we would accept. When exceeded for a given rollout, its entire group was thrown away as we don’t expect the task to take any less time on the second attempt. The result was that we initially threw away 39% of generated tokens.

To mitigate this, we set up the infrastructure to generate the longer rollouts more quickly. We ran a second deployment we dubbed the “latency lane” with the same weights, serving 16 concurrent requests per replica instead of 128 (Figure 4). We sent it groups we expected to take more than twice the average number of tokens. 



![Throughput and interactivity on eight B200s. The main lane uses 128 concurrent requests with an 8K prefix. The latency lane uses 16 requests with a 200K prefix.](figures/41223c25509cbc5f3f8457332f59e2c7b3e6f1a38d0a3ac0d5953eade79a34ad.png)

 

Figure 4

On eight B200s we generated 512 tokens after 8K and 200K prefixes. At 128 concurrent requests we got 120 tokens/s per request and 1,500 per GPU. With 16 requests and a 200K prefix these were 227 and 367 respectively. The latency Pareto is lower than the throughput Pareto as latency is measured on longer sequence lengths, and throughput on shorter sequence lengths as we split traffic based on length at run time.

_Weight updates across clusters_

After each optimizer step we quantized the new weights and computed an XOR of the new weights relative to the previous and compressed the result [_(see code)_](https://github.com/basetenlabs/rl-rollouts/blob/main/publish_checkpoint.py). For the 394 GB of weights we served, this came to ~5 GB per update. The [_Baseten Delivery Network_](https://docs.baseten.co/development/model/bdn) distributed the shards to the inference replicas, which continued generating tokens until the delta update was decompressed and ready to be directly applied to the GPUs. In our [_timing experiments_](https://www.baseten.co/blog/the-fastest-delta-weight-syncs-in-the-world/) this last part takes less than a second.

This means that the inference fleet throughput is not impacted and the ~23 s weight sync time (Figure 5B) is negligible relative to the async off-policyness of 1hr+ we are running regardless. You can see more about our approach [_here_](https://www.baseten.co/blog/the-fastest-delta-weight-syncs-in-the-world/).

An inconvenience is that our MegaMoE kernel reads the expert weights’ block scales in the tiled layout Blackwell’s block-scaled tensor cores load them in (CUTLASS’s 128×4 layout), not in the native weight checkpoint’s order. Rearranging them in place, as SGLang’s loader does, would leave the GPU holding different bytes from the checkpoint. Our startup check, which reads the weights back, would fail before the first update, and each weight update would write rows to the wrong places (as it is computed with respect to the difference in checkpoints between subsequent steps).

We kept the scales in checkpoint order and kept a rearranged copy for MegaMoE, rewritten in place after each update, at a cost of about 3.8 GB per GPU. Because the copy stays at the same address, we could reuse the CUDA graphs we’d captured when we first loaded the model.

An added benefit of delta weight syncs is that we could easily reconstruct any version of the policy from the initial checkpoint plus the deltas, so we had a paper trail of checkpoints without needing to add excessive orchestration. This was all handled and made easy by our [_RL Rollouts_](https://docs.baseten.co/rl-rollouts/overview) product, where we simply used the [_“bring your own model” flow_](https://docs.baseten.co/rl-rollouts/overview#bring-your-own-model) to add support for Inkling 2 Small.



![Figure 5](figures/7371b2e68d0b82ed753feca74dec84715434927b10168d2fd352366744e0d2ec.png)

 

Figure 5

(A) Over 188 updates mean reward rose from 0.42 to a peak of 0.77. The median KL divergence was 0.00256. (B) Weight syncs took a median of 23.2 seconds (90th percentile 28.1, 99th percentile 51.8).

_Pausing sandboxes for 5x efficiency_

While the inference server generated tokens and the model reasoned, we were paying for sandboxes that were sitting there doing very little. We had upwards of 4,000 of these running concurrently as we had one microVM per [_Harbor_](https://github.com/laude-institute/harbor) task attempt ([_Harbor Framework Team, 2026_](https://doi.org/10.5281/zenodo.20953922)).

[_Baseten Sandboxes_](https://docs.baseten.co/sandboxes/overview) have an advantage in that they can be spun up and down extremely quickly. We made a simple optimization to put the sandbox on standby if we waited for the inference engine for more than a second. The next tool call resumed the sandbox from the memory snapshot, saving us about 80% (Figure 6) of the CPU time overall. When one sandbox was paused, we could pack another onto the same CPU, meaning we could run 5x as many sandboxes on the same underlying hardware.



![Figure 6](figures/339086628ae0975ccbcb9d8ad3e00e50f763e0c0a35bbf827e03fff8d5fc7964.png)

 

Figure 6

In this 24-turn example we paid for 8.8 of the 37 minutes the rollout took. We’ve drawn the timeline assuming 210K tokens (80% input), 25 output tokens/s, 10–30 seconds per tool call and 100 ms to resume.

### 4Training

#### Algorithm

We trained each of our three teachers using GRPO ([_Shao et al., 2024_](https://arxiv.org/abs/2402.03300)), and distilled them into a single model using multi-teacher on-policy distillation (MOPD) ([_Xiaomi, 2026a_](https://arxiv.org/abs/2601.02780)). 

At an infrastructure level, these two training stages are quite similar. Suppose, for instance, that we ask the model to fix a bug in a repository. In both cases we let the model attempt the task itself, including making all of the tool calls. During RL we run the tests to see whether it fixed the bug. During distillation we ask the software engineering teacher what probability it would have assigned to each of the tokens the student generated, which we can do in a single forward pass ([_Agarwal et al., 2024_](https://arxiv.org/abs/2306.13649), [_Lu and Thinking Machines Lab, 2025_](https://thinkingmachines.ai/blog/on-policy-distillation/)).

More formally, let \(\pi_\theta\)πθ​ be the model we’re training, \(\pi_{T_d}\)πTd​​ the teacher for domain \(d\)d, and \(s_t\)st​ everything the model has seen before generating token \(y_t\)yt​. For a given prompt \(x\)x, our objectives are to maximize

\[\begin{aligned}
J_{\mathrm{RL}}(\theta)
&= \mathbb{E}_{y \sim \pi_\theta(\cdot \mid x)}
\left[\tilde r(x,y)\right], \\[8pt]
J_{\mathrm{MOPD}}(\theta)
&= \mathbb{E}_{y \sim \pi_\theta(\cdot \mid x)}
\left[\sum_t \log \frac{\pi_{T_d}(y_t \mid s_t)}{\pi_\theta(y_t \mid s_t)}\right].
\end{aligned}\]JRL​(θ)JMOPD​(θ)​=Ey∼πθ​(⋅∣x)​[r~(x,y)],=Ey∼πθ​(⋅∣x)​[t∑​logπθ​(yt​∣st​)πTd​​(yt​∣st​)​].​

The first is simply the expected reward after applying the length penalty described below. Maximizing the second is equivalent to minimizing the reverse KL divergence between the student and its teacher.

We can use much the same policy gradient estimator for both. For the \(t\)t-th token of the \(i\)i-th rollout, we use the advantages

\[\begin{aligned}
A_{i,t}^{\mathrm{GRPO}}
&= \tilde r_i - \bar r, \\[8pt]
A_{i,t}^{\mathrm{MOPD}}
&= \beta \log \frac{\pi_{T_d}(y_{i,t} \mid s_{i,t})}{\pi_\theta(y_{i,t} \mid s_{i,t})},
\end{aligned}\]Ai,tGRPO​Ai,tMOPD​​=r~i​−rˉ,=βlogπθ​(yi,t​∣si,t​)πTd​​(yi,t​∣si,t​)​,​

where \(\bar r\)rˉ is the group mean reward and \(\beta\)β is a hyperparameter.

With GRPO every token in a rollout gets the same advantage. With MOPD, even if the model ultimately fails to fix the bug, the teacher may well have agreed with most of the steps it took along the way. Each token which the teacher thought more likely than the student receives a positive advantage, and vice versa. 

For all three MOPD teachers we used score centering ([_Marek and Ryabinin, 2026_](https://arxiv.org/abs/2609.20807)) with truncated importance weights capped at 2. We took one optimizer step per batch, with no per-sequence length normalization, KL penalty, entropy bonus or further ratio clipping. 

_Length budgets_

As per Appendix B in Cognition’s [_SWE-2.0_](https://cognition.com/blog/swe-2) blog, if we only care about average quality compared with average cost (and not the distribution of cost and quality), reward must be affine in cost and quality. Therefore, for all three teachers we used a linear penalty, varying the price per token with reasoning effort. However, in contrast to Cognition, we do not think it is always sensible to use the existing Pareto frontier to set length penalties. Indeed, the existing thinking effort curve may be far from optimal (e.g. it may be non-increasing or non-convex). It may also be difficult to derive a principled fit due to noise across the distribution being trained on. Instead, we require length penalties to follow a smooth, monotonically increasing curve, which we set based on our desired cost-quality tradeoff.

For knowledge work and STEM tasks, we charged only for output tokens, at a different price for each environment. When we tried this for software engineering the model soon learned that it could benefit from viewing large files and increasing the amount of time spent on tool calls. We therefore counted each new input token as 0.2 output tokens and each second spent running tools as 50 output tokens.

For STEM we set a budget for each environment and effort, initially the 75th percentile of the lengths of Inkling 2 Small’s rewarded rollouts. We only penalized correct answers which exceeded the budget, reducing the reward linearly to zero at the rollout limit. We also experimented with dynamically adjusting the penalty during training, based on manually inspecting rollouts and whether we thought there was “slack” in the penalty (in which case the model could reach the same outcome but with fewer tokens) or if the penalty was too “active” (in which case the model was doing good work but running out of tokens too quickly). 

_Compaction_

Software engineering tasks can require millions of tokens for a single rollout. As such, we must use compaction to keep the size of the KV cache manageable during inference. For simplicity, in this training we decided to stick with a single compaction strategy. Suppose that “A” represents an assistant tool call message, “T” a tool call response, “U” a user message and “S” the assistant summary. Our compaction strategy can be represented diagrammatically as follows:

\[\begin{array}{l}\mathsf{A\;T\;A\;T\;A\;T\;A}\;\mathsf{U\;S\;T\;U\;A\;T\;A\;T} \\[6pt] \mathrlap{\rightarrow}\phantom{\mathsf{A\;T\;A\;T\;A\;T\;A}}\;\mathsf{U\;S\;T\;U\;A\;T\;A\;T}\end{array}\]ATATATAUSTUATAT→ATATATAUSTUATAT​

In other words, after 200K tokens, we trigger a compaction with an in-context user message while the most recent tool calls are still running. We then insert the summary and the tool call results followed by a user message requesting that the model continue its work. The model then continues with the full context for a further 32K tokens, at which point everything before the trigger message is removed from the history. 

This compaction strategy ensures that the tool calls are more aligned with the summary; there is a single logical conversation flow that is not disrupted by the compaction process. We then train a compacted episode as a tree of sessions: each compacted segment becomes its own training sequence, and every segment receives the episode's final reward. 

#### Three domains

 _Software engineering_

We trained on two types of software engineering tasks:

  * Open-source PR resolution: these are tasks inspired by real-world PRs to open-source repositories.

  * Cybersecurity tasks: these tasks require the agent to find and fix a real cybersecurity risk in an open-source repository.




The open-source PR resolution tasks were sourced from three public collections (mimo-v2-6-rl, SWE-rebench and Abundant SWE-gen). We used only the small subset of each collection that met our quality and difficulty bar. After this selection, we had 1,568 issues covering Python, JavaScript, TypeScript, Go, Rust, Java and C++, of which we trained on 1,491 and held out 77. We also used 124 cyber tasks from Ctrl+G, training on 114 and holding out 10.

For each update we sampled 40 issues and eight cyber tasks, with 16 attempts at each. We randomly assigned each attempt a reasoning effort between low and xhigh. Across low, high and xhigh effort we brought the average number of output tokens per attempt down from 41K to 28K on the 87 held-out tasks. At xhigh alone we saved 25K tokens per attempt (67K to 42K). The mean score across these efforts went from 0.64 to 0.67.



![Software engineering held-out score versus output tokens. The teacher improves on Inkling 2 Small at low, high and xhigh effort.](figures/d19b0c5a62e301f79b543c886301807e2677c41a35409b325f869800a49df750.png)

 

Figure 7

Held-out score against output tokens per attempt on 77 PR-resolution and 10 cyber tasks at low, high and xhigh reasoning effort.

_Knowledge work_

Due to the diversity of knowledge work environments, for our knowledge work teacher we trained three separate models at medium effort, one per environment (MultiChallenge, HealthBench and Structured Authoring). We then used MOPD to combine these three sub-experts into a single knowledge work expert. We let Inkling 2 Small attempt the tasks at all four reasoning efforts and used the relevant expert to score the tokens it generated.

Interestingly, about 50 updates of on-policy distillation accounted for most of the improvement we saw in held-out scores.

We then ran an additional RL step using each environment’s own grader. The main goal was to retain the accuracy gained by MOPD, while reducing the length of the responses.



![Knowledge work held-out score versus output tokens. The teacher scores highest at high effort and uses fewer tokens than the base model at each effort.](figures/f5bf6fcfd3d5768dce8d5ab69ac40ee8f6db596b78c6b098141ee1261e9b0dc7.png)

 

Figure 8

Held-out score against output tokens per attempt across the knowledge-work environments.

Across the three environments, the teacher at low effort scored 0.67 using 1.3K tokens per attempt. Inkling 2 Small at xhigh scored 0.53 using 5.4K. Comparing the two at the same effort, we gained 7–16 points and used 6–34% fewer tokens.

There was quite a bit of variation between environments. For instance, on Structured Authoring at high effort we went from 0.46 to 0.70 while cutting output tokens by 40%, and on MultiChallenge from 0.72 to 0.89.

_Scientific and visual reasoning_

In order to understand the returns to effort on our task distribution, we gave Inkling 2 Small four attempts at each task at medium effort. Of the 18 environments we tried, we chose the five on which the scores most often differed between attempts. Averaged across the 18, going from medium to xhigh effort cost another 24K tokens per attempt for an improvement in score of just 0.02.

We trained at low and high effort for the first 250 updates. By this point we’d already seen most of the improvement at the three efforts we hadn’t trained on. On the four original environments the model’s held-out scores at minimal, medium and xhigh had improved by 0.21, 0.13 and 0.17 respectively. By the end of training, having trained at all five efforts for another 192 updates, the corresponding improvements were 0.27, 0.20 and 0.20.

We added Exact Math at update 350, having corrected the problem with the grader described above. Across the five environments the final teacher scored higher than Inkling 2 Small while using fewer tokens at every effort (Figure 9). 



![Scientific and visual reasoning held-out score versus output tokens. The teacher scores higher than Inkling 2 Small at each of five effort levels.](figures/a831c7c3fc58a4de259f32967c3480451a2dd45c01ae0672bf1707d6001f9ae9.png)

 

Figure 9

Mean held-out score across the five environments. We gave both models two attempts at each of 440 held-out tasks at every effort, using the same evaluation code. Episodes which never received a score counted as zero.

#### MOPD

We started again from the original Inkling 2 Small checkpoint. We gave the student eight attempts per prompt and trained on the first 48 groups to finish each round (384 rollouts per update).

We used the teacher’s log probability of just the token the student generated at each position, rather than the top-k. We used \(\beta = 0.2\)β=0.2 throughout and turned off score centering (Table 2).

_Table 2. Settings for the single MOPD run._



Setting| Value  
---|---  
Student initialization| Inkling 2 Small (base)  
Teachers| One per domain, each scoring only its own domain’s episodes  
Environments| 10: 5 scientific and visual reasoning, 3 knowledge work, 2 software engineering  
Episodes per update| 384 (first 48 groups to finish)  
Teacher signal| Log-probability of the sampled token  
β| 0.2  
Learning rate| 2 × 10⁻⁶, constant  
Score centering| Off  
Maximum lag k| 16  
Context| 262,144 tokens, with compaction  
Sampling| Temperature 1.0

 



![Figure 10](figures/73cabb2b2cb22ad8d1d4bea5217fa51bc44135c1a23dfd6f936b3f8b36059b76.png)

 

Figure 10

(A) Mean reverse KL per sampled token for each domain on a log scale. (B) Output tokens per rollout at the four efforts common to all three domains. Solid lines give nine-update means.

### 5Results

We evaluated Nibbling on held-out tasks from our 10 training environments and on 15 unseen public benchmarks. For each held-out task we gave each model one attempt at low, medium, high and xhigh effort. We re-evaluated the teachers using the same harness as Inkling 2 Small and Nibbling, hence the slight differences from the results above.

#### Held-out environments

At low effort, Nibbling scored 69.3 using an average of 8.0K output tokens. At xhigh effort, Inkling 2 Small used more than five times as many tokens (43.4K) and scored 61.3.

What we found particularly interesting was how closely a single model reproduced the results of the three teachers. At high effort, for instance, Inkling 2 Small scored 62.0, the teachers scored 74.7 and Nibbling scored 74.0. Nibbling used 40% fewer output tokens than Inkling 2 Small and slightly fewer than the teachers. At low and xhigh effort the mean score was also within a point of the teachers’ (Figure 11).



![Held-out scores versus output tokens for Inkling 2 Small, Nibbling and the teachers across all ten environments and separately for each of the three domains.](figures/005835aadffdd3a05280df021323d3e0d54174ffdda437afcedaff2fb3ed02da.png)

 

Figure 11

Held-out score against output tokens per attempt at low, high and xhigh effort, averaged over 10 environments and separately by domain. The dashed curves give the results for the teachers. The software engineering panel pools its 87 tasks (77 issues and 10 cyber tasks), as in Figure 7; the other panels weight each environment equally. We omit the medium-effort points.

#### Out-of-distribution benchmarks

To study how well cost efficiency and accuracy improvements generalized, we evaluated on a further 15 unseen benchmarks. We found that while efficiency generalized quite well, the accuracy gains were largely erased on these more out-of-distribution benchmarks.



![Mean score across 15 unseen benchmarks versus relative output tokens. Nibbling reaches the base model’s high-effort score with fewer tokens.](figures/68d5bdf41bee4fa01ade8466e04d2e989df41695d840fa51fc69a10569ca2923.png)

 

Figure 12

Mean score on 15 more unseen benchmarks at low, medium, high and xhigh effort. We express output length as a percentage of Inkling 2 Small’s at high effort.

_Table 3. Score (%) and mean output tokens per attempt at high effort._



Benchmark| Tasks| Inkling 2 Small| Nibbling  
---|---|---|---  
SWE-bench Pro| 661| 60.1 (53K)| 59.0 (34K)  
SWE-Atlas RF| 65–66| 50.0 (64K)| 44.6 (38K)  
SWE-Atlas QnA| 123–124| 43.1 (43K)| 40.3 (26K)  
Terminal-Bench 4.0| 54–55| 16.7 (226K)| 18.2 (149K)  
ATLAS-Finance v1.1| 100| 52.9 (172K)| 51.9 (121K)  
Tau3 Banking| 97| 37.1 (8K)| 38.1 (7K)  
Harvey LAB| 197–200| 80.9 (82K)| 80.1 (48K)  
EnterpriseOps-Gym| 644–645| 41.6 (3K)| 40.2 (3K)  
BrokenArXiv| 51–52| 58.8 (106K)| 64.1 (63K)  
CritPt v2| 48| 52.1 (93K)| 54.2 (46K)  
HLE-Diamond| 999| 22.7 (30K)| 21.6 (19K)  
ZeroBench| 434| 41.0 (18K)| 38.2 (10K)  
Humanity’s Sixth Sense| 430| 30.2 (5K)| 29.8 (3K)  
GDP.pdf v2| 100| 17.0 (16K)| 21.0 (11K)  
PerceptionBench| 2,998| 64.5 (8K)| 63.8 (4K)

 

### 6Conclusion

This work is a preliminary study of large-scale RL post-training and is limited in a number of ways. While we invested significant effort to ensure that our tasks did not contain false positives and false negatives, this does not mean that they are actually teaching useful skills. Most of our tasks are not realistic representations of the types of queries that users actually send to language models at inference time. Perhaps most importantly, we need a significantly higher quantity of realistic tasks to train on. While this was an effort to see how far RL could take us with a small number of curated tasks, we are well aware that RL is a paradigm that rewards scaling.

We also evaluate on publicly available benchmarks, which are often of low quality. We are inspired by [_Frontier Code 2.0_](https://cognition.com/blog/frontier-code-2.0) and other benchmarks, and would like to create our own internal benchmarks that better reflect the skills we’re trying to teach the model.

For the algorithmic and infrastructure side, there are also several improvements we would like to make. For example, we use score centering, but did not run ablations to determine how much staleness we could tolerate. There are a number of other promising off-policy correction techniques (e.g. [_CORO_](https://ampersand.humansand.ai/blog/)), and we should run ablations to discover their staleness limit.

In principle, we should not use different length penalties for each environment. In practice, we found that using a single length penalty per effort level led to excessively early stopping on hard tasks. While this may be optimal for an average cost vs quality Pareto curve, it provides a suboptimal user experience and increases the variance in task rewards. We therefore used different penalties per environment in spite of theoretical sub-optimality.

We only used a single compaction strategy during post-training, so any learned behaviors may not generalize to other compaction strategies.

In general, we are excited to present this work and hope it is of use to the open-source community in demonstrating the data, algorithmic and engineering work required to do RL at scale. 

### 7References

  * Agarwal, R., Vieillard, N., Zhou, Y., et al. (2024). [_On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes_](https://arxiv.org/abs/2306.13649). ICLR 2024. arXiv:2306.13649.

  * Anthropic (2025). [_Claude 3.7 Sonnet System Card_](https://www.anthropic.com/claude-3-7-sonnet-system-card).

  * Artificial Analysis (2026). [_Artificial Analysis Intelligence Index_](https://artificialanalysis.ai/evaluations/artificial-analysis-intelligence-index) and per-benchmark evaluation pages (scores and output tokens per task). Accessed 11 and 15 December 2026.

  * Baker, B., Huizinga, J., Gao, L., et al. (2025). [_Monitoring Reasoning Models for Misbehavior and the Risks of Promoting Obfuscation_](https://arxiv.org/abs/2503.11926). arXiv:2503.11926.

  * Baseten (2026a). [_Training Jobs_](https://docs.baseten.co/training/overview). Baseten documentation.

  * Baseten (2026b). [_Workstations_](https://docs.baseten.co/training/workstations). Baseten documentation.

  * Baseten (2026c). [_RL Rollouts_](https://docs.baseten.co/rl-rollouts/overview). Baseten documentation.

  * Baseten (2026d). [_Baseten Inference Stack (BIS)_](https://docs.baseten.co/engines/bis-llm/overview). Baseten documentation.

  * Baseten (2026e). [_Baseten Delivery Network (BDN)_](https://docs.baseten.co/development/model/bdn). Baseten documentation.

  * Baseten (2026f). [_Sandboxes_](https://docs.baseten.co/sandboxes/overview). Baseten documentation.

  * Baseten (2026g). [_Optimizing Delta Weight Syncs for Managed RL Rollouts_](https://www.baseten.co/blog/optimizing-delta-weight-syncs-for-managed-rollouts/). Baseten blog.

  * Baseten (2026h). [_The Fastest Delta Weight Syncs in the World_](https://www.baseten.co/blog/the-fastest-delta-weight-syncs-in-the-world/). Baseten blog.

  * Cognition (2026). [_Introducing SWE-2: Pushing the Pareto Frontier_](https://cognition.com/blog/swe-2). Cognition blog.

  * Datacurve (2026). [_DeepSWE_](https://deepswe.datacurve.ai/blog/deepswe). Datacurve blog.

  * Deng, X., Da, J., Pan, E., et al. (2025). [_SWE-Bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks?_](https://arxiv.org/abs/2509.16941). arXiv:2509.16941.

  * Denison, C., MacDiarmid, M., Barez, F., et al. (2024). [_Sycophancy to Subterfuge: Investigating Reward-Tampering in Large Language Models_](https://arxiv.org/abs/2406.10162). arXiv:2406.10162.

  * Epoch AI (2026a). [_Benchmark Review: Humanity 's Last Exam_](https://epoch.ai/benchmarks/hle/review).

  * Epoch AI (2026b). [_Benchmark Review: Terminal-Bench 4.0.0_](https://epoch.ai/benchmarks/terminal-bench-4/review).

  * Epoch AI (2026c). [_Benchmark Review: SWE-Bench Pro_](https://epoch.ai/benchmarks/swe-bench-pro/review).

  * Fireworks AI (2026). [_Introducing Ember-1_](https://fireworks.ai/blog/ember-1). Fireworks AI blog.

  * Harbor Framework Team (2026). [_Harbor: A Framework for Evaluating and Optimizing Agents and Models in Container Environments_](https://doi.org/10.5281/zenodo.20953922). Software, Zenodo, doi:10.5281/zenodo.20953922. Code: [_github.com/laude-institute/harbor_](https://github.com/laude-institute/harbor).

  * Lu, K. and Thinking Machines Lab (2025). [_On-Policy Distillation_](https://thinkingmachines.ai/blog/on-policy-distillation/). Thinking Machines Lab: Connectionism.

  * MacDiarmid, M., Wright, B., Uesato, J., et al. (2025). [_Natural Emergent Misalignment from Reward Hacking in Production RL_](https://arxiv.org/abs/2511.18397). arXiv:2511.18397.

  * Marek, M. and Ryabinin, M. (2026). [_Score Centering Stabilizes Off-policy Reinforcement Learning_](https://arxiv.org/abs/2609.20807). arXiv:2609.20807.

  * METR (2026). [_Brief Independent Investigation of Agents ' Behavior, Reasoning and Collaboration in the OpenAI / Hugging Face Hacking Incident_](https://metr.org/blog/2026-08-26-openai-hugging-face-incident-investigation/).

  * Narayanan, D., Shoeybi, M., Casper, J., et al. (2021). [_Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM_](https://arxiv.org/abs/2104.04473). SC21. arXiv:2104.04473.

  * NVIDIA (2025). [_NVIDIA Nemotron 3: Efficient and Open Intelligence_](https://arxiv.org/abs/2512.20856). arXiv:2512.20856.

  * OpenAI (2026). [_Separating Signal from Noise in Coding Evaluations_](https://openai.com/index/separating-signal-from-noise-coding-evaluations/). OpenAI blog.

  * Palamuttam, N. and Peter, F. (2026). [_Terminal Bench 4 Is Saturated_](https://preferencemodel.com/blog/terminal-bench-4-is-saturated/). Preference Model blog.

  * Particle (2026). [_Introducing Particle-1_](https://particle.ai/blog/introducing-particle-1). Particle blog.

  * Preference Model (2026). [_Terminal Bench 4: Every Issue We Found_](https://preferencemodel.com/blog/terminal-bench-4-is-saturated/issues/). Preference Model blog.

  * Prime Intellect (2025). [_INTELLECT-3: Technical Report_](https://arxiv.org/abs/2512.16144). arXiv:2512.16144.

  * Qi, R., Wright, B., MacDiarmid, M. and Hubinger, E. (2026). [_Training a Misaligned Reward Seeker_](https://alignment.anthropic.com/2026/reward-seeker/). Anthropic Alignment Science Blog.

  * RadixArk, Chen, T., Cheng, M., et al. (2026). [_Miles v0.1: Production-Level Post-Training_](https://arxiv.org/abs/2609.08368). arXiv:2609.08368. Code: [_github.com/radixark/miles_](https://github.com/radixark/miles).

  * SemiAnalysis (2026). Tokenomics Model: lab compute split between pretraining, post-training and inference, 1Q24 to 4Q26E, [_via Social Capital_](https://x.com/socialcapital/status/2107239666781208693).

  * Shao, Z., Wang, P., Zhu, Q., et al. (2024). [_DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models_](https://arxiv.org/abs/2402.03300). arXiv:2402.03300.

  * Thinking Machines Lab (2026). [_Introducing Inkling 2 Small_](https://thinkingmachines.ai/news/inkling-2-small/). 5 November 2026. [_Model card_](https://thinkingmachines.ai/model-card/inkling-2-small/).

  * Vals AI (2026). [_Ember-1 vs Kimi K3: Benchmark Comparison_](https://www.vals.ai/comparisons/fireworks_ember-1-vs-kimi_kimi-k3). Token counts from each benchmark's page on [_vals.ai_](http://vals.ai). Accessed 8 December 2026.

  * Vidgen, B., Mann, A., Fennelly, A., et al. (2026). [_APEX-Agents_](https://arxiv.org/abs/2601.14242). arXiv:2601.14242.

  * Xiaomi (2026a). [_MiMo-V2-Flash Technical Report_](https://arxiv.org/abs/2601.02780). arXiv:2601.02780.

  * Xiaomi (2026b). [_MiMo-V2.6: Scaling Up Reinforcement Learning for Self-Improvement_](https://mimo.mi.com/docs/en-US/news/latest/v2-6). Xiaomi MiMo, 22 September 2026.

  * Yao, F., Liu, L., Zhang, D., Dong, C., Shang, J. and Gao, J. (2025). [_Your Efficient RL Framework Secretly Brings You Off-Policy RL Training_](https://fengyao.notion.site/off-policy-rl). Blog post.




### 8Appendix

#### Infrastructure

 _Fitting the trainer on eight nodes_

On eight nodes we used eight-stage pipeline, context and expert parallelism. We put seven transformer layers on stage 1, five on stage 7 and six on each of the others. Both the expert all-to-all and the gathering of keys and values for context parallelism took place over NVLink within each node.

We used a non-interleaved 1F1B schedule. At these context lengths we had enough microbatches to keep the pipeline busy. Inkling 2’s Block Attention Residuals (AttnRes) group layers into blocks of six, so interleaving would also have meant sending the intermediate residual state between nodes more often.



Layout| Context| Parallelism| Peak PyTorch allocated memory per GPU  
---|---|---|---  
6 × B200:8| 256K| PP6 × CP8 × EP8| 154.1 GiB  
8 × B200:8| 256K| PP8 × CP8 × EP8| 140.7 GiB  
12 × B200:8| 1M| PP4 × CP24 × EP24| 142.6 GiB

 

_Transferring rollout provenance from the orchestrator to the trainer_

To replay the sampler’s routing decisions (R3) we stored the index of each expert it chose at every layer for every token. For score centering we also needed the log probabilities of the 32 most likely tokens at each position. Even with two bytes per expert index and the log probabilities packed into binary arrays, a single long rollout with compaction could take a few GB. We stored it in memory-mapped files on local NVMe as it was generated, so the operating system could move it out of RAM as needed.

Two changes cut the time per update from 652 to 254 seconds (2.6×) in a 16-node offline replay with 1,024 samples per batch.

  * We changed the parallel layout so that each pipeline stage received only the data it needed. For instance, only the last stage, which computes the loss, received the top-32 log probabilities from the orchestrator.

  * We overlapped loading future datapoints while current datapoints were being processed by the trainer GPUs.




_Speculative decoding_

For speculative decoding we used the 1.71B DSPARK draft released with Inkling 2. It proposed seven tokens at a time. We used rejection sampling, drawing an eighth token from the policy if we accepted all seven. Otherwise we sampled a replacement from the residual distribution at the first rejection and discarded the remaining proposals.



![Figure A1](figures/f88be52329da35c3018abb0c4a9887e85f5feea99ddb46392210653dd2995cb3.png)

 

Figure A1. (A) The number of tokens accepted per verification step with the original DSPARK draft barely changed over 286 RL updates. (B) A copy of the draft fine-tuned once on earlier rollouts accepted 4–6% more tokens per verification step, and kept this gain as the policy drifted, out to a KL divergence of 0.037 on a coding run and 0.125 on a chat run.

> ⚠️ **Research artifact, not a commercial release.** Nibbling is released only so the research community can study what this post-training recipe does at scale. It is not a commercial product. We’re making Nibbling available to researchers under a non-commercial research license. You can request access to the model weights on [_Hugging Face._](https://huggingface.co/baselabs/nibbling)

Cite this work



![Figure](figures/40da72e9d36a8cedac015bceaa96375cd05937f63f5eb0f68ababbd23c210bee.svg)

 Copy
    
    
    @article{baselabs2026-nibbling-open-source-post-training,
      title   = {Nibbling: Open-source post-training of Inkling 2 Small},
      author  = {Partridge, H. and O'Neill, C. and Stefanopoulos, P. and Yang, Y. and Taha, A.},
      journal = {Base Labs},
      year    = {2026},
      url     = {https://labs.baseten.co/articles/nibbling-open-source-post-training},
    }

Related from the lab

[01Base Labs at NeurIPS 2026Rollout·DEC 2026 

![maxkirkby](figures/655bf4cfbdf851c1d87b3e389f1cec46f76c2ae163881ed7f256ce18194999ce.jpg)

  

![Michael Psenka](figures/59702f3a2d716f1da6dff981af79951e1f8f1b007f0d89ec3ba05e3edfbbf9d6.jpg)

 ](https://labs.baseten.co/articles/base-labs-at-neurips-2026)[02Speculative Encoding: Many-to-Many Cache TranslationPaper·NOV 2026 

![bengeist](figures/f0900595b00ace67af62872fc573e3947f149cc991d703f0b16db5b9412e9be7.jpg)

  

![thomas](figures/8bfcd7126f9bc6741ad3b819cd4de06fd8e6d006fbd6feaca8e47423e333d225.jpg)

 ](https://labs.baseten.co/articles/speculative-encoding-many-to-many-cache-translation)[03Bison-1 and Groundhog-1: frontier American-backbone decision modelsRollout·NOV 2026 

![maxkirkby](figures/655bf4cfbdf851c1d87b3e389f1cec46f76c2ae163881ed7f256ce18194999ce.jpg)

  

![chuck](figures/adb0ea9dfef1c297a232885d26dd81d12e774ae056df159a2ad3abd4c5c1f8af.jpg)

  

![thomas](figures/8bfcd7126f9bc6741ad3b819cd4de06fd8e6d006fbd6feaca8e47423e333d225.jpg)

  

![Nataly Delcid](figures/1b8eb9b01354ea9df24a9782f53957849fa251a53e18a4d8c3eada7374e2f8d4.jpg)

  

![Michael Psenka](figures/59702f3a2d716f1da6dff981af79951e1f8f1b007f0d89ec3ba05e3edfbbf9d6.jpg)

 ](https://labs.baseten.co/articles/bison-1-and-groundhog-1-frontier-american-backbone-decision-models)
