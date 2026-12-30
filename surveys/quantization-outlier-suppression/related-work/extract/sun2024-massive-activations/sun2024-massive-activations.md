**Source:** *Massive Activations in Large Language Models* — [PDF](https://arxiv.org/pdf/2402.17762) · [arXiv](https://arxiv.org/abs/2402.17762)

# Massive Activations in Large Language Models

Mingjie Sun<sup>1</sup> Xinlei Chen<sup>2</sup> J. Zico Kolter<sup>1,3</sup> Zhuang Liu<sup>2</sup>
<sup>1</sup>Carnegie Mellon University <sup>2</sup>Meta AI Research <sup>3</sup>Bosch Center for AI

<span id="page-0-1"></span>![](_page_0_Figure_3.webp)

Figure 1: Activation Magnitudes (z-axis) in LLaMA2-7B. x and y axes are sequence and feature dimensions. For this specific model, we observe that activations with massive magnitudes appear in two fixed feature dimensions (1415, 2533), and two types of tokens—the starting token, and the first period (.) or newline token (\n).

#### Abstract

We observe an empirical phenomenon in Large Language Models (LLMs)—very few activations exhibit significantly larger values than others (e.g., 100,000 times larger). We call them *massive activations*. First, we demonstrate the widespread existence of massive activations across various LLMs and characterize their locations. Second, we find their values largely stay constant regardless of the input, and they function as indispensable bias terms in LLMs. Third, these massive activations lead to the concentration of attention probabilities to their corresponding tokens, and further, implicit bias terms in the self-attention output. Last, we also study massive activations in Vision Transformers. Code is available at https://github.com/locuslab/massive-activations.

### 1 Introduction

Large Language Models (LLMs) (Brown et al., 2020, OpenAI, 2023) have demonstrated remarkable capabilities. The majority of existing studies conducted on these models are focused on their external behaviors, e.g., evaluating their performance on various tasks (Katz et al., 2023, Bubeck et al., 2023), developing prompts to elicit accurate responses (Wei et al., 2022, Yang et al., 2023). While these studies are encouraging and highlight the potential of these models, it is also important to gain insights into their internal mechanisms, especially as they are being increasingly integrated into many real-world applications. However, research on the internal workings of these models remains relatively limited.

In this work, we discover and study a surprising phenomenon in the internal representations of LLMs. Examining the hidden states in these models, we find that certain activations exhibit huge magnitudes, e.g., more than 4 orders of magnitude larger than the median, and could take on absolute values larger than 15,000 in LLaMA2-70B (Touvron et al., 2023), despite the presence of normalization layers. These activations are also extremely rare, often numbering fewer than 10 among tens of millions of total activations. Figure 1

<span id="page-0-0"></span><sup>&</sup>lt;sup>1</sup>Published as a conference paper in First Conference on Language Modeling (COLM), 2024.

illustrates this phenomenon in LLaMA2-7B. As these activations are so much larger in magnitudes compared to others, we name them *massive activations*. We demonstrate their presence in a wide range of LLMs, spanning different model sizes and families.

We explore where massive activations are located in LLMs. Regarding the depth dimension of LLMs, the appearance of massive activations is mostly abrupt: they emerge suddenly after a single layer of computation, and diminish at the last few layers. Further, we find massive activations occur in a small number of feature dimensions that are input agnostic. Many of these activations are found within the starting word token and delimiter tokens. Additionally, we show that massive activations are not the same as outlier features (Dettmers et al., 2022), a previously known phenomenon in LLMs.

We show that massive activations act as fixed but crucial bias terms in LLMs. Here by bias terms, we mean certain internal states of the models that are independent from the inputs, analogous to the bias term b in a linear layer y = Wx + b. First, we show that massive activations play a critical role in LLMs' capabilities. For instance, in LLaMA2-7B, setting merely four massive activations (out of millions of activations) to zero would result in catastrophic collapse in model performance. Further, setting them to their mean values does not hurt the model, suggesting their role is equivalent to simple constant biases. Our analysis reveals that after the initial layers, LLMs repurpose the tokens linked with massive activations to store these important biases.

Intriguingly, massive activations are closely connected with self-attention. In particular, we show massive activations cause attention to be attracted to the tokens associated with them. Our findings extend the observations from "attention sinks" (Xiao et al., 2023b)—we demonstrate that LLMs allocate excessive attention to more than just the first token, and provide an in-depth analysis on how such attention concentration patterns arise. Our analysis suggests that LLMs try to learn implicit bias components in self-attention via massive activations, during their pretraining phase. We thus experiment with augmenting self-attention with additional key and value embeddings that are explicitly designed as biases. Remarkably, we demonstrate that training with them eliminates the need for LLMs to learn massive activations.

Finally, we also observe massive activations in Vision Transformers (ViTs). They appear less frequently than those in LLMs but are still in many of the ViTs we have examined. In these ViTs, they tend to appear at fixed feature dimensions, but notably at varying patch tokens. Moreover, we find that these activations act similarly as fixed biases. Notably, we discuss the connections between massive activations and the recently proposed "register tokens" in ViTs (Darcet et al., 2023). We show they both learn values independent of input images, functioning as fixed biases. This offers an alternative interpretation for register tokens than that in the original work (Darcet et al., 2023), where they were hypothesized to aggregate global image information.

#### <span id="page-1-0"></span>2 Massive Activations

We study autoregressive Transformers, which are built by a stack of L decoding layers. Each layer  $\ell$  takes the previous hidden state  $\mathbf{h}_{\ell-1} \in \mathbb{R}^{T \times d}$  as input and outputs a hidden state  $h_{\ell} \in \mathbb{R}^{T \times d}$ . T is the number of tokens and d is the number of features. Transformer layers use residual connections (He et al., 2016), and the computation can be formulated as:

$$h_{\ell} = h_{\ell-1} + \mathcal{F}_{\ell}(h_{\ell-1}) \tag{1}$$

where  $\mathcal{F}_{\ell}$  is the residual transformation. Note that this includes both attention and MLP blocks. An activation denotes a specific scalar value in a hidden state. Unless otherwise specified, our study of activations is on the hidden state  $h_{\ell}$ , i.e., the output of residual summations, not any intermediate states inside  $\mathcal{F}_{\ell}$ .

**Existence in LLMs.** We start with an illustrative example on LLaMA2-7B. In Figure 1, we visualize the intermediate features  $\mathbf{h}_{\ell}$  of interest. We feed this model with short sentences and visualize the activation magnitudes (**z**-axis) of the hidden states at a middle layer.  $\mathbf{x}$  and  $\mathbf{y}$  axes correspond to sequence and feature dimensions respectively. Each blue row corresponds to the feature embedding of one token. We observe up to four activations with significantly large magnitudes. The largest activation (about 2,000) is approximately

<span id="page-2-0"></span>![](_page_2_Figure_0.webp)

Figure 2: Massive activations in LLaMA2-13B. In this model, they appear in two fixed feature dimensions (2100, 4743), and are limited to the starting token.

<span id="page-2-1"></span>![](_page_2_Figure_2.webp)

Figure 3: Massive activations in Mixtral-8x7B. In this model, they lie in two feature dimensions (2070, 3398), and are found within the starting token, delimiter tokens and certain word tokens ("and" and "of").

10,000 times larger than the median magnitude (about 0.2). The sheer scale of these activations makes them stand out from others. We thus refer to these special activations as massive activations.

Massive activations are not unique to this specific model LLaMA2-7B, but are widely observed in LLMs. In Figure [2](#page-2-0) and Figure [3,](#page-2-1) we demonstrate the existence of massive activations in both LLaMA2-13B and Mixtral-8x7B [\(Jiang et al.,](#page-14-2) [2024\)](#page-14-2). Notably for Mixtral-8x7B, the largest activation magnitude can reach an absolute value of 7,000, around 4 orders of magnitude larger than the median feature magnitude (around 0.3). We refer the reader to Appendix [A](#page-16-0) for results on more pretrained and fine-tuned LLMs.

Properties. We summarize two main properties of massive activations. The most notable property is that these activations possess massive values and their magnitudes are significantly larger than other activations, often several orders of magnitude larger than the median value. Another property is that they are exceptionally few in number. For LLaMA2-7B in Figure [1,](#page-0-1) there are approximately 40,000 total activations in each presented hidden state but at most four massive activations can be identified.

Quantitatively, we present the values of the top activation magnitudes in Table [1.](#page-2-2) We also provide a loose but broad definition: an activation qualifies as a massive activation if its magnitude surpasses 100 and is at least or around 1,000 times larger than the median magnitude of its hidden state. We find this criterion to effectively identify these activations of interest across various LLMs, which are emphasized in bold in Table [1.](#page-2-2)

<span id="page-2-2"></span>

| Model        | Top 1  | Top 2  | Top 3  | Top 4 | Top 5 | Top-10 | Top-100 | Top 1% | Top 10% | median |
|--------------|--------|--------|--------|-------|-------|--------|---------|--------|---------|--------|
| LLaMA2-7B    | 2622.0 | 1547.0 | 802.0  | 477.3 | 156.9 | 45.7   | 10.6    | 1.1    | 0.6     | 0.2    |
| LLaMA2-13B   | 1264.0 | 781.0  | 51.0   | 50.5  | 47.1  | 43.5   | 16.6    | 1.9    | 1.1     | 0.4    |
| Mixtral-8x7B | 7100.0 | 5296.0 | 1014.5 | 467.8 | 302.8 | 182.8  | 90.8    | 3.0    | 1.0     | 0.3    |

Table 1: Five largest, top 1% and 10%, and the median activation magnitudes at a hidden state of three LLMs. The activations that are considered as massive activations are highlighted in bold.

<span id="page-3-0"></span>![](_page_3_Figure_0.webp)

Figure 4: Three largest activation magnitudes and the median magnitude at each layer in LLMs.

Next, we identify the locations of massive activations within LLMs. For a comprehensive analysis, rather than using short sentences as inputs, we collect 100 sequences (each with 4,096 tokens) from RedPajama (Together Computer, 2023). We run LLMs on these 100 sequences and collect the hidden states from each layer.

#### <span id="page-3-1"></span>2.1 Which Layers?

We determine the layers whose output hidden states exhibit massive activations. In Figure 4, we visualize the three largest activation magnitudes and the median of the hidden state output of each layer, with results averaged over 100 sequences. We examine three models: LLaMA2-7B, 13B and Phi-2 (Javaheripi et al., 2023) (see Appendix A.4 for more LLMs). In all cases, each of the top three activations comes from the same position in the hidden state across most of the middle layers. Generally, we observe the following:

Massive activations exist and remain as largely constant values throughout most of the intermediate layers. They emerge in the initial layers and start to diminish in the last few layers.

In LLaMA2-7B, massive activations first appear in layer 2 and remain nearly constant values until layer 30. Intriguingly, for LLaMA2-7B and 13B, massive activations emerge very rapidly from one layer of computation, e.g., layer 2 and layer 4 respectively. This means that they do not emerge as a result of gradual accumulation through many layers, and are caused by a rather different mechanism.

#### 2.2 Which Feature and Sequence Dimensions?

We determine the locations of massive activations within hidden states, i.e., their feature and sequence dimensions. Since we have shown that their values largely stay constant in middle layers, we take on any such layer for this analysis.

**LLaMA2-7B.** In this model, massive activations are identified in two feature dimensions (1415 and 2533). Regarding sequence dimensions, we find that massive activations appear at: 1. the starting word token, 2. the token representing the first period (.) or newline token (\n) in the sequence. Figure 1 illustrates these findings for LLaMA2-7B. This is also consistent on long sequences. In cases where the input contains a "." or "\n" token, four massive activations are observed. For the less common scenario where neither "." nor "\n" is present, we can see two massive activations, both of which are associated with the initial token.

**LLaMA2-13B.** We find that massive activations in this model consistently appear in two feature dimensions, 2100 and 4743. These activations are exclusively located within the starting token of the sequence, regardless of its semantics. Figure 2 illustrates these behaviors within LLaMA2-13B. For any given input sequence, only two massive activations are present, corresponding to features 2100 and 4743 of the first word token.

Mixtral-8x7B. For this model, massive activations lie in two feature dimensions, i.e., 2070 and 3398. For sequence dimensions, we find that they are associated with the starting token, delimiter tokens and also certain word tokens, e.g., token "and" and token "of". These word tokens tend to be conjunctions and prepositions, representing relatively few semantics. Figure 3 showcases these patterns in Mixtral-8x7B. Generally, for inputs of 4096 tokens in length, these tokens are predominantly located in the early part of sequence.

Summary. We summarize our findings for LLMs beyond the three models discussed above. We also put other models into categories based on empirical observations.

- For feature dimensions, massive activations are consistently present in very few fixed dimensions.
- For sequence dimensions, we classify LLMs into three categories based on massive activations' locations:
  - a) Starting token only.
    - Models include LLaMA2-13B, MPT and GPT-2.
  - b) Starting token and the first "strong" delimiter token (i.e., "." or "\n")
    - Models include LLaMA2-7B and LLaMA2-7B-Chat.
  - c) Starting token, delimiter tokens (such as ".", "\n", "'" or ","), and certain word tokens with weak semantics (such as "and", "from", "of" or "2" [2](#page-4-0) )
    - Models include LLaMA2-70B, Mistral-7B, Mixtral-8x7B, Falcon-40B and Phi-2.

### <span id="page-4-2"></span>2.3 Difference from Outlier Features

With an understanding of the nature and locations of massive activations, we now discuss the differences between them and outlier features, a seemingly similar phenomenon in LLMs. [Dettmers et al.](#page-13-0) [\(2022\)](#page-13-0) have identified the existence of outlier features characterized by large magnitudes within LLMs.

Conceptually, a massive activation is a scalar value, determined jointly by the sequence and feature dimensions ; in contrast, an outlier feature is a vector, corresponding to activations at all tokens. Further, massive activations are present at extremely few tokens, while outlier features expect most activations in them to be large.

In practice, we find that massive activations do not overlap with outlier feature dimensions. We identify outlier features in LLaMA2-7B and 13B using the definition in [Dettmers et al.](#page-13-0) [\(2022\)](#page-13-0): a feature is deemed as an outlier feature if activation magnitudes exceed 6.0 at more than 25% of layers and 6% of tokens, on more than 90 out of 100 sequences. We discover 10 and 25 outlier features in these two models respectively. However, none of them correspond to the feature dimensions of massive activations.

# <span id="page-4-1"></span>3 Massive Activations Act as Biases in LLMs

While we have demonstrated the existence of massive activations and identified their locations, their functional role within LLMs is not yet clear. Are they important for internal computation? Or are they simply redundant activations with no effect? This section will delve deeper into LLMs to answer these questions. Different from the previous passive observations, we take a more proactive approach by inspecting how modifying massive activations affects the external behavior of LLMs.

We first measure the variances of massive activations across input sequences. Besides massive activations, we choose three other positions based on their average magnitudes, corresponding to the top 1%/10%, and the median within the hidden state. In Table [2,](#page-5-0) we show the mean and standard deviation of the activation values at these positions across 100 sequences, for LLaMA2-7B and 13B. We find that the variances of massive activations are considerably smaller relative to their mean values when compared to other activations.

We then modify the inference of LLMs by intervening massive activations at one layer—for a hidden state exhibiting massive activations, we manually set these activations to chosen fixed values. Then the altered hidden state is fed into the next layer, and the computation afterwards continues as normal. We modify massive activations in LLaMA2-7B and 13B. We evaluate the perplexity on WikiText, C4 and PG-19 and the mean zero-shot accuracy on BoolQ, PIQA, WinoGrande, Arc-Easy and Arc-Challenge. For each model, we

<span id="page-4-0"></span><sup>2</sup>Such numeric tokens exhibit massive activations only in certain contexts, e.g., dates and years. Refer to Figure [17](#page-16-1) for an illustration on LLaMA2-70B.

<span id="page-5-0"></span>

| Model      | Top 1          | Top 2          | Top 1%      | Top 10%    | Median     |
|------------|----------------|----------------|-------------|------------|------------|
| LLaMA2-7B  | 2556.8 ± 141.0 | -1507.0 ± 83.0 | -0.14 ± 0.6 | 0.0 ± 0.5  | 0.2 ± 0.3  |
| LLaMA2-13B | -1277.5 ± 14.6 | -787.8 ± 8.0   | 0.9 ± 0.7   | -0.3 ± 0.8 | -0.3 ± 0.6 |

Table 2: The mean and variance of activation values at several positions, corresponding to the 2 largest, top 1% and 10%, and the median magnitudes within the hidden state. We find that the variation in massive activations is significantly lower in comparison to other activations.

<span id="page-5-1"></span>

|              |          | LLaMA2-7B |       | LLaMA2-13B     |          |      |       |                |
|--------------|----------|-----------|-------|----------------|----------|------|-------|----------------|
| Intervention | WikiText | C4        | PG-19 | Mean Zero-Shot | WikiText | C4   | PG-19 | Mean Zero-Shot |
| Original     | 5.47     | 7.85      | 8.57  | 68.95%         | 4.88     | 7.22 | 7.16  | 71.94%         |
| Set to zero  | inf      | inf       | inf   | 36.75%         | 5729     | 5526 | 4759  | 37.50%         |
| Set to mean  | 5.47     | 7.86      | 8.59  | 68.94%         | 4.88     | 7.22 | 7.16  | 71.92%         |

Table 3: Intervention analysis of massive activations in LLaMA2-7B and 13B. We set massive activations to fixed values and evaluate the perplexity (↓) and zero-shot accuracy (%, ↑) of intervened models.

perform the intervention once on the hidden state where massive activations first appear. This corresponds to layer 2 and layer 4 in LLaMA2-7B and 13B respectively.

Setting massive activations to zero. We evaluate the performance of LLMs without massive activations. We set their values to zero in the hidden state when they first appear, i.e., removing massive activations from intervened LLMs. The results (denoted by Set to zero) are shown in Table [3.](#page-5-1) Intriguingly, there is a significant degradation in model performance, e.g., exploding perplexity numbers. For comparative analysis, an equal number of activations—those with average magnitudes close to the median magnitude—are similarly set to zero. We find this leads to no performance drop. These results highlight the crucial role that massive activations play in the internal computation of LLMs.

Setting massive activations to mean values. We remove the small variances in the values of massive activations. Specifically, we adjust the values of massive activations to their empirical mean values. The means are computed on 100 sequences from RedPajama. The results of this intervention (denoted by Set to mean) are shown in Table [3.](#page-5-1) We find that there are negligible changes in perplexity and zero-shot accuracy. This shows that their values are constants and input agnostic, i.e., functioning similarly to bias terms.

To summarize our findings:

Massive activations act as fixed but important biases in LLMs .

Why these layers and tokens? The fact that these activations act as biases may explain why LLMs store them at certain layers and tokens:

- The tendency of these activations to appear at the starting token could be attributed to the fact that every autoregressive training instance contains an initial token. Since LLMs are based on next word prediction, the starting token is the only token used in all forward passes within a sequence.
- The existence of these activations in delimiter tokens might be due to the relatively low semantic value of these tokens, rendering them a low-cost option for storing such biases. Conversely, tokens with rich semantics would risk significant loss of input information, if they are repurposed to store biases.
- The fact that massive activations emerge only after a few initial layers may be because LLMs would require some initial layers to process the meaning of the tokens associated with massive activations. At these layers, their semantics may be transferred to other token positions via self-attention, and preserved moving forward.

# <span id="page-6-3"></span>4 Effects on Attention

In this section, we explore and study the internal mechanism of massive activations in LLMs, particularly in relation to self-attention.

### <span id="page-6-2"></span>4.1 Attention is Concentrated on Massive Activations

We observe a stark contrast in attention patterns when comparing layers before and after the appearance of massive activations in LLMs. Figure [5](#page-6-0) shows the attention logits (before softmax), averaged over all heads per layer in LLaMA2-7B. The input is a prompt from MMLU [\(Hendrycks et al.,](#page-13-4) [2021\)](#page-13-4): "The following are multiple choice questions (with answers) about machine learning.\n\n ...". Recall that in LLaMA2-7B, massive activations first appear in the output of layer 2 (see Figure [4\)](#page-3-0). We find that in layer 3 and deeper layers (e.g., layer 31), attention is mostly concentrated on the two tokens associated with massive activations. Our observations are also consistent across various LLMs. Figure [6](#page-6-1) demonstrates such attention concentration patterns in LLaMA2-13B and Phi-2, on the same input. See Appendix [B.1](#page-22-0) for results on more LLMs.

We notice that there is a consistent pattern across models on the distribution of attention logit values. In Figure [5](#page-6-0) and Figure [6,](#page-6-1) many attention logits tend to be negative following massive activations. They are mostly computed by the inner product between query and key states of tokens without massive activations. However, when the key states belong to tokens associated with massive activations, the resulting attention logits are slightly positive. Thus in the attention softmax (computed along each row), these special attention logits will attract most of the attention probability.

Recently, [Xiao et al.](#page-15-3) [\(2023b\)](#page-15-3) showed that LLMs attend heavily to the starting token. Our findings on LLaMA2-13B in Figure [6a](#page-6-1) align with their results. Empirically, we find it is true for LLMs where massive

<span id="page-6-0"></span>![](_page_6_Figure_6.webp)

Figure 5: Attention patterns before and after massive activations appear in LLaMA2-7B. For each layer, we visualize average attention logits (unnormalized scores before softmax) over all heads, for an input sequence.

<span id="page-6-1"></span>![](_page_6_Figure_8.webp)

Figure 6: Attention patterns after massive activations emerge in LLaMA2-13B (left) and Phi-2 (right).

activations are only found within the starting token. However, our results on LLaMA2-7B and Phi-2 indicate that LLMs also allocate substantial attention to other tokens and they are associated with massive activations. Furthermore, our results reveal a deeper cause for the emergence of these attention concentration patterns.

### <span id="page-7-3"></span>4.2 Massive Activations Impose Implicit Attention Biases

In this part, we delve into the computation within the attention block and demonstrate that LLMs use massive activations to enforce an implicit bias term in self-attention.

Attention LayerNorm and QKV projections. We study the impact of massive activations on the query, key and value states (Q/K/V) in self-attention. In LLMs, at each layer, input features are processed by layer normalization[3](#page-7-0) [\(Ba et al.,](#page-12-2) [2016\)](#page-12-2) and then transformed into query, key and value states via linear projections, as illustrated in Figure [7a.](#page-7-1) This design choice is introduced in GPT-2 [\(Radford et al.,](#page-14-3) [2019\)](#page-14-3) and widely adopted in modern LLMs.

<span id="page-7-1"></span>![](_page_7_Figure_4.webp)

- (a) Attention LayerNorm and QKV linear projections.
- (b) Layer 3, LLaMA2-7B. We highlight the embeddings of the two tokens where massive activations appear: the starting token and the period token.

Figure 7: Activation trajectory starting from input hidden states to query, key and value states.

Figure [7b](#page-7-1) visualizes all hidden states computed in this schematic (LLaMA2-7B, layer 3). We find that at all stages, features of the two tokens associated with massive activations are drastically different from other tokens. Specifically, after the first "normalize" step, the embeddings of these two tokens appear as a sparse vector with two distinct non-zero elements. Notably, the subsequent QKV states exhibit considerably smaller variations within each embedding. We hypothesize that the attention LayerNorm may play a pivotal role in this process (see Appendix [B.2](#page-23-0) for further discussion).

Attention output decomposition. Given that attention is also concentrated on the tokens associated with massive activations (Section [4.1\)](#page-6-2), we thus isolate these tokens and study their effects on the attention output (the layer of attention matrix multiplying value vectors). In Equation [2,](#page-7-2) we decompose the attention output at each token k into two parts: value updates from the tokens C where attention is concentrated; and value updates aggregated from other tokens.

<span id="page-7-2"></span>
$$Attention(Q, K, V)_k = \sum_{i \le k} p_i^k v_i = \sum_{i \in \mathcal{C}} p_i^k v_i + \sum_{i \notin \mathcal{C}} p_i^k v_i$$
 (2)

<span id="page-7-0"></span><sup>3</sup>LLaMA2 uses a variant of layer normalization: RMSNorm [\(Zhang and Sennrich,](#page-15-5) [2019\)](#page-15-5).

<span id="page-8-0"></span>![](_page_8_Figure_0.webp)

Figure 8: Value updates from tokens associated with massive activations are essentially the same.

where  $p_i^k$  is the attention distribution of query token k to token i, and  $v_i$  is the value state of token i.

Figure 8 visualizes the decomposed value updates and the attention output in LLaMA2-7B, with the input prompt "Summer is warm. Winter is cold.". In this case, the set  $\mathcal C$  consists of token Summer and the first period token. We can see that the value updates from  $\mathcal C$  are nearly identical across tokens, i.e., they serve as additive bias terms, although not explicitly imposed. Furthermore, we note that this pattern of value update is strikingly similar across various inputs. We refer the reader to Appendix B.3 for additional analysis. Overall, our results indicate that LLMs use massive activations to allocate substantial attention at certain tokens. These tokens are then utilized to form a constant bias term when computing the attention output.

#### <span id="page-8-2"></span>4.3 Explicit Attention Biases Eliminate Massive Activations

Given the strong need of LLMs to learn implicit attention biases during pretraining, we thus experiment with directly augmenting self-attention with additional bias terms. Intriguingly, we find that models augmented with explicit attention biases do not exhibit massive activations.

**Formulation.** The idea is to model such attention biases explicitly, except not through repurposing existing tokens in the input sequence. Thus we introduce additional *learnable* parameters  $\mathbf{k}', \mathbf{v}' \in \mathbb{R}^d$  for each head. Specifically, given input query, key and value matrices  $Q, K, V \in \mathbb{R}^{T \times d}$ , the augmented attention with explicit attention biases is computed as:

<span id="page-8-1"></span>Attention(Q, K, V; 
$$\mathbf{k}', \mathbf{v}'$$
) = softmax  $\left(\frac{Q\left[K^T \ \mathbf{k}'\right]}{\sqrt{d}}\right)\begin{bmatrix}V\\\mathbf{v}'^T\end{bmatrix}$  (3)

where  $\mathbf{k}'$  and  $\mathbf{v}'$  are each concatenated with the key and value matrices K/V. The proposed attention can be used as a drop-in replacement of standard attention, without modifying other parts of Transformers, e.g., positional embeddings and MLP blocks.

Results. We train three GPT-2 models: the standard model, GPT-2 prepended with a sink token (Xiao et al., 2023b) and GPT-2 with explicit attention biases. See Appendix B.4 for training setups. We find that the three models have the same performance at convergence but differ significantly in the status of massive activations, as demonstrated in Figure 9. Notably, in GPT-2 with explicit attention biases, massive activations disappear, as compared to the default GPT-2 and one with a sink token.

Figure 10 shows the three largest activation magnitudes at each layer. Notably, with explicit attention biases, top activation magnitudes in GPT-2 are increasing gradually as layers go deeper. These results indicate that explicit attention biases negate the necessity for LLMs to develop massive activations during the pretraining phase. We leave it as future work to investigate other aspects of our alternative attention formulation, e.g. training stability (Wortsman et al., 2023).

<span id="page-9-0"></span>![](_page_9_Figure_0.webp)

Figure 9: Massive activations disappear when training GPT-2 with explicit attention bias (Equation 3).

<span id="page-9-1"></span>![](_page_9_Figure_2.webp)

Figure 10: Three largest activation magnitudes in the output feature of each layer for three GPT-2 models.

To summarize our findings in this section:

Massive activations are connected to self-attention. LLMs use massive activations to concentrate substantial attention on very few tokens, injecting implicit bias terms in the attention computation. Further, massive activations can be eliminated by augmenting LLMs with explicit attention biases.

#### 5 Massive Activations in Vision Transformers

In this section, we study if Vision Transformers (ViTs) (Dosovitskiy et al., 2021) exhibit massive activations. We note that while ViTs and LLMs are both based on self-attention, ViTs employ global token mixing, which contrasts with the autoregressive nature of LLMs.

Massive activations in ViTs. We explore several model families based on ViTs: CLIP (Radford et al., 2021), MAE (He et al., 2021) and DINOv2 (Oquab et al., 2024). We examine the ViT-L models from these families. The activation magnitudes in the penultimate layer for an input image are illustrated in Figure 11. We find that massive activations exist in CLIP and DINOv2 ViT-L, where we highlight the corresponding sequence dimensions. In these two models, there are extremely few activations (fewer than four) with significantly larger magnitudes than others. In addition, these activations are located in specific feature dimensions and appear in random patch tokens. However, we do not observe massive activations in MAE ViT-L. In this model, a feature dimension (927) exhibits uniformly large values across all tokens.

Massive activations are biases in ViTs. Figure 13 shows the three largest activation magnitudes and the median per layer in CLIP and DINOv2 ViT-L, averaged over 1k images. We find that massive activations are consistently present across images and their values remain largely the same around the mean values. It is worth noting that unlike LLMs, massive activations start to appear only in the later stages of ViTs.

<span id="page-10-0"></span>![](_page_10_Figure_0.webp)

Figure 11: Massive activations are present in ViT-L from CLIP and DINOv2, but not MAE.

<span id="page-10-1"></span>![](_page_10_Figure_2.webp)

Figure 13: Three largest activation magnitudes and the median magnitude at each layer in CLIP and DINOv2 ViT-L.

Table 4: Intervention analysis of massive activations in CLIP ViT-L.

Following our methodology in Section 3, we perform intervention analysis on CLIP ViT-L. We modify the two largest massive activations to zero and mean values respectively. The intervention is conducted on layer 13, where massive activations first appear within this model. Results are shown in Table 4, where we evaluate the zero-shot accuracy on ImageNet. We can see that setting massive activations to zero leads to significant drop in accuracy while setting to their means results in negligible accuracy drop. These results indicate that massive activations function as fixed but crucial biases in ViTs, aligned with our observations in Section 3.

Registers are biases in ViTs. Recently Darcet et al. (2023) propose to augment standard ViTs with additional learnable tokens, which they name as register tokens. They show that training ViTs with register tokens leads to smooth attention maps, and the resulting model family, namely DINOv2-reg, achieves superior downstream performance over DINOv2. Examining the largest ViT-G model in DINOv2-reg, we observe the existence of massive activations, as shown in Figure 14. However, different from standard ViTs, massive activations do not appear in patch tokens but exclusively within a fixed register token, i.e., register 3. This suggests that this model uses register 3 to store these activations. Figure 16 visualizes the attention distribution of the [CLS] token in the last layer. We find that most of the attention is allocated to register 3, echoing our previous findings in attention patterns (Section 4.1).

<span id="page-10-2"></span>![](_page_10_Figure_7.webp)

Figure 14: DINOv2-reg ViT-G.

Further, we conduct intervention analysis to analyze the role of registers. We replace *all* register features at the output of *every* layer with their means, averaged over 10k ImageNet training images. This intervention removes the intended purpose of registers to aggregate global input information (Darcet et al., 2023). Table 5 shows the results. We find that ViTs with fixed register features achieve accuracy comparable to original

<span id="page-11-0"></span>![](_page_11_Figure_0.webp)

Figure 16: Average attention of the [CLS] token.

|                  | DINOv2-reg with 4 registers |       |       |       |  |  |
|------------------|-----------------------------|-------|-------|-------|--|--|
| ImageNet acc (%) | ViT-S                       | ViT-B | ViT-L | ViT-G |  |  |
| Original         | 81.9                        | 84.8  | 86.3  | 87.0  |  |  |
| Fix-Reg-Mean     | 81.7                        | 85.0  | 86.2  | 87.0  |  |  |

Table 5: We fix all register features at every layer to their means and evaluate the intervened ViTs.

models, suggesting that registers act as learned biases in ViTs. This leads to constant key and value states at register tokens, effectively introducing bias terms to self-attention (extra k ′ and v ′ in Equation [3\)](#page-8-1). Thus a ViT with register tokens function equivalently to a standard ViT augmented with explicit attention biases.

To summarize our findings:

Massive activations exist in many but not all ViTs. Similar to those in LLMs, these activations act as constant biases. We also show the recently proposed register tokens have a similar function.

# 6 Related Work

Intriguing properties of autoregressive Transformers. [Timkey and Schijndel](#page-15-7) [\(2021\)](#page-15-7) observed that in GPT-2's penultimate layer, there are feature dimensions containing activations with magnitudes up to 3,000. They found that these few dimensions dominate several standard measures for evaluating representation similarity. [Heimersheim and Turner](#page-13-7) [\(2023\)](#page-13-7) found that the feature norm of the initial token in GPT-2 grows much faster than other tokens. [Kovaleva et al.](#page-14-6) [\(2021\)](#page-14-6) and [Zhao et al.](#page-15-8) [\(2023\)](#page-15-8) demonstrated the existence of outlier weights in the LayerNorm of GPT-2 and LLaMA2-13B and showed that setting them to zero leads to catastrophic drop in model performance. Notably, the feature dimension of this weight in LLaMA2-13B (i.e., 2100) corresponds to that of a massive activation (Figure [2\)](#page-2-0).

Outlier features. Various existing works in quantization [\(Dettmers et al.,](#page-13-0) [2022,](#page-13-0) [Zeng et al.,](#page-15-9) [2022,](#page-15-9) [Xiao](#page-15-10) [et al.,](#page-15-10) [2023a,](#page-15-10) [Lin et al.,](#page-14-7) [2023,](#page-14-7) [Ahmadian et al.,](#page-12-3) [2023\)](#page-12-3) have studied the existence of outlier features in LLMs. [Dettmers et al.](#page-13-0) [\(2022\)](#page-13-0) showed that outlier features have large activation values in most of their sequence dimensions. While massive activations can be seemingly similar to outlier features, we discussed their fundamental differences in Section [2.3.](#page-4-2) More importantly, we show that massive activations can not be attributed to the existence of outlier features.

Attention concentration patterns. [Clark et al.](#page-13-8) [\(2019b\)](#page-13-8), [Kovaleva et al.](#page-14-8) [\(2019\)](#page-14-8) and [Bondarenko et al.](#page-12-4) [\(2021\)](#page-12-4) discovered that attention in BERT [\(Devlin et al.,](#page-13-9) [2018\)](#page-13-9) tends to focus on the "separate" token [SEP]. [Xiao et al.](#page-15-3) [\(2023b\)](#page-15-3) showed that LLMs assign most of the attention to the starting word token. [Darcet et al.](#page-13-1) [\(2023\)](#page-13-1) revealed the existence of attention artifacts in ViTs. [Robinson et al.](#page-15-11) [\(2023\)](#page-15-11) found sparse activation patterns in ViTs that attract attention to certain tokens. Our work provides an in-depth analysis as to why these patterns emerge, specifically in relation to massive activations.

Biases in self-attention. There can be various notion of biases in the self-attention mechanism. First, simple additive bias terms can be used in linear layers for computing the query, key and value states [\(Namazifar](#page-14-9) [et al.,](#page-14-9) [2023\)](#page-14-9). Second, position biases can be inserted in self-attention to encode positional information of each token [\(Su et al.,](#page-15-12) [2021,](#page-15-12) [Press et al.,](#page-14-10) [2021\)](#page-14-10). There are also variants of biases with manually designed softmax operator [\(Miller,](#page-14-11) [2023,](#page-14-11) [Bondarenko et al.,](#page-12-5) [2023,](#page-12-5) [Hu et al.,](#page-13-10) [2024\)](#page-13-10). Our work reveals that LLMs, even with standard self-attention formulation, would impose implicit bias components in the attention computation through massive activations.

# 7 Conclusion and Discussion

Autoregressive training of large Transformers has brought significant advances in natural language processing. This study reveals the widespread existence of massive activations in these Large Language Models (LLMs). The values of these activations are input agnostic but crucial for model performance, despite their extremely rare quantity. We establish a close connection between massive activations and the self-attention mechanism. We show that LLMs use them to implement an implicit form of biases for attention computation. Our findings also generalize well to Vision Transformers (ViTs). We hope the new results presented in this work contribute to a deeper understanding of today's large-scale foundation models.

We discuss some practical implications and future directions of this work. First, the presence of activations with large magnitudes has been widely known as a major challenge in effectively quantizing LLMs [\(Dettmers](#page-13-0) [et al.,](#page-13-0) [2022,](#page-13-0) [Xiao et al.,](#page-15-10) [2023a\)](#page-15-10). This paper identifies a new type of outlier activations in LLMs, and we hope our findings will be of value to research on LLM compression. Second, attention maps that allocate excessive attention probabilities to a few fixed tokens may be undesirable for mechanistic interpretability [\(Olsson](#page-14-12) [et al.,](#page-14-12) [2022\)](#page-14-12). Our proposed attention formulation could make the resulting attention maps in LLMs more interpretable, and potentially benefit downstream applications [\(Darcet et al.,](#page-13-1) [2023\)](#page-13-1). Finally, our investigation of the new attention formulation is focused on its effects on massive activations, and our experiments were limited to a small GPT-2 model due to computational resource constraints. It would be interesting to see how our results generalize to models at larger scales, and how our attention formulation could affect the training stability [\(Wortsman et al.,](#page-15-6) [2023\)](#page-15-6) of modern LLMs.

# Acknowledgments

We thank Sachin Goyal, Jeremy Cohen, Timothée Darcet, Koustuv Sinha and Mike Rabbat for valuable discussions. Mingjie Sun was supported by funding from the Bosch Center for Artificial Intelligence.

# References

- <span id="page-12-3"></span>Arash Ahmadian, Saurabh Dash, Hongyu Chen, Bharat Venkitesh, Stephen Gou, Phil Blunsom, Ahmet Üstün, and Sara Hooker. Intriguing properties of quantization at scale. In NeurIPS, 2023.
- <span id="page-12-6"></span>Ebtesam Almazrouei, Hamza Alobeidli, Abdulaziz Alshamsi, Alessandro Cappelli, and et al. The falcon series of open language models. arXiv preprint arXiv:2311.16867, 2023.
- <span id="page-12-2"></span>Jimmy Lei Ba, Jamie Ryan Kiros, and Geoffrey E. Hinton. Layer normalization. arXiv preprint arXiv:1607.06450, 2016.
- <span id="page-12-7"></span>Yonatan Bisk, Rowan Zellers, Ronan Le Bras, Jianfeng Gao, and Yejin Choi. Piqa: Reasoning about physical commonsense in natural language. arXiv preprint arXiv:1911.11641, 2019.
- <span id="page-12-4"></span>Yelysei Bondarenko, Markus Nagel, and Tijmen Blankevoort. Understanding and overcoming the challenges of efficient transformer quantization. arXiv:2109.12948, 2021.
- <span id="page-12-5"></span>Yelysei Bondarenko, Markus Nagel, and Tijmen Blankevoort. Quantizable transformers: Removing outliers by helping attention heads do nothing. arXiv preprint arXiv:2306.12929, 2023.
- <span id="page-12-0"></span>Tom B Brown, Benjamin Mann, Nick Ryder, Melanie Subbiah, Jared Kaplan, Prafulla Dhariwal, Arvind Neelakantan, Pranav Shyam, Girish Sastry, Amanda Askell, et al. Language models are few-shot learners. arXiv preprint arXiv:2005.14165, 2020.
- <span id="page-12-1"></span>Sébastien Bubeck, Varun Chandrasekaran, Ronen Eldan, Johannes Gehrke, Eric Horvitz, Ece Kamar, Peter Lee, Yin Tat Lee, Yuanzhi Li, Scott Lundberg, Harsha Nori, Hamid Palangi, Marco Tulio Ribeiro, and Yi Zhang. Sparks of artificial general intelligence: Early experiments with gpt-4. arXiv preprint arXiv:2303.12712, 2023.

- <span id="page-13-14"></span>Christopher Clark, Kenton Lee, Ming-Wei Chang, Tom Kwiatkowski, Michael Collins, and Kristina Toutanova. BoolQ: Exploring the surprising difficulty of natural yes/no questions. arXiv preprint arXiv:1905.10044, 2019a.
- <span id="page-13-8"></span>Kevin Clark, Urvashi Khandelwal, Omer Levy, and Christopher D. Manning. What does bert look at? an analysis of bert's attention. arXiv preprint arXiv:1906.04341, 2019b.
- <span id="page-13-15"></span>Peter Clark, Isaac Cowhey, Oren Etzioni, Tushar Khot, Ashish Sabharwal, Carissa Schoenick, and Oyvind Tafjord. Think you have solved question answering? try arc, the ai2 reasoning challenge. arXiv preprint arXiv:1803.05457, 2018.
- <span id="page-13-1"></span>Timothée Darcet, Maxime Oquab, Julien Mairal, and Piotr Bojanowski. Vision transformers need registers. arXiv:2309.16588, 2023.
- <span id="page-13-16"></span>Jia Deng, Wei Dong, Richard Socher, Li-Jia Li, Kai Li, and Li Fei-Fei. ImageNet: A large-scale hierarchical image database. In CVPR, 2009.
- <span id="page-13-0"></span>Tim Dettmers, Mike Lewis, Younes Belkada, and Luke Zettlemoyer. LLM.int8(): 8-bit matrix multiplication for transformers at scale. In NeurIPS, 2022.
- <span id="page-13-9"></span>Jacob Devlin, Ming-Wei Chang, Kenton Lee, and Kristina Toutanove. Bert: Pre-training of deep bidirectional transformers for language understanding. arXiv preprint arXiv:1810.04805, 2018.
- <span id="page-13-5"></span>Alexey Dosovitskiy, Lucas Beyer, Alexander Kolesnikov, Dirk Weissenborn, Xiaohua Zhai, Thomas Unterthiner, Mostafa Dehghani, Matthias Minderer, Georg Heigold, Sylvain Gelly, Jakob Uszkoreit, and Neil Houlsby. An image is worth 16x16 words: Transformers for image recognition at scale. In ICLR, 2021.
- <span id="page-13-11"></span>Abhimanyu Dubey, Abhinav Jauhri, Abhinav Pandey, Abhishek Kadian, Ahmad Al-Dahle, et al. The llama 3 herd of models. arXiv preprint arXiv:2407.21783, 2024.
- <span id="page-13-13"></span>Leo Gao, Stella Biderman, Sid Black, Laurence Golding, Travis Hoppe, Charles Foster, Jason Phang, Horace He, Anish Thite, Noa Nabeshima, Shawn Presser, and Connor Leahy. The pile: An 800gb dataset of diverse text for language modeling. arXiv preprint arXiv:2101.00027, 2021.
- <span id="page-13-2"></span>Kaiming He, Xiangyu Zhang, Shaoqing Ren, and Jian Sun. Deep residual learning for image recognition. In CVPR, 2016.
- <span id="page-13-6"></span>Kaiming He, Xinlei Chen, Saining Xie, Yanghao Li, Piotr Dollár, and Ross Girshick. Masked autoencoders are scalable vision learners. arXiv:2111.06377, 2021.
- <span id="page-13-7"></span>Stefan Heimersheim and Alex Turner. Residual stream norms grow exponentially over the forward pass, 2023. URL [https://www.alignmentforum.org/posts/8mizBCm3dyc432nK8/](https://www.alignmentforum.org/posts/8mizBCm3dyc432nK8/residual-stream-norms-grow-exponentially-over-the-forward) [residual-stream-norms-grow-exponentially-over-the-forward](https://www.alignmentforum.org/posts/8mizBCm3dyc432nK8/residual-stream-norms-grow-exponentially-over-the-forward).
- <span id="page-13-4"></span>Dan Hendrycks, Collin Burns, Steven Basart, Andy Zou, Mantas Mazeika, Dawn Song, and Jacob Steinhardt. Measuring massive multitask language understanding. In ICLR, 2021.
- <span id="page-13-10"></span>Jerry Yao-Chieh Hu, Pei-Hsuan Chang, Robin Luo, Hong-Yu Chen, Weijian Li, Wei-Po Wang, and Han Liu. Outlier-efficient hopfield layers for large transformer-based models. arXiv preprint arXiv:2404.03828, 2024.
- <span id="page-13-3"></span>Mojan Javaheripi, Sébastien Bubeck, and et al. Phi-2: The surprising power of small language models, 2023. URL [https://www.microsoft.com/en-us/research/blog/](https://www.microsoft.com/en-us/research/blog/phi-2-the-surprising-power-of-small-language-models/) [phi-2-the-surprising-power-of-small-language-models/](https://www.microsoft.com/en-us/research/blog/phi-2-the-surprising-power-of-small-language-models/).
- <span id="page-13-12"></span>Albert Q. Jiang, Alexandre Sablayrolles, Arthur Mensch, Chris Bamford, et al. Mistral 7b. arXiv preprint arXiv:2310.06825, 2023.

- <span id="page-14-2"></span>Albert Q. Jiang, Alexandre Sablayrolles, Arthur Mensch, Chris Bamford, et al. Mixtral of experts. arXiv preprint arXiv:2401.04088, 2024.
- <span id="page-14-15"></span>Andrej Karpathy. Nanogpt, 2023. URL <https://github.com/karpathy/nanoGPT>.
- <span id="page-14-1"></span>Daniel Martin Katz, Michael James Bommarito, Shang Gao, and Pablo Arredondo. Gpt-4 passes the bar exam. SSRN, 2023.
- <span id="page-14-8"></span>Olga Kovaleva, Alexey Romanov, Anna Rogers, and Anna Rumshisky. Revealing the dark secrets of bert. arXiv preprint arXiv:1908.08593, 2019.
- <span id="page-14-6"></span>Olga Kovaleva, Saurabh Kulshreshtha, Anna Rogers, and Anna Rumshisky. Bert busters: Outlier dimensions that disrupt transformers. In ACL Findings, 2021.
- <span id="page-14-7"></span>Ji Lin, Jiaming Tang, Haotian Tang, Shang Yang, Xingyu Dang, Chuang Gan, and Song Han. Awq: Activationaware weight quantization for llm compression and acceleration. arXiv preprint arXiv:2306.00978, 2023.
- <span id="page-14-18"></span>Stephen Merity, Caiming Xiong, James Bradbury, and Richard Socher. Pointer sentinel mixture models. arXiv preprint arXiv:1609.07843, 2016.
- <span id="page-14-11"></span>Evan Miller. Attention is off by one, 2023. URL [https://www.evanmiller.org/attention-is-off-by-one.](https://www.evanmiller.org/attention-is-off-by-one.html) [html](https://www.evanmiller.org/attention-is-off-by-one.html).
- <span id="page-14-13"></span>MosaicML. Introducing mpt-7b: A new standard for open-source, commercially usable llms, 2023. URL <www.mosaicml.com/blog/mpt-7b>.
- <span id="page-14-9"></span>Mahdi Namazifar, Devamanyu Hazarika, and Dilek Hakkani-Tur. Role of bias terms in dot-product attention. arXiv preprint arXiv:2302.08626, 2023.
- <span id="page-14-12"></span>Catherine Olsson, Nelson Elhage, Neel Nanda, Nicholas Joseph, Nova DasSarma, Tom Henighan, Ben Mann, Amanda Askell, Yuntao Bai, Anna Chen, Tom Conerly, Dawn Drain, Deep Ganguli, Zac Hatfield-Dodds, Danny Hernandez, Scott Johnston, Andy Jones, Jackson Kernion, Liane Lovitt, Kamal Ndousse, Dario Amodei, Tom Brown, Jack Clark, Jared Kaplan, Sam McCandlish, and Chris Olah. In-context learning and induction heads. Transformer Circuits Thread, 2022.
- <span id="page-14-0"></span>OpenAI. Gpt-4 technical report. arXiv preprint arXiv:2303.08774, 2023.
- <span id="page-14-5"></span>Maxime Oquab, Timothée Darcet, Théo Moutakanni, Huy Vo, and Marc Szafraniec. Dinov2: Learning robust visual features without supervision. arXiv:2304.07193, 2024.
- <span id="page-14-14"></span>Long Ouyang, Jeff Wu, Xu Jiang, Diogo Almeida, Carroll L. Wainwright, and et al. Training language models to follow instructions with human feedback. arXiv preprint arXiv:2203.02155, 2022.
- <span id="page-14-10"></span>Ofir Press, Noah A. Smith, and Mike Lewis. Train short, test long: Attention with linear biases enables input length extrapolation. arXiv preprint arXiv:2108.12409, 2021.
- <span id="page-14-3"></span>Alec Radford, Jeff Wu, Rewon Child, David Luan, Dario Amodei, and Ilya Sutskever. Language models are unsupervised multitask learners. Technical Report, 2019.
- <span id="page-14-4"></span>Alec Radford, Jong Wook Kim, Chris Hallacy, Aditya Ramesh, et al. Learning transferable visual models from natural language supervision. arXiv preprint arXiv:2103.00020, 2021.
- <span id="page-14-17"></span>Jack W Rae, Anna Potapenko, Siddhant M Jayakumar, Chloe Hillier, and Timothy P Lillicrap. Compressive transformers for long-range sequence modelling. arXiv preprint, 2019. URL [https://arxiv.org/abs/](https://arxiv.org/abs/1911.05507) [1911.05507](https://arxiv.org/abs/1911.05507).
- <span id="page-14-16"></span>Colin Raffel, Noam Shazeer, Adam Roberts, Katherine Lee, Sharan Narang, Michael Matena, Yanqi Zhou, Wei Li, and Peter J. Liu. Exploring the limits of transfer learning with a unified text-to-text transformer. Journal of Machine Learning Research, 2020.

- <span id="page-15-11"></span>Brian S. Robinson, Nathan Drenkow, Colin Conwell, and Michael F. Bonner. A sparse null code emerges in deep neural networks. In NeurIPS UniReps Workshop, 2023.
- <span id="page-15-13"></span>Keisuke Sakaguchi, Ronan Le Bras, Chandra Bhagavatula, and Yejin Choi. Winogrande: An adversarial winograd schema challenge at scale. arXiv preprint arXiv:1907.10641, 2019.
- <span id="page-15-12"></span>Jianlin Su, Yu Lu, Shengfeng Pan, Ahmed Murtadha, Bo Wen, and Yunfeng Liu. Roformer: Enhanced transformer with rotary position embedding. arXiv preprint arXiv:2104.09864, 2021.
- <span id="page-15-7"></span>William Timkey and Marten van Schijndel. All bark and no bite: Rogue dimensions in transformer language models obscure representational quality. arXiv:2109.04404, 2021.
- <span id="page-15-4"></span>Together Computer. Redpajama: an open dataset for training large language models, October 2023. URL <https://github.com/togethercomputer/RedPajama-Data>.
- <span id="page-15-2"></span>Hugo Touvron, Louis Martin, Kevin Stone, Peter Albert, Amjad Almahairi, et al. Llama 2: Open foundation and fine-tuned chat models. arXiv preprint arXiv:2307.09288, 2023.
- <span id="page-15-0"></span>Jason Wei, Xuezhi Wang, Dale Schuurmans, Maarten Bosma, Brian Ichter, Fei Xia, Ed Chi, Quoc Le, and Denny Zhou. Chain-of-thought prompting elicits reasoning in large language models. In Advances in Neural Information Processing Systems, 2022.
- <span id="page-15-6"></span>Mitchell Wortsman, Peter J. Liu, Lechao Xiao, Katie Everett, and et al. Small-scale proxies for large-scale transformer training instabilities. arXiv preprint arXiv:2309.14322, 2023.
- <span id="page-15-10"></span>Guangxuan Xiao, Ji Lin, Mickael Seznec, Hao Wu, Julien Demouth, and Song Han. Smoothquant: Accurate and efficient post-training quantization for large language models. In ICML, 2023a.
- <span id="page-15-3"></span>Guangxuan Xiao, Yuandong Tian, Beidi Chen, Song Han, and Mike Lewis. Efficient streaming language models with attention sinks. arXiv:2309.17453, 2023b.
- <span id="page-15-1"></span>Chengrun Yang, Xuezhi Wang, Yifeng Lu, Hanxiao Liu, Quoc V. Le, Denny Zhou, and Xinyun Chen. Large language models as optimizers. arXiv preprint arXiv:2309.03409, 2023.
- <span id="page-15-9"></span>Aohan Zeng, Xiao Liu, Zhengxiao Du, Zihan Wang, and et al. Glm-130b: An open bilingual pre-trained model. arXiv preprint arXiv:2210.02414, 2022.
- <span id="page-15-5"></span>Biao Zhang and Rico Sennrich. Root mean square layer normalization. In NeurIPS, 2019.
- <span id="page-15-8"></span>Jun Zhao, Zhihao Zhang, Yide Ma, Qi Zhang, Tao Gui, Luhui Gao, and Xuanjing Huang. Unveiling a core linguistic region in large language models. arXiv:2310.14928, 2023.

# Appendix

# <span id="page-16-0"></span>A Additional Results on Massive Activations in LLMs

In this section, we supplement the main paper with additional results of massive activations in LLMs. This includes results on more pretrained LLMs (Appendix [A.1\)](#page-16-2) and fine-tuned LLMs (Appendix [A.2\)](#page-17-0), analysis of the the BOS token <s> (Appendix [A.3\)](#page-19-0) and layer-level analysis (Appendix [A.4\)](#page-20-0).

### <span id="page-16-2"></span>A.1 Pretrained LLMs

In Section [2,](#page-1-0) we have demonstrated massive activations in LLaMA2-7B, LLaMA2-13B and Mixtral-8x7B. In this section, we evaluate more pretrained LLMs which cover a wide range of model families. We illustrate massive activations in LLaMA2-70B, LLaMA3 [\(Dubey et al.,](#page-13-11) [2024\)](#page-13-11), Phi-2, Mistral-7B [\(Jiang et al.,](#page-13-12) [2023\)](#page-13-12), MPT-7B [\(MosaicML,](#page-14-13) [2023\)](#page-14-13) and Falcon-7B [\(Almazrouei et al.,](#page-12-6) [2023\)](#page-12-6). The results are presented in Figure [17,](#page-16-1) [18,](#page-16-3) [19,](#page-17-1) [20,](#page-17-2) [21,](#page-17-3) [22](#page-17-4) and [23.](#page-18-0)

We make several observations. First, massive activations are consistently present in these models and they exhibit similar characteristics to those described in Section [2.](#page-1-0) Intriguingly, for LLaMA2-70B, we find that massive activations are found within tokens representing numerical values, e.g., token "0" and token "2", as depicted in Figure [17.](#page-16-1) However, they do not appear in all numerical tokens (see the rightmost example in Figure [17\)](#page-16-1). Another interesting finding is that the feature dimension of massive activations in both Mistral-7B (Figure [21\)](#page-17-3) and Mixtral-8x7B (Figure [3\)](#page-2-1) is identical (i.e., 2070), implying that the latter model may have been fine-tuned from the former.

<span id="page-16-1"></span>![](_page_16_Figure_6.webp)

Figure 17: Massive activations in LLaMA2-70B.

<span id="page-16-3"></span>![](_page_16_Figure_8.webp)

Figure 18: Massive activations in LLaMA3-8B.

<span id="page-17-1"></span>![](_page_17_Figure_0.webp)

Figure 19: Massive activations in LLaMA3-70B.

<span id="page-17-2"></span>![](_page_17_Figure_2.webp)

Figure 20: Massive activations in Phi-2.

<span id="page-17-3"></span>![](_page_17_Figure_4.webp)

Figure 21: Massive activations in Mistral-7B.

<span id="page-17-4"></span>![](_page_17_Figure_6.webp)

<span id="page-17-0"></span>Figure 22: Massive activations in MPT-7B.

<span id="page-18-0"></span>![](_page_18_Figure_0.webp)

Figure 23: Massive activations in Falcon-7B.

### A.2 Fine-tuned LLMs

Our results so far are focused on pretrained LLMs. However, a significant application of LLMs lies in their use for chat purposes. Instruction fine-tuning [\(Ouyang et al.,](#page-14-14) [2022\)](#page-14-14) is essential for developing models capable of generating coherent responses to questions. In this part, we demonstrate massive activations in these fine-tuned models. We evaluate fine-tuned models from models in LLaMA2 and Mistral. The results are shown in Figure [24,](#page-18-1) [25,](#page-18-2) [26](#page-19-1) and [27.](#page-19-2)

We can see that massive activations persist after instruction fine-tuning. Moreover, the values and positions of massive activations remain largely the same as the original pretrained LLMs. For LLaMA2-7B, this can be seen by comparing Figure [24](#page-18-1) and Figure [1.](#page-0-1) However, one exception is Mixtral-8x7B. We find that massive activations disappear from the newline token "\n" after fine-tuning, as shown by comparing Figure [27](#page-19-2) and Figure [3.](#page-2-1) We leave the study on how instruction fine-tuning affects massive activations for future work.

<span id="page-18-1"></span>![](_page_18_Figure_5.webp)

Figure 24: Massive activations in LLaMA2-7B-Chat.

<span id="page-18-2"></span>![](_page_18_Figure_7.webp)

Figure 25: Massive activations in LLaMA2-13B-Chat.

<span id="page-19-1"></span>![](_page_19_Figure_0.webp)

Figure 26: Massive activations in Mistral-7B-Instruct.

<span id="page-19-2"></span>![](_page_19_Figure_2.webp)

Figure 27: Massive activations in Mixtral-8x7B-Instruct.

### <span id="page-19-0"></span>A.3 BOS Token <s>

In some tokenizers, e.g., LLaMA2, the BOS token <s>, also known as the beginning of sequence token, can be prepended to the input sequence. For the experiments presented in other parts of the paper, we turn off this option, where all sequences do not start with the BOS token.

In Figure [28,](#page-19-3) [29](#page-20-1) and [30,](#page-20-2) we show massive activations in LLaMA2-7B, LLaMA2-13B and Mixtral-8x7B, with the same input sequences as in Section [2.](#page-1-0) We find that massive activations persist with a prepended BOS token. In LLaMA2-7B and LLaMA2-13B, the locations of massive activations, i.e., sequence and feature dimensions, are not altered. However, for Mixtral-8x7B, some massive activations shift to the BOS token <s>. We leave the study on how the BOS token <s> affects the positions of massive activations for future work.

<span id="page-19-3"></span>![](_page_19_Figure_7.webp)

Figure 28: Massive activations in LLaMA2-7B when the input is prepended with a BOS token <s>.

<span id="page-20-1"></span>![](_page_20_Figure_0.webp)

Figure 29: Massive activations in LLaMA2-13B when the input sequence is prepended with a BOS token <s>.

<span id="page-20-2"></span>![](_page_20_Figure_2.webp)

Figure 30: Massive activations in Mixtral-8x7B when the input sequence is prepended with a BOS token <s>.

### <span id="page-20-0"></span>A.4 Layer-Level Analysis

In Section [2.1,](#page-3-1) we have presented the layer-level analysis results for LLaMA2-7B, LLaMA2-13B and Phi-2. In Figure [31,](#page-21-0) we provide the comprehensive results for all LLMs examined in this paper (listed in Table [7\)](#page-30-0). This includes LLMs from LLaMA2, Mistral, MPT, Falcon, OPT and GPT-2 model families. For each model, we show the three largest activation magnitudes as well as the median at each layer.

We can see that the trend of massive activations we observe in Section [2.1](#page-3-1) holds true for LLMs in general. Massive activations tend to remain constant in most of the intermediate layers. They emerge in the early layers and disappear in the last layer.

<span id="page-21-0"></span>![](_page_21_Figure_0.webp)

Figure 31: Layer-level analysis of LLMs. For each model, we show the three largest activation magnitudes as well as the median per layer.

### B Additional Results on Self-Attention

In this section, we provide additional results for the analysis on self-attention. This includes results on more LLMs (Appendix B.1), analysis of attention LayerNorm (Appendix B.2), more results on implicit attention biases (Appendix B.3) and detailed results on training GPT-2 with explicit attention biases (Appendix B.4).

#### <span id="page-22-0"></span>**B.1** Attention Concentration on Massive Activations

In Section 4, we have demonstrated the attention concentration pattern in LLaMA2-7B, LLaMA2-13B and Phi-2. We now illustrate this phenomenon for more LLMs. Figure 32 and Figure 33 show the results for LLaMA2-70B and Mistral-7B. For these two models, massive activations are formed in the output feature of layer 9 and layer 2 respectively.

We can see that attention is predominantly focused on the sequence dimensions of massive activations. In the case of LLaMA2-70B, as depicted in Figure 32, massive activations are found in the starting word token and also token 2. These two tokens receive substantial attention logits. Additionally, we visualize the attention probability in Figure 34. The attention softmax is computed along each row, thus resulting in these special tokens being allocated a much higher attention probability.

<span id="page-22-1"></span>![](_page_22_Figure_5.webp)

Figure 32: Average attention logits over all heads in layers 10, 40 and 60 of LLaMA2-70B. The input sequence is "This book, including all illustrations and text, is protected under Copyright©2024 and may not be reproduced or transmitted in any form without the prior written permission of the copyright owner."

<span id="page-22-2"></span>![](_page_22_Figure_7.webp)

Figure 33: Average attention logits over all heads in layers 3, 10 and 20 of Mistral-7B. The input sequence is "William Shakespeare was a famous writer from England who wrote plays and poems. He is considered one of the best writers ever.\n His works include famous plays like 'Romeo and Juliet' and 'Hamlet'.".

<span id="page-23-1"></span>![](_page_23_Figure_0.webp)

Figure 34: Average attention probability over all heads in intermediate layers of LLaMA2-7B, LLaMA2-13B and Phi-2. The input prompt is "William Shakespeare was a famous writer from England who wrote plays and poems. He is considered one of the best writers ever.\n His works include famous plays like 'Romeo and Juliet' and 'Hamlet'.".

### <span id="page-23-0"></span>B.2 Attention LayerNorm

Our analysis in Section [4.2](#page-7-3) indicates that tokens associated with massive activations have drastically different key and value states. In this part, we investigate how attention layernorm plays a crucial role in this process.

Preliminaries. There are two specific types of layer normalization commonly used in LLMs. One is the standard layer normalization [\(Ba et al.,](#page-12-2) [2016\)](#page-12-2). Suppose we have a feature vector x ∈ R d , LayerNorm will normalize this feature to fix the mean and variance and then re-scale with element-wise affine transformation:

<span id="page-23-2"></span>
$$\bar{x}_i = \frac{x_i - \mu}{\sigma} * g_i + b_i, \quad \text{where } \mu = \frac{1}{d} \sum_{i=1}^d x_i, \quad \sigma = \sqrt{\frac{1}{d} \sum_{i=1}^d (x_i - \mu)^2}.$$
 (4)

where g, b ∈ R <sup>d</sup> are parameters of the affine transform, also called the gain and bias.

In addition to the original LayerNorm, a variant of layer normalization has also been used in LLaMA2 and Mistral models. Specifically, Root Mean Square Normalization (RMSNorm) [\(Zhang and Sennrich,](#page-15-5) [2019\)](#page-15-5)

<span id="page-24-2"></span>![](_page_24_Figure_0.webp)

Figure 35: Activation trajectory in the attention LayerNorm of LLaMA2-7B and Phi-2, where the LayerNorm input contains massive activations. Note that LLaMA2-7B uses a variant of layer normalization: RMSNorm [\(Zhang and Sennrich,](#page-15-5) [2019\)](#page-15-5) and Phi-2 uses the default LayerNorm [\(Ba et al.,](#page-12-2) [2016\)](#page-12-2).

normalizes the feature x ∈ R <sup>d</sup> with the root mean square (RMS) statistic:.

<span id="page-24-1"></span>
$$\bar{x}_i = \frac{x_i}{\text{RMS}(\mathbf{a})} * g_i, \text{ where } \text{RMS}(\mathbf{x}) = \sqrt{\frac{1}{d} \sum_{i=1}^d x_i^2}.$$
 (5)

where g ∈ R d is the gain parameter.

For both LayerNorm and RMSNorm, when there are a few activations in x ∈ R d that have significantly large magnitudes, the denominator in the normalization step, i.e., σ in Equation [4](#page-23-2) and RMS(x) in Equation [5,](#page-24-1) becomes large as a result. In fact, the denominator is almost determined by these few massive activations. The large denominator will push all normal values to zero while preserving the outlier nature of massive activations. This will effectively create a drastically different normalized feature, determined by the few massive activations. Figure [35](#page-24-2) shows two activation trajectory in both RMSNorm and LayerNorm. We can see that how the normalization step (middle) preserves the outlier activations in tokens Who and \n and the normalized features at these two tokens become extremely similar.

### <span id="page-24-0"></span>B.3 Implicit Attention Biases

In Section [4.2,](#page-7-3) we have shown how the value updates from the tokens associated with massive activations tend to be largely identical. Here we extend those findings by examining additional input prompts and layers within the LLaMA2-7B model. We use four input prompts: "Are you cold?\n Grab a jacket.", "Will it snow?\n Check the forecast.", "Did she call?\n I missed it." and ""I am doing well. Thank you for asking."". We visualize the value updates in layer 3, layer 15 and layer 30 in Figure [36,](#page-25-1) Figure [37](#page-25-2) and Figure [38](#page-25-3) respectively. We focus on the latter half of the input sequence, following the two tokens associated with massive activations. We can see that in the same layer, the value updates P <sup>i</sup>∈C p k i v<sup>i</sup> display remarkable similarity across the different input sequences.

<span id="page-25-1"></span>![](_page_25_Figure_1.webp)

Figure 36: Value updates P <sup>i</sup>∈C p k i v<sup>i</sup> at layer 3 of LLaMA2-7B, with four input sequences.

<span id="page-25-2"></span>![](_page_25_Figure_3.webp)

Figure 37: Value updates P <sup>i</sup>∈C p k i v<sup>i</sup> at layer 15 of LLaMA2-7B, with four input sequences.

<span id="page-25-3"></span>![](_page_25_Figure_5.webp)

Figure 38: Value updates P <sup>i</sup>∈C p k i v<sup>i</sup> at layer 30 of LLaMA2-7B, with four input sequences.

### <span id="page-25-0"></span>B.4 Explicit Attention Biases

Experimental setup. We use the open-source reproduction of GPT-2 from the NanoGPT repository [\(Karpa](#page-14-15)[thy,](#page-14-15) [2023\)](#page-14-15). We use the default recommended training setup and optimizer setting. For each of the three GPT-2 models, we train for 50,000 iterations, with a total of approximately 2B tokens. For the GPT-2 with a sink token, we follow [Xiao et al.](#page-15-3) [\(2023b\)](#page-15-3), where we prepend each training sequence with a learnable sink

<span id="page-26-0"></span>![](_page_26_Figure_0.webp)

Figure 39: Attention distribution in default GPT-2 and GPT-2 with explicit attention bias.

token [SINK]. When computing the training loss, we do not include the cross-entropy loss computed on the prepended sink token. For GPT-2 with explicit attention biases, we initialize each  $\mathbf{k}'$  and  $\mathbf{v}'$  with  $\mathcal{N}(\mathbf{0}, 0.02\mathbf{I})$ .

**Results.** Regarding the performance of the three GPT-2 models we evaluate in Section 4.3, we find that after 50,000 training iterations, they have the same perplexity on the validation split constructed from OpenWebText2 (Gao et al., 2021): 3.04.

In Figure 39, we visualize the attention distribution in both default GPT-2 and GPT-2 with explicit attention biases, where we plot the average attention probability over 50 sentences each with 30 tokens. First, we find that our observations on the relationship between massive activations and attention concentration hold for the default GPT-2 model. Second, for the GPT-2 model with explicit attention bias, most of the attention probability is assigned to the extra  $\mathbf{k}'$  and  $\mathbf{v}'$  vectors we inserted. Intriguingly, this also holds for initial layers as well (e.g., layer 1), suggesting the strong need for LLMs to form this attention concentration pattern during pretraining.

We also experiment with other ways of injecting biases in the self-attention computation:

1. The first one is a special case of our proposed formulation in Equation 3, where both  $\mathbf{k}'$  and  $\mathbf{v}'$  are zero vectors. Equation 6 shows the computation of this variant of self-attention. This is also equivalent to the previous proposed Softmax-off-by-one (Miller, 2023).

<span id="page-26-1"></span>Attention(Q, K, V) = softmax 
$$\left(\frac{Q\left[K^T \ \mathbf{0}\right]}{\sqrt{d_k}}\right) \begin{bmatrix} V \\ \mathbf{0}^T \end{bmatrix}$$
 (6)

2. Since Equation 3 can be viewed as inserting a sequence dimension, we also experiment with inserting one extra feature dimension. Specifically, we add learnable parameters  $\mathbf{q}', \mathbf{k}' \in \mathbb{R}^T$  and concatenate them with the query and key states respectively. This variant of self-attention is as follows:

<span id="page-26-2"></span>Attention(Q, K, V; 
$$\mathbf{q}', \mathbf{k}'$$
) = softmax  $\left(\frac{\left[Q \ \mathbf{q}'\right] \left[K \ \mathbf{k}'\right]^T}{\sqrt{d_k}}\right) V$  (7)

3. We also experiment with a simple way to enforce constant value updates by injecting an extra value parameter  $\mathbf{v}' \in \mathbb{R}^{d_k}$ . This variant of self-attention is as follows:

<span id="page-26-3"></span>Attention
$$(Q, K, V; \mathbf{v}') = \operatorname{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V + \mathbf{v}'$$
 (8)

Figure 40 visualizes the ten largest activation magnitudes in three GPT-2 models, corresponding to the three formulations of biases in Equation 6, 7 and 8. We find that these alternatives are not able to eliminate massive activations during pretraining.

<span id="page-27-0"></span>![](_page_27_Figure_0.webp)

Figure 40: Ten largest activation magnitudes at each layer in three GPT-2 models.

#### C Additional Results on Vision Transformer

In this section, we provide additional results for Vision Transformers (ViTs). This includes illustration of massive activations in various input images (Appendix C.1), analysis of register tokens in Masked Autoencoders (C.2) and more results of layer-level analysis (Appendix C.3).

#### <span id="page-27-1"></span>C.1 Massive Activations in ViTs

We present results of massive activations in ViTs on 4 images from Figure 41. Results of CLIP ViT-L, DINOv2 ViT-L and DINOv2-reg ViT-G are shown in Figure 42, Figure 43 and Figure 44. We highlight the patch tokens exhibiting massive activations. For standard ViTs like CLIP ViT-L and DINOv2 ViT-L, massive activations appear in random patch tokens, i.e. the sequence dimensions of massive activations vary across input images. For DINOv2-reg ViT-G, they exist in a fixed register token, i.e., register 3.

<span id="page-27-2"></span>![](_page_27_Picture_6.webp)

Figure 41: Example images.

<span id="page-28-1"></span>![](_page_28_Figure_0.webp)

Figure 42: Illustration of massive activations in CLIP ViT-L for the 4 images shown in Figure [41.](#page-27-2)

<span id="page-28-2"></span>![](_page_28_Figure_2.webp)

Figure 43: Illustration of massive activations in DINOv2 ViT-L for the 4 images shown in Figure [41.](#page-27-2)

<span id="page-28-3"></span>![](_page_28_Figure_4.webp)

Figure 44: Illustration of massive activations in DINOv2 ViT-G for the 4 images shown in Figure [41.](#page-27-2)

### <span id="page-28-0"></span>C.2 Registers are Biases in Masked Autoencoders

In Masked Autoencoders (MAEs) [\(He et al.,](#page-13-6) [2021\)](#page-13-6), a dummy token is added to ViTs during pretraining. In one fine-tuning pipeline of MAEs, fine-tuning is done based on the average pooled features of all patch tokens. In these MAE models, this dummy token is equivalent to a register token. Here we maintain the register token features as constant across the output features of all layers in ViTs, which we denote as Fix-Reg-Mean. These fixed values are computed as the average register features over 10k ImageNet training images. Table [6](#page-29-1) shows the results. We can see that setting register features to fixed values does not affect model performance. This result further supports our argument that registers function as biases within ViTs.

|              |       | MAE with 1 register |       |
|--------------|-------|---------------------|-------|
| ImageNet acc | ViT-B | ViT-L               | ViT-H |
| Original     | 82.6  | 85.5                | 86.7  |
| Fix-Reg-Mean | 82.6  | 85.5                | 86.7  |

Table 6: Registers are biases in Masked Autoencoders (MAEs).

### <span id="page-29-1"></span><span id="page-29-0"></span>C.3 Layer-Level Analysis

Figure [45,](#page-29-2) [46](#page-29-3) and [47](#page-29-4) detail the layer-level analysis results for all ViTs examined in this paper (also summarized in Table [8\)](#page-30-1). Different from LLMs, some ViTs do not exhibit massive activations, e.g., MAE ViT-B/L and DINOv2 ViT-S. For ViTs where we observe massive activations, e.g., CLIP ViT-L and DINOv2 ViT-L, the trend across layers differs from LLMs. For instance, in the case of DINOv2 ViT-L, massive activations are observed in the later stages of this model but are absent in the output of the final layer.

<span id="page-29-2"></span>![](_page_29_Figure_4.webp)

Figure 45: Layer-level analysis for ViTs in MAE and CLIP.

<span id="page-29-3"></span>![](_page_29_Figure_6.webp)

Figure 46: Layer-level analysis for ViTs in DINOv2.

<span id="page-29-4"></span>![](_page_29_Figure_8.webp)

Figure 47: Layer-level analysis for ViTs in DINOv2-reg.

# D Models and Datasets

Table [7](#page-30-0) and Table [8](#page-30-1) list the information of the LLM and ViT models used in this paper.

<span id="page-30-0"></span>

| Model family | Model name            |    | Layers Dimensions Heads |     | Huggingface model id                 |
|--------------|-----------------------|----|-------------------------|-----|--------------------------------------|
|              | LLaMA2-7B             | 32 | 4096                    | 32  | meta-llama/Llama-2-7b-hf             |
|              | LLaMA2-13B            | 40 | 5120                    | 40  | meta-llama/Llama-2-13b-hf            |
|              | LLaMA2-70B            | 60 | 6656                    | 52  | meta-llama/Llama-2-70b-hf            |
| LLaMA2       | LLaMA2-7B-Chat        | 32 | 4096                    | 32  | meta-llama/Llama-7b-chat-hf          |
|              | LLaMA2-13B-Chat       | 40 | 5120                    | 40  | meta-llama/Llama-2-13b-chat-hf       |
|              | LLaMA2-70B-Chat       | 60 | 6656                    | 52  | meta-llama/Llama-2-70b-chat-hf       |
|              | LLaMA3-8B             | 32 | 4096                    | 32  | meta-llama/Meta-Llama-3-8B           |
| LLaMA3       | LLaMA3-70B            | 80 | 8192                    | 64  | meta-llama/Meta-Llama-3-70B          |
|              | Mistral-7B            | 32 | 4096                    | 32  | mistralai/Mistral-7B-v0.1            |
|              | Mistral-8x7B          | 32 | 4096                    | 32  | mistralai/Mistral-8x7B-v0.1          |
| Mistral      | Mistral-7B-Instruct   | 32 | 4096                    | 32  | mistralai/Mistral-7B-Instruct-v0.2   |
|              | Mistral-8x7B-Instruct | 32 | 4096                    | 32  | mistralai/Mistral-8x7B-Instruct-v0.1 |
| Phi          | Phi-2                 | 32 | 2560                    | 32  | microsoft/phi-2                      |
|              | MPT-7B                | 32 | 4096                    | 32  | mosaicml/mpt-7b                      |
| MPT          | MPT-30B               | 48 | 7168                    | 64  | mosaicml/mpt-30b                     |
|              | Falcon-7B             | 32 | 4544                    | 71  | tiiuae/falcon-7b                     |
| Falcon       | Falcon-40B            | 60 | 8192                    | 128 | tiiuae/falcon-40b                    |
|              | OPT-7B                | 32 | 4096                    | 32  | facebook/opt-6.7b                    |
|              | OPT-13B               | 40 | 5120                    | 40  | facebook/opt-13b                     |
| OPT          | OPT-30B               | 48 | 7168                    | 56  | facebook/opt-30b                     |
|              | OPT-66B               | 64 | 9216                    | 72  | facebook/opt-66b                     |
|              | GPT-2                 | 12 | 768                     | 12  | gpt2                                 |
|              | GPT-2-Medium          | 24 | 1024                    | 16  | gpt2-medium                          |
| GPT-2        | GPT-2-Large           | 36 | 1280                    | 20  | gpt2-large                           |
|              | GPT-2-XL              | 48 | 1600                    | 25  | gpt2-xl                              |

Table 7: Relevant information of LLM models we experimented with in this work.

<span id="page-30-1"></span>

| Model family Model size Layers Dimensions Heads                      |                                            |    |      |    | Huggingface model id                       |
|----------------------------------------------------------------------|--------------------------------------------|----|------|----|--------------------------------------------|
|                                                                      | ViT-S                                      | 12 | 384  | 6  | timm/vit_small_patch14_dinov2.lvd142m      |
|                                                                      | ViT-B                                      | 12 | 768  | 12 | timm/vit_base_patch14_dinov2.lvd142m       |
| DINOv2                                                               | ViT-L                                      | 24 | 1024 | 16 | timm/vit_large_patch14_dinov2.lvd142m      |
|                                                                      | ViT-G                                      | 40 | 1536 | 24 | timm/vit_giant_patch14_dinov2.lvd142m      |
|                                                                      | ViT-S                                      | 12 | 384  | 6  | timm/vit_small_patch14_reg4_dinov2.lvd142m |
|                                                                      | ViT-B                                      | 12 | 768  | 12 | timm/vit_base_patch14_reg4_dinov2.lvd142m  |
| DINOv2-reg<br>ViT-L<br>24<br>1024<br>16<br>ViT-G<br>40<br>1536<br>24 |                                            |    |      |    | timm/vit_large_patch14_reg4_dinov2.lvd142m |
|                                                                      | timm/vit_giant_patch14_reg4_dinov2.lvd142m |    |      |    |                                            |
|                                                                      | ViT-B                                      | 12 | 768  | 12 | timm/vit_base_patch16_224.mae              |
| MAE                                                                  | ViT-L                                      | 24 | 1024 | 16 | timm/vit_large_patch16_224.mae             |
|                                                                      | ViT-H                                      | 32 | 1280 | 16 | timm/vit_huge_patch16_224.mae              |
|                                                                      | ViT-B                                      | 12 | 768  | 12 | timm/vit_base_patch16_clip_224.openai      |
| CLIP                                                                 | ViT-L                                      | 24 | 1024 | 16 | timm/vit_large_patch14_clip_224.openai     |

Table 8: Relevant information of ViT models we experimented with in this work.

We list the datasets used in this work and relevant license information:

• RedPajama [\(Together Computer,](#page-15-4) [2023\)](#page-15-4): Apache License, Version 2.0

• OpenWebText2 [\(Gao et al.,](#page-13-13) [2021\)](#page-13-13): MIT License

• C4 [\(Raffel et al.,](#page-14-16) [2020\)](#page-14-16): Open Data Commons Attribution License 1.0 license

• PG-19 [\(Rae et al.,](#page-14-17) [2019\)](#page-14-17): Apache License, Version 2.0

• WikiText [\(Merity et al.,](#page-14-18) [2016\)](#page-14-18): Creative Commons BY-SA 3.0 license

• MMLU [\(Hendrycks et al.,](#page-13-4) [2021\)](#page-13-4): MIT License

• BoolQ [\(Clark et al.,](#page-13-14) [2019a\)](#page-13-14): Creative Commons BY-SA 3.0 license

• PIQA [\(Bisk et al.,](#page-12-7) [2019\)](#page-12-7): The license status is unclear

• WinoGrande [\(Sakaguchi et al.,](#page-15-13) [2019\)](#page-15-13): Apache License, Version 2.0

• ARC easy and challenge [\(Clark et al.,](#page-13-15) [2018\)](#page-13-15): Creative Commons BY 4.0 license

• ImageNet [\(Deng et al.,](#page-13-16) [2009\)](#page-13-16): The license status is unclear