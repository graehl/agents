**Source:** *Beyond Outliers: A Study of Optimizers Under Quantization* — [PDF](https://arxiv.org/pdf/2509.23500) · [arXiv](https://arxiv.org/abs/2509.23500)

# BEYOND OUTLIERS: A STUDY OF OPTIMIZERS UNDER QUANTIZATION

Georgios Vlassis∗ ETH Zurich gvlassis@ethz.ch Saleh Ashkboos∗ ETH Zurich

saleh.ashkboos@inf.ethz.ch

Alexandra Volkova ISTA avolkova@ist.ac.at Torsten Hoefler ETH Zurich htor@ethz.ch Dan Alistarh ISTA & Red Hat AI

dan.alistarh@ist.ac.at

# ABSTRACT

As new optimizers gain traction and model quantization becomes standard for efficient deployment, a key question arises: *how does the choice of optimizer affect model performance in the presence of quantization?* Despite progress in both areas, systematic evidence on optimizer–quantization interactions remains limited. To fill this gap, we study the impact of optimizer choice on model robustness under quantization, considering both post-training quantization (PTQ), and quantization-aware training (QAT). We first train full-precision models, ranging from 50M to 1.5B parameters, with six optimizers, to explore the hyperparameter landscape, and establish well-tuned baselines. We then apply PTQ to evaluate how model performance degrades when trained with different optimizers. We find that outlier-related metrics, such as the *max-to-mean* ratio (MMR) and Kurtosis, fail to predict the PTQ performance across different optimizers. We show analytically that this is due to the MMR capturing only isolated layer errors, while ignoring how quantization errors accumulate and propagate through the network. To study the QAT degradation, we train quantized models from scratch and compare them to our original-precision baselines. We find that optimizers performing well in the original pretraining setup may not remain optimal under QAT, and that models trained with Shampoo show the lowest accuracy degradation. Finally, we derive scaling laws for quantization-aware training under different optimizers, showing that Shampoo achieves the highest *parameter efficiency* of all tested optimizers.

# 1 INTRODUCTION

Large language models (LLMs) based on the Generative Pretrained Transformer (GPT) architecture have billions of parameters, and this number continues to grow, making both training and deployment increasingly challenging. Quantization is a common technique to make the training and deployment of large-scale neural networks more efficient. In general, LLM quantization can be categorized into two types: Post-Training Quantization (PTQ), where a model is trained in full precision and then quantized, and Quantization-Aware Training (QAT), where quantization is incorporated directly during training. The effectiveness of both methods ultimately depends on how well models can maintain accuracy in the face of quantization-induced degradation.

Post-training quantization (PTQ) is one of the most important techniques to address the challenges of LLM deployment. To accelerate the inference, both weights and inputs (also known as "activation") are quantized, enabling most computations to be performed in low precision. This technique is known as joint quantization [\(Ashkboos et al.,](#page-10-0) [2024;](#page-10-0) [2023;](#page-10-1) [Xiao et al.,](#page-12-0) [2023;](#page-12-0) [Liu et al.,](#page-11-0) [2024\)](#page-11-0). Several studies [\(Wei et al.,](#page-11-1) [2022;](#page-11-1) [Bondarenko et al.,](#page-10-2) [2023\)](#page-10-2) have shown that joint quantization is challenging due to the presence of outlier features (or OF) in the input matrices. To mitigate OF, various approaches have been proposed, such as reducing kurtosis [\(Nrusimha et al.,](#page-11-2) [2024;](#page-11-2) [Akhondzadeh et al.,](#page-10-3)

<sup>∗</sup>Equal contribution.

<span id="page-1-0"></span>![](_page_1_Figure_0.webp)

![](_page_1_Figure_1.webp)

![](_page_1_Figure_2.webp)

Figure 1: Accuracy correlation with different metrics for the 760M model. Traditional outlier-sensitive metrics like MMR (**Left**) and kurtosis (**Center**) show little to no correlation (measured by  $\rho$ ) with model accuracy, whereas our proposed metric (**Right**) correlates strongly with the model's zero-shot performance. MMR and kurtosis are computed row-wise, on the output of the last transformer block.

2025) or the Max-Median Ratio (MMR) (He et al., 2024) prior to PTQ, often through techniques like rotations (Ashkboos et al., 2024) or architectural modifications (He et al., 2024). However, it remains unclear how the optimization process during pretraining affects the presence of such outlier features in the resulting model.

Quantization-aware training (QAT) is another important technique for reducing the deployment cost of large language models (LLMs). Unlike post-training quantization, QAT applies quantization during training, allowing the model to adapt to low-precision computations (Panferov et al., 2025a; Ashkboos et al., 2025; Xi et al., 2024). Typically, the forward pass is quantized while the backward pass remains in high precision, with the gradient of the rounding function estimated using the Straight-Through Estimator (Bengio et al., 2013). Most existing works adopt the same optimization process as in full-precision training, and AdamW remains the most commonly used optimizer. Yet, the impact of using different optimizers on the final performance of QAT remains unclear.

Over the last decade, Adam (Kingma & Ba, 2015) and AdamW (Loshchilov & Hutter, 2017) have become the default optimizers for LLM training due to their simplicity and stability. At the same time, several alternative optimizers, such as PSGD (Li, 2015), Shampoo (Gupta et al., 2018), Muon (Jordan, 2024), SOAP (Vyas et al., 2025), and Scion (Pethick et al., 2025), have been proposed. Recently, concurrent studies (Wen et al., 2025; Semenov et al., 2025) have benchmarked optimizers in practice by training models with different hyperparameter settings to evaluate their empirical benefits. These studies are restricted to high-precision models, and despite advances in both optimization and quantization techniques, their interaction remains underexplored.

In this work, we investigate the gap between optimization and quantization of LLMs for efficient deployment. For post-training quantization (PTQ), we investigate the question: "Do two models with the same validation loss but trained with different optimizers perform similarly under PTQ?" To answer this, we train the same model to the same validation loss using different optimizers and compare the accuracy drop after quantization. We then evaluate the impact of different optimizers during quantization-aware training (QAT), asking: "How sensitive is QAT to the choice of optimizer—does the optimizer that performs best in full precision maintain its advantage under QAT?" Finally, we explore "How well do our findings transfer to larger models?" and provide a scaling law for QAT performance across different optimizers. Our contributions are as follows:

- 1. We present the first systematic study of the interaction between optimization and quantization, by training models ranging from 50M to 1.5B parameters with six different optimizers, and evaluating full-precision training (FP), post-training quantization (PTQ), and quantization-aware training (QAT) schemes.
- 2. For FP training, we sweep over different hyperparameters for each optimizer–model combination, and train each using the Chinchilla-optimal data-to-model ratio. We find that Muon outperforms other optimizers across nearly all model sizes.
- 3. For PTQ, we find that full-precision accuracy does not correlate with quantized recovery, nor with standard metrics of outlier quantification, challenging current understanding. Instead, we provide a first theoretical analysis of error propagation during quantization, and

- propose a new metric for predicting the accuracy of quantized models. In particular, we demonstrate that models trained with Shampoo are more robust to quantization.
- 4. For QAT, we again observe that optimizers performing best in full precision are not necessarily optimal under QAT. Among all optimizers, the model trained with Shampoo yields the lowest accuracy degradation compared to its high-precision counterpart in almost all of the model sizes. We further provide a scaling law for different optimizers under 4-bit QAT and show that Shampoo achieves the highest parameter efficiency, supporting the transferability of our results to larger scales.

# 2 BACKGROUND AND EXPERIMENTAL SETUP

In this section, we first present the model architecture used in our experiments and the optimizers applied during training. We then describe the hyperparameter tuning strategy employed in our experiments. Finally, we provide the training and evaluation details for both PTQ and QAT.

Model Architecture. We use the OLMo2 architecture [\(OLMo et al.,](#page-11-9) [2024\)](#page-11-9), which integrates several recent architectural improvements. In particular, OLMo2 combines no biases, rotary positional embeddings [\(Su et al.,](#page-11-10) [2024\)](#page-11-10), RMSNorm [\(Zhang & Sennrich,](#page-12-3) [2019\)](#page-12-3), reordered pre-normalization [\(Liu](#page-11-11) [et al.,](#page-11-11) [2022;](#page-11-11) [OLMo et al.,](#page-11-9) [2024\)](#page-11-9) and QKNorm [\(Henry et al.,](#page-10-10) [2020\)](#page-10-10). Our only modifications on top of OLMo2 are the tying of the input and output weights, and the use of the ReLU<sup>2</sup> activation function [\(So et al.,](#page-11-12) [2022\)](#page-11-12). We train models with 50M, 125M, 350M, 500M, 760M and 1.5B parameters, and we list the exact architectural details in Table [1.](#page-3-0)

Optimizers. We evaluate six optimizers. AdamW serves as the standard baseline for training LLMs. To capture curvature-aware methods, we include PSGD and Shampoo. In addition, we also consider Muon and Scion, as methods with motivations rooted in feature learning [\(Yang et al.,](#page-12-4) [2023\)](#page-12-4). Lastly, we include SOAP, which operates by rotating gradients from and to a different eigenspace. We provide a complete analysis of the computational complexity and memory overhead of each optimizer for a linear layer, with details provided in Appendix [A.5.](#page-17-0)

Experimental Setup and Hyper-parameter Protocol. As a full-precision baseline, we train models in BFloat16 with the following protocol for hyper-parameter selection:

- 1. Optimizer Parameters. We initialize each optimizer with hyperparameters recommended in its original paper and perform sequential one-dimensional sweeps to determine the optimal settings. These sweeps are conducted on the smallest 50M model, and the resulting configurations are applied across all experiments.
- 2. Learning Rate Selection. After fixing the optimizer hyperparameters, we sweep over eight different learning rate values and fully train each model–optimizer pair to find the optimal learning rate. For the 1.5B model, we select the optimal learning rate for each optimizer based on results from the 760M model, and then test four additional values (two higher and two lower) to identify the best learning rate. We train our 1.5B model using AdamW (as the baseline), Muon (the best-performing optimizer without quantization), and Shampoo (the most effective optimizer for preserving accuracy under quantization).

Datasets, Training Steps, and Evaluation Taks. We train all models on the ClimbMix dataset [\(Diao et al.,](#page-10-11) [2025\)](#page-10-11), a high-quality mixture of 400B tokens, following the Chinchilla training regime. For each model size, we define the Common Loss (or CL) as the lowest evaluation loss achieved by all optimizers using their best hyperparameters with at most a 20x token-to-parameter ratio. This CL checkpoint is then used for applying the PTQ scheme. For each model–optimizer pair, we select the best hyperparameters from high-precision experiments and perform quantized training with a fixed 20x token-to-parameter ratio. We evaluate our models on three standard zero-shot benchmarks that offer early signal: PIQA [\(Bisk et al.,](#page-10-12) [2020\)](#page-10-12), HellaSwag [\(Zellers et al.,](#page-12-5) [2019\)](#page-12-5), and ARC-Easy [\(Clark](#page-10-13) [et al.,](#page-10-13) [2018\)](#page-10-13). We report the average accuracy across these tasks. All evaluations are performed using the LM Evaluation Harness [\(Gao et al.,](#page-10-14) [2021\)](#page-10-14) with default parameter settings. We always use 8196 samples from the test set of ClimbMix dataset to calculate the statistics, each with 1024 tokens.

<span id="page-3-0"></span>

| Model | Exact Num. Parameters | Blocks (L) | Q heads | KV heads | Width (d) | Toks | Iters. | CL   |
|-------|-----------------------|------------|---------|----------|-----------|------|--------|------|
| 50M   | 49,748,760            | 4          | 6       | 2        | 768       | 1B   | 2,000  | 3.73 |
| 125M  | 121,813,686           | 6          | 9       | 3        | 1152      | 2B   | 4,000  | 3.32 |
| 350M  | 225,335,892           | 11         | 12      | 4        | 1536      | 6B   | 12,000 | 2.97 |
| 500M  | 477,024,972           | 17         | 12      | 4        | 1536      | 10B  | 20,000 | 2.80 |
| 760M  | 729,974,655           | 17         | 15      | 5        | 1920      | 14B  | 28,000 | 2.75 |
| 1.5B  | 1,489,423,554         | 25         | 18      | 6        | 2304      | 30B  | 60,000 | 2.57 |

Table 1: Training configurations used for our experiments. CL denotes the common loss, which is the lowest validation loss that all optimizers can achieve for a given model size and number of tokens (used for the PTQ experiments).

Quantization. We apply the *round-to-nearest-integer* scheme for PTQ experiments. For each tensor, every row is normalized by its largest magnitude value and then scaled by the largest representable number, a method known as *symmetric AbsMax row-wise quantization*. We use 4-bit quantization for both the weights and inputs of all linear layers, while keeping the remaining modules in their original precision. For QAT, we train our models using QuEST [\(Panferov et al.,](#page-11-13) [2025b\)](#page-11-13), a state-of-the-art stable quantization-aware training scheme for very low precisions (e.g., 4-bit). In the forward pass, QuEST applies the Hadamard transform to both the inputs and weights of linear layers, followed by the selection of an optimal clipping ratio to minimize MSE before quantization. During the backward pass, it masks gradients that deviate significantly from the clipping value. We keep the backward pass (and non-linear modules) in the original precision following standard QAT.

# 3 RESULTS AND ANALYSIS

In this section, we present our main results, analyses, and findings from the experiments. We begin with full-precision training, which serves as the baseline for our study and show that the outlierrelated metric MMR correlates with learning rates across different optimizers. Next, we report the results of post-training quantization (PTQ) and provide a theoretical analysis of error propagation using our ABC decomposition framework. Finally, we present the results of our quantization-aware training (QAT) experiments, along with the corresponding scaling laws.

# 3.1 FULL-PRECISION

Table [2](#page-3-1) shows the zero-shot accuracies of our (unquantized) models across different optimized learningrates. Except for the 50M and 125M models, Muon consistently outperforms other optimizers in zero-shot accuracy, aligning with the concurrent study of [Wen et al.](#page-12-2) [\(2025\)](#page-12-2). The performance gap widens for larger models (from 0.01% in the 350M to 1.03% in 1.5B model), indicating that Muon is the best optimizer in high precision, when hyperparameters are tuned. We provide additional results in Appendix [A.1.](#page-13-1)

<span id="page-3-1"></span>

| Optimizer | Model Size |       |       |       |       |       |  |
|-----------|------------|-------|-------|-------|-------|-------|--|
|           | 50M        | 125M  | 350M  | 500M  | 760M  | 1.5B  |  |
| AdamW     | 43.75      | 48.64 | 56.58 | 60.39 | 63.90 | 67.93 |  |
| Muon      | 45.03      | 49.62 | 58.08 | 61.86 | 64.63 | 69.19 |  |
| PSGD      | 45.08      | 49.95 | 55.99 | 60.85 | 61.47 | N/A   |  |
| Scion     | 45.41      | 49.83 | 57.53 | 61.68 | 63.82 | N/A   |  |
| Shampoo   | 44.81      | 49.53 | 56.51 | 61.03 | 63.05 | 68.16 |  |
| SOAP      | 45.73      | 50.24 | 58.07 | 61.34 | 62.27 | N/A   |  |

Table 2: Average zero-shot accuracy (↑) for the fullprecision models, trained with BFloat16. Results for the test loss, which show similar trends, can be found in Table [5.](#page-13-0)

We also investigate how varying the learning rate impacts both the validation loss and the max-tomedian ratio (MMR), which is used to study the outlier patterns, in Figure [2.](#page-4-0) Our analysis reveals a clear trend: increasing the learning rate consistently leads to higher MMR values, independent of the optimizer used. This suggests that larger learning rates tend to amplify the relative difference between the maximum and median value in the input tensor, potentially indicating larger outliers. Furthermore, across all optimizers in our experiments, Muon consistently achieves the lowest MMR. We provide results for other models in Appendix [A.1.](#page-13-1)

<span id="page-4-0"></span>![](_page_4_Figure_0.webp)

Figure 2: The effect of changing learning-rate  $\eta$  on the validation loss and MMR in different optimizers for 760M model. We average the MMR over the rows in the input tensor of the last linear layer (before head).

#### <span id="page-4-2"></span>3.2 Post-Training Quantization

In the previous section, we showed that models trained with different optimizers yield substantially different Max-to-Median Ratio (MMR) values. We would thus expect models with higher MMR (larger outlier features) to exhibit more severe degradation than networks with lower MMR. Here, we examine to what extent this intuition holds in practice. To facilitate comparison, we train all models to a common loss (CL), defined as the lowest validation loss achievable by all optimizers, given the same number of tokens. Since all the networks were trained to the same CL, the downstream performance before quantization is very similar. Hence, instead of measuring the performance degradation, we can equivalently look at the final downstream performance.

According to our results, presented in Table 3, the optimizer that consistently leads to the least degraded networks, at least for model sizes above 125M, is Shampoo. This is counter-intuitive, since Shampoo's networks are also characterized by the highest MMR. Following folklore knowledge, this would imply that it would deteriorate the most under quantization. Also noteworthy is the fact that optimizers with low MMR (e.g. Muon), that would be expected to perform near the top, show a significant *decline* in accuracy. Plotting the row-wise MMR of the output of the last transformer block against the average downstream accuracy after PTQ, as in Figure 1-left, reveals that the two metrics are uncorrelated. Changing the metric we use to quantify outliers from MMR to kurtosis, as in Figure 1-center, does not change the pattern.

To understand this discrepancy, we introduce a new metric, which not only correlates strongly with the PTQ performance, but also allows us to track the quantization error through the network, as well as decompose it into independent and interpretable terms.

**Theoretical analysis.** We start with a brief description of the setup for which our analysis works, and present a concise summary of the main results. A full derivation can be found in Section A.4.

We consider a Feed-Forward Network (FFN) with L modules  $f_{\ell}(\cdot)$ , for  $\ell \in \{1,\ldots,L\}$ . We denote the activations of the network with  $h_{\ell} \in \mathbb{R}^{n_{\ell}}$ , for which  $h_{\ell} = f_{\ell}(h_{\ell-1})$ , with  $h_0$  being the input of the network. Notably, this construction allows for any arbitrary transformation  $f_{\ell}(\cdot)$  (e.g. linear layers, convolutions, self-attention etc.), at any level of granularity.

<span id="page-4-1"></span>

| Optimizer | Model Size |       |       |       |       |       |  |  |
|-----------|------------|-------|-------|-------|-------|-------|--|--|
| - F       | 50M        | 125M  | 350M  | 500M  | 760M  | 1.5B  |  |  |
| AdamW     | 40.23      | 45.15 | 49.23 | 55.17 | 59.22 | 62.51 |  |  |
| Muon      | 41.88      | 45.23 | 47.42 | 50.60 | 50.00 | 47.75 |  |  |
| PSGD      | 42.69      | 47.39 | 50.09 | 54.01 | 52.11 | N/A   |  |  |
| Scion     | 42.44      | 46.04 | 49.80 | 52.14 | 53.74 | N/A   |  |  |
| Shampoo   | 40.84      | 45.68 | 53.93 | 55.65 | 59.26 | 63.88 |  |  |
| SOAP      | 43.36      | 46.35 | 49.08 | 50.91 | 46.22 | N/A   |  |  |

Table 3: Average zero-shot accuracy (↑) after we applied PTQ (row-wise W4A4) to the networks with the same common-loss (CL). The pre-quantization models used here have the same validation loss (which are shown in Table 1), and thus downstream performance. Thus, the post-quantization performance is indicative of the degradation due to quantization. The equivalent table for test loss is in Section A.2.

<span id="page-5-0"></span>![](_page_5_Figure_0.webp)

Figure 3: ABC decomposition for the 760M models. The x-axis shows the module index  $\ell$ . Here is the only exception where we use the truncated average (average after we ignore the top 1% of the values) as our summary statistic.  $\operatorname{Trunc}(R_{\ell})$  and  $\operatorname{Avg}(R_{\ell})$  only differ non-negligibly for a single intermediate layer for Shampoo, where a spike in  $\operatorname{Avg}(R_{\ell})$  would force us to use log-scale.

Now assume that we quantize the modules of the network. We can choose to quantize part or all of the modules, with any arbitrary PTQ scheme. If we denote the quantized modules with  $f_\ell^{\rm q}$ , the quantized activations become  $\boldsymbol{h}_\ell^{\rm q} = f_\ell^{\rm q}(\boldsymbol{h}_{\ell-1}^{\rm q})$ . Thus, there is both a change in the input, from  $\boldsymbol{h}_{\ell-1}$  to  $\boldsymbol{h}_{\ell-1}^{\rm q}$ , as well as a change in the function, from  $f_\ell(\cdot)$  to  $f_\ell^{\rm q}(\cdot)$ . The change in the input  $\boldsymbol{h}_{\ell-1}$  comes from the propagation of the quantization error through the previous  $(\ell-1)$  modules, while the change in the function  $f_\ell(\cdot)$  is the newly introduced layerwise perturbation.

We aim to precisely quantify these changes. To do so, we study the difference in the activations  $\Delta h_{\ell} := h_{\ell}^{\mathrm{q}} - h_{\ell}$ . We prove (Section A.4) that this difference can be written as  $\Delta h_{\ell} = a_{\ell} + b_{\ell}$ , with:

$$\boldsymbol{a}_{\ell} \coloneqq \frac{\overbrace{\left(f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) - f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1})\right) + \left(f_{\ell}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1})\right)}^{\mathrm{Change in the input under } f_{\ell}(\cdot)}}{2},$$

$$\boldsymbol{b}_{\ell} \coloneqq \frac{\overbrace{\left(f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}})\right) + \left(f_{\ell}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1})\right)}^{\mathrm{Change in the function under } \boldsymbol{h}_{\ell-1}}}{2},$$

From the definitions, we see that  $a_{\ell}$  is the average of the change in the input under  $f_{\ell}^{\mathbf{q}}(\cdot)$ , and the change in the input under  $f_{\ell}(\cdot)$ . On the other side,  $b_{\ell}$  is the average of the change in the function under  $h_{\ell-1}^{\mathbf{q}}$ , and the change in the function under  $h_{\ell-1}$ . Hence,  $a_{\ell}$  captures the effect of the change in the input, while  $b_{\ell}$  encodes the change in the function.

In order to reduce  $\Delta h_{\ell}$  to an interpretable number, we compute the  $L_2$ -norm. Since  $\|\Delta h_{\ell}\|$  should be interpreted relative to the scale of the initial unquantized activations, we also normalize by  $\|h_{\ell}\|$ . The norm of the relative change in the inputs is then:

$$r_\ell \coloneqq \frac{\|\boldsymbol{\Delta}\boldsymbol{h}_\ell\|}{\|\boldsymbol{h}_\ell\|} = \frac{\|\boldsymbol{a}_\ell + \boldsymbol{b}_\ell\|}{\|\boldsymbol{h}_\ell\|}.$$

To be able to use the Law of Cosines (which we use to prove the following decomposition), we instead study the square of this quantity  $R_\ell \coloneqq r_\ell^2$ . Intuitively, this quantity tracks the deviation of the quantized network from the original one across its layers. Hence, we would expect  $R_L$  at the output of the network to correlate with loss degradation.

<span id="page-6-2"></span>![](_page_6_Figure_0.webp)

Figure 4: Gain decomposition for the 760M models with different optimizers. The x-axis shows the module index  $\ell$ .

For any module of the network, the square of the norm of the relative change in the activations  $R_{\ell}$  can be decomposed *exactly* into three terms (see Section A.4):

$$R_{\ell} = A_{\ell} + B_{\ell} + C_{\ell}$$

$$A_{\ell} \coloneqq \left(\frac{\|\boldsymbol{a}_{\ell}\|}{\|\boldsymbol{h}_{\ell}\|}\right)^{2}, \ B_{\ell} \coloneqq \left(\frac{\|\boldsymbol{b}_{\ell}\|}{\|\boldsymbol{h}_{\ell}\|}\right)^{2}, \ C_{\ell} \coloneqq 2\frac{\langle \boldsymbol{a}_{\ell}, \boldsymbol{b}_{\ell} \rangle}{\|\boldsymbol{h}_{\ell}\|^{2}}$$

Here  $A_{\ell}$  reflects the quantization error accumulated from the previous  $(\ell-1)$  modules,  $B_{\ell}$  expresses the quantization error introduced in the  $\ell$ -th layer, and  $C_{\ell}$  captures the interaction between the two.

To understand how a module transforms the quantization error of the previous layer from  $R_{\ell-1}$  to  $A_{\ell}$ , we can define the *gain*:

$$G_{\ell} \coloneqq \frac{A_{\ell}}{R_{\ell-1}}.$$

In general, without assumptions about the functional form of the module, we cannot further analyze  $G_\ell$  (even though we can use  $A_\ell$  and  $R_{\ell-1}$  to calculate it). However, for a linear layer under weight and activation quantization with  $\boldsymbol{h}_\ell^{\rm q} = (\boldsymbol{W}_\ell + \boldsymbol{\varepsilon}_\ell^W)\boldsymbol{h}_{\ell-1}^{\rm q} + \boldsymbol{\varepsilon}_\ell^h$ , where  $\boldsymbol{\varepsilon}_\ell^W$  and  $\boldsymbol{\varepsilon}_\ell^h$  are quantization noise introduced by weight and activation quantization respectively, there is a very intuitive decomposition of  $G_\ell$ . Specifically, we can write:

$$G_{\ell} = G_{1,\ell}G_{2,\ell}, \ G_{1,\ell} \coloneqq \left(\frac{\|\boldsymbol{W}_{\ell} + \frac{1}{2}\boldsymbol{\varepsilon}_{\ell}^{W}\|_{*}}{\|\boldsymbol{W}_{\ell}\|_{*}}\right)^{2}, \ G_{2,\ell} \coloneqq \left(\frac{\cos\phi_{\ell}}{\cos\psi_{\ell}}\right)^{2}$$

where  $\phi_{\ell}$  is the angle<sup>1</sup> between the change in activations  $\Delta h_{\ell-1}$  and the weight matrix after quantization, and  $\psi_{\ell}$  is the angle between the original activations and the unquantized weights.

The term  $G_{1,\ell}$ , which we call the "spectral ratio", reflects the change in the spectral norm of the weights due to quantization. We call the term  $G_{2,\ell}$  the "alignment ratio", since  $\cos\phi_{\ell}\in[0,1]$  is the alignment between the change in the activations and the weights after quantization, while  $\cos\psi_{\ell}\in[0,1]$  is the alignment between the incoming activations and the original weights.

**Empirical Validation.** To validate our analysis, we monitor  $R_{\ell}$  along the residual path of the transformer. We analyze the models at their most granular level, treating layer normalizations, residual connections, linear layers and activation functions separately, with the exception of the multi-head self-attention (MHSA) module, which we consider as a single unit<sup>2</sup>. In our framework,

<span id="page-6-0"></span><sup>&</sup>lt;sup>1</sup>Here, we define the angle between a matrix A and a vector x as  $\arccos(\frac{\|Ax\|}{\|A\|_{+}\|x\|})$ . This is a non-standard definition, that we nonetheless find useful to quantify how close x is to maximizing  $\|Ax\|$ . Notably, this angle lies between 0 and  $\frac{\pi}{2}$ , in contrast to angles between vectors, which lie between 0 and  $\pi$ 

<span id="page-6-1"></span><sup>&</sup>lt;sup>2</sup>We do this simply because MHSA internally has three branches, keys, queries and values, making it nonobvious what is considered the residual path.

the input <sup>h</sup><sup>0</sup> <sup>∈</sup> <sup>R</sup> <sup>n</sup><sup>0</sup> was assumed to be a vector. Because transformers process multiple vectors (corresponding to tokens), we need to use a summary statistic. As long as the statistic is linear, the ABC decomposition still holds with Stat(Rℓ) = Stat(Aℓ) + Stat(Bℓ) + Stat(Cℓ). Unless otherwise noted, we use the average as our summary statistic.

First, we confirm our intuition that R<sup>L</sup> should predict the degradation due to quantization in Figure [1\(](#page-1-0)right). This suggests that R<sup>ℓ</sup> will be an informative quantity about how the quantization error propagates through the network.

Figure [3](#page-5-0) shows the ABC decomposition for the 760M models. Here, we make two observations. First, in nearly all the cases, R<sup>ℓ</sup> is dominated by Aℓ, while B<sup>ℓ</sup> and C<sup>ℓ</sup> play a minor role. That is, even if MMR is a good predictor of the quantization error introduced by quantizing a specific layer, the total quantization error, represented by Rℓ, is mostly determined by the amplified error from the previous module, represented by Aℓ. Second, networks trained with different optimizers exhibit very different error propagation behaviors. Even though all the networks exhibit oscillatory patterns with the R<sup>ℓ</sup> generally increasing with depth, some optimizers (e.g. AdamW, Scion) lead to networks with prominent spikes toward the end, while others (e.g. PSGD, Muon) have a "flatter" profile.

Finally, we measure the gain and its related quantities in Figure [4.](#page-6-2) We separately show the gain of non-linear modules, and the gain of the linear layers, which we can analyze to G1,ℓ and G2,ℓ. In addition, we show the alignment factors cos ϕ<sup>ℓ</sup> and cos ψℓ. We notice that, in the non-linear modules, different optimizers produce very similar G<sup>ℓ</sup> profiles, with the exception of Shampoo, which exhibits not only two upward spikes but also a sharp downward drop. In contrast, the patterns observed for linear layers are more distinguishable for different optimizers. Notably, Muon has the highest gain for linear layers, possibly explaining its sharp quality degradation despite that it has relatively low MMR. On the other hand, AdamW, along with Shampoo, have the lowest gains.

As for the decomposition of the gain for linear layers, we see that the spectral ratio is close to 1 for all optimizers. That is, the spectral norm of the quantized weights is not significantly different than that of the original weights. Hence, G<sup>ℓ</sup> is almost entirely determined by G2,ℓ. Looking at cos ϕℓ, we see that for Shampoo, and even more so for AdamW, the change in the activations is less aligned with the quantized weights. The other optimizers mostly follow the same trends. Lastly, the factor cos ψ<sup>ℓ</sup> is similar across most optimizers with the exception of AdamW, for which the input activations are even less aligned with the weights.

#### 3.3 QUANTIZATION-AWARE TRAINING AND SCALING LAW

Finally, we study quantization-aware training (QAT), where we empirically investigate the extent of performance degradation under QAT compared to full-precision training, and how strongly this degradation depends on the choice of optimizer. We then provide a scaling law for QAT experiments to examine the transferability of our results to larger-scale models.

Empirical Results. We use the state-of-the-art 4-bit QAT QuEST scheme [\(Panferov et al.,](#page-11-3) [2025a\)](#page-11-3), where weights and activations are quantized to 4-bits on the forward pass using row-wise symmetric quantization. We train each model–optimizer pair under the same compute budget, following the Chinchilla-optimal ratio [\(Hoffmann et al.,](#page-10-15) [2022\)](#page-10-15), using the best full-precision (FP) hyperparameters. We report the QAT evaluation losses across model sizes and optimizers in Table [7,](#page-13-3) as well as averaged zero-shot accuracy results (together with relative differences to their FP-baseline) in Table [4.](#page-8-0) First, we see that the ranking of the optimizers differs from the full-precision regime in almost all of the model sizes: no single best-performing optimizer could be identified for quantizationaware training. However, Shampoo remains the most effective optimizer in minimizing accuracy degradation during quantization-aware training. Optimizers differ in how much accuracy they lose compared to their full-precision baseline, which is why promising results of an optimizer in FP do not always lead to its strong performance under QAT. Overall, we find that full-precision results do not reliably predict QAT behavior.

Scaling Laws. To provide a comprehensive comparison of QAT performance, we employ scaling laws. For each optimizer, the scaling law takes the form of Equation [\(1\)](#page-8-1) from [\(Hoffmann et al.,](#page-10-15) [2022\)](#page-10-15), where L is final test loss (cross-entropy), N is model parameter count and D is number of

<span id="page-8-0"></span>

| Optimizer | Model Size             |                        |                    |                        |                               |               |  |  |
|-----------|------------------------|------------------------|--------------------|------------------------|-------------------------------|---------------|--|--|
| - F       | 50M                    | 125M                   | 350M               | 500M                   | 760M                          | 1.5B          |  |  |
| AdamW     | 43.37 (- <b>0.87</b> ) | 48.08 (- <b>1.15</b> ) | 54.64 (-3.43)      | 60.07 (-0.53)          | 62.22 (-2.63)                 | 66.82 (-1.63) |  |  |
| Muon      | 44.07 (-2.13)          | 48.33 (-2.60)          | 55.19 (-4.98)      | <b>61.05</b> (-0.73)   | 62.32 (-3.57)                 | 67.08 (-2.11) |  |  |
| PSGD      | 44.33 (-1.66)          | 48.82 (-2.26)          | 51.25 (-8.47)      | 60.32 (-0.87)          | $60.50 \; (-1.58)$            | N/A           |  |  |
| Scion     | <b>44.86</b> (-1.21)   | 48.20 (-3.27)          | 56.01 (-2.64)      | 60.72 (-1.56)          | 62.30 (-2.38)                 | N/A           |  |  |
| Shampoo   | 43.80 (-2.23)          | 48.31 (-2.46)          | 55.02 (-2.64)      | 60.80 (- <b>0.38</b> ) | <b>62.76</b> (- <b>0.46</b> ) | 67.34 (-1.20) |  |  |
| SOAP      | 44.41 (-2.89)          | <b>49.38</b> (-1.71)   | $56.61 \; (-2.51)$ | $60.58 \; (-1.24)$     | 61.79 (-0.77)                 | N/A           |  |  |

Table 4: Average zero-shot accuracy (↑) for the models trained with 4-bit QAT via QuEST. We report the difference in accuracy relative to the full-precision baseline in the brackets. We **bold** the best accuracy and the smallest degradation for each model size. The corresponding results for test loss are presented in Table 7.

<span id="page-8-2"></span>![](_page_8_Figure_2.webp)

Figure 5: Scaling Laws for each optimizer, for full precision (BF16) and QAT (W4A4). For each optimizer, we report the parameter efficiency  $\rho$  of 4-bit QAT in the subplot title. Shampoo has the highest parameter efficiency, followed by AdamW.

training tokens:

<span id="page-8-1"></span>
$$L = \frac{A}{(N \cdot \rho)^{\alpha}} + \frac{B}{D^{\beta}} + E. \tag{1}$$

We fit distinct sets of hyperparameters for each optimizer. To account for the QAT results we use the per-optimizer parameter efficiency  $\rho$ , introduced by (Kumar et al., 2024), as an extra hyperparameter in the law. By convention, we set  $\rho=1$  for full-precision training, and we denote  $\rho_{4bit}$  the parameter efficiency in QAT W4A4 regime. Intuitively, an optimizer with higher  $\rho$  has higher parameter efficiency under QAT. For example, a model of size N trained in 4 bits QAT performs equivalently to the model of size  $\rho_{4bit} \cdot N$  trained in full-precision.

Since our experiments use fixed  $\frac{D}{N} = 20$ , the full form of the law would be under-determined, and we report the coefficients of a *iso-compute* law:

$$L = \frac{A'}{(N \cdot \rho)^{\alpha}} + E. \tag{2}$$

Here, the parameters A' and  $\alpha$  describe the scale and the curvature of the power law, and E corresponds to the irreducible error. We estimate parameters of the law with robust non-linear Huber loss ( $\delta = 10^{-3}$ ) on ( $\log N, \log D, \log L$ ) manifold, and report the values with confidence intervals for each optimizer, obtained by leave-one-out cross-validation, in Appendix A.6.

Figure 5 shows our fitted curves for different optimizers. The single scalar  $\rho_{4bit}$  serves a quantitative measure of robustness to quantization: a higher value means the quantized model retains a larger effective parameter capacity. Similar to our QAT results, we can see that among the optimizers evaluated in this study, **Shampoo yields the highest**  $\rho_{4bit}$ , **indicating that it is the most resilient to quantization** and preserves model performance more effectively. Also, the top optimizers in terms of parameter efficiency (Shampoo, AdamW, SCION) are also leading PTQ recovery (Table 3).

# 4 CONCLUSION AND FUTURE WORK

In this paper, we present a systematic study of the role of optimizer choice in the accuracy drop during quantization. First, we establish a full-precision baseline by training a single model with multiple optimizers in the original precision, tuned over eight different learning rates and optimized hyperparameters. We then apply post-training quantization, showing that existing outlier-centric metrics like max-to-median ratio (MMR) or Kurtosis, used in previous works, are not predictive of PTQ accuracy, and introducing a new metric that correlates well with the accuracy of the quantized model. Finally, we examine the impact of optimizer choice for quantization-aware training (QAT), and demonstrate that the optimizer performing best in higher precision may not remain optimal in the quantized setting. We further support our finding by deriving scaling laws for each optimizer under QAT.

There are still opportunities to further extend our study. We plan to investigate additional bitwidths (e.g., 8-bit and 6-bit) for QAT, as well as alternative PTQ schemes, and to study the error propagation of these methods using our ABC decomposition framework from Section [3.2.](#page-4-2) Studying the error propagation of other 4-bit data-types, like micro-scaling format, is also interesting. Lastly, deriving the gain decomposition analysis for other modules in the network (like self-attention) would be a very natural extension of our work.

# REFERENCES

- <span id="page-10-3"></span>Mohammad Sadegh Akhondzadeh, Aleksandar Bojchevski, Evangelos Eleftheriou, and Martino Dazzi. Kurtail: Kurtosis-based llm quantization. *arXiv preprint arXiv:2503.01483*, 2025.
- <span id="page-10-1"></span>Saleh Ashkboos, Ilia Markov, Elias Frantar, Tingxuan Zhong, Xincheng Wang, Jie Ren, Torsten Hoefler, and Dan Alistarh. Quik: Towards end-to-end 4-bit inference on generative large language models. *arXiv preprint arXiv:2310.09259*, 2023.
- <span id="page-10-0"></span>Saleh Ashkboos, Amirkeivan Mohtashami, Maximilian L Croci, Bo Li, Pashmina Cameron, Martin Jaggi, Dan Alistarh, Torsten Hoefler, and James Hensman. Quarot: Outlier-free 4-bit inference in rotated llms. *Advances in Neural Information Processing Systems*, 37:100213–100240, 2024.
- <span id="page-10-5"></span>Saleh Ashkboos, Mahdi Nikdan, Soroush Tabesh, Roberto L Castro, Torsten Hoefler, and Dan Alistarh. Halo: Hadamard-assisted lower-precision optimization for llms. *arXiv preprint arXiv:2501.02625*, 2025.
- <span id="page-10-6"></span>Yoshua Bengio, Nicholas Leonard, and Aaron Courville. Estimating or propagating gradients ´ through stochastic neurons for conditional computation. *arXiv preprint arXiv:1308.3432*, 2013.
- <span id="page-10-12"></span>Yonatan Bisk, Rowan Zellers, Ronan Le Bras, Jianfeng Gao, and Yejin Choi. Piqa: Reasoning about physical commonsense in natural language. In *Thirty-Fourth AAAI Conference on Artificial Intelligence*, 2020.
- <span id="page-10-2"></span>Yelysei Bondarenko, Markus Nagel, and Tijmen Blankevoort. Quantizable transformers: Removing outliers by helping attention heads do nothing. *Advances in Neural Information Processing Systems*, 36:75067–75096, 2023.
- <span id="page-10-13"></span>Peter Clark, Isaac Cowhey, Oren Etzioni, Tushar Khot, Ashish Sabharwal, Carissa Schoenick, and Oyvind Tafjord. Think you have solved question answering? try arc, the ai2 reasoning challenge. *ArXiv*, abs/1803.05457, 2018. URL [https://api.semanticscholar.org/](https://api.semanticscholar.org/CorpusID:3922816) [CorpusID:3922816](https://api.semanticscholar.org/CorpusID:3922816).
- <span id="page-10-11"></span>Shizhe Diao, Yu Yang, Yonggan Fu, Xin Dong, Dan Su, Markus Kliegl, Zijia Chen, Peter Belcak, Yoshi Suhara, Hongxu Yin, et al. Climb: Clustering-based iterative data mixture bootstrapping for language model pre-training. *arXiv preprint arXiv:2504.13161*, 2025.
- <span id="page-10-14"></span>Leo Gao, Jonathan Tow, Stella Biderman, Sid Black, Anthony DiPofi, Charles Foster, Laurence Golding, Jeffrey Hsu, Kyle McDonell, Niklas Muennighoff, et al. A framework for few-shot language model evaluation. *Version v0. 0.1. Sept*, 2021.
- <span id="page-10-8"></span>Vineet Gupta, Tomer Koren, and Yoram Singer. Shampoo: Preconditioned stochastic tensor optimization. In *International Conference on Machine Learning*, 2018. URL [https://api.](https://api.semanticscholar.org/CorpusID:3585068) [semanticscholar.org/CorpusID:3585068](https://api.semanticscholar.org/CorpusID:3585068).
- <span id="page-10-4"></span>Bobby He, Lorenzo Noci, Daniele Paliotta, Imanol Schlag, and Thomas Hofmann. Understanding and minimising outlier features in transformer training. *Advances in Neural Information Processing Systems*, 37:83786–83846, 2024.
- <span id="page-10-10"></span>Alex Henry, Prudhvi Raj Dachapally, Shubham Pawar, and Yuxuan Chen. Query-key normalization for transformers. *arXiv preprint arXiv:2010.04245*, 2020.
- <span id="page-10-15"></span>Jordan Hoffmann, Sebastian Borgeaud, Arthur Mensch, Elena Buchatskaya, Trevor Cai, Eliza Rutherford, Diego de Las Casas, Lisa Anne Hendricks, Johannes Welbl, Aidan Clark, Tom Hennigan, Eric Noland, Katie Millican, George van den Driessche, Bogdan Damoc, Aurelia Guy, Simon Osindero, Karen Simonyan, Erich Elsen, Oriol Vinyals, Jack W. Rae, and Laurent Sifre. Training compute-optimal large language models. In *Proceedings of the 36th International Conference on Neural Information Processing Systems*, Red Hook, NY, USA, 2022.
- <span id="page-10-9"></span>Keller Jordan. Muon: An optimizer for the hidden layers of neural networks. [https://](https://kellerjordan.github.io/posts/muon/) [kellerjordan.github.io/posts/muon/](https://kellerjordan.github.io/posts/muon/), 2024.
- <span id="page-10-7"></span>Diederik P. Kingma and Jimmy Ba. Adam: A Method for Stochastic Optimization. In *Proceedings of the 3rd International Conference on Learning Representations (ICLR)*, 2015. URL [https:](https://arxiv.org/abs/1412.6980) [//arxiv.org/abs/1412.6980](https://arxiv.org/abs/1412.6980). Preprint available at arXiv:1412.6980.

- <span id="page-11-14"></span>Tanishq Kumar, Zachary Ankner, Benjamin F. Spector, Blake Bordelon, Niklas Muennighoff, Mansheej Paul, Cengiz Pehlevan, Christopher Re, and Aditi Raghunathan. Scaling laws for precision, ´ 2024. URL <https://arxiv.org/abs/2411.04330>.
- <span id="page-11-15"></span>Tim Large, Yang Liu, Minyoung Huh, Hyojin Bahng, Phillip Isola, and Jeremy Bernstein. Scalable optimization in the modular norm. *Advances in Neural Information Processing Systems*, 37: 73501–73548, 2024.
- <span id="page-11-5"></span>Xi-Lin Li. Preconditioned stochastic gradient descent. *IEEE Transactions on Neural Networks and Learning Systems*, 29:1454–1466, 2015. URL [https://api.semanticscholar.org/](https://api.semanticscholar.org/CorpusID:5011801) [CorpusID:5011801](https://api.semanticscholar.org/CorpusID:5011801).
- <span id="page-11-11"></span>Ze Liu, Han Hu, Yutong Lin, Zhuliang Yao, Zhenda Xie, Yixuan Wei, Jia Ning, Yue Cao, Zheng Zhang, Li Dong, et al. Swin transformer v2: Scaling up capacity and resolution. In *Proceedings of the IEEE/CVF conference on computer vision and pattern recognition*, pp. 12009–12019, 2022.
- <span id="page-11-0"></span>Zechun Liu, Changsheng Zhao, Igor Fedorov, Bilge Soran, Dhruv Choudhary, Raghuraman Krishnamoorthi, Vikas Chandra, Yuandong Tian, and Tijmen Blankevoort. Spinquant: Llm quantization with learned rotations. *arXiv preprint arXiv:2405.16406*, 2024.
- <span id="page-11-4"></span>Ilya Loshchilov and Frank Hutter. Decoupled weight decay regularization. In *International Conference on Learning Representations*, 2017. URL [https://api.semanticscholar.org/](https://api.semanticscholar.org/CorpusID:53592270) [CorpusID:53592270](https://api.semanticscholar.org/CorpusID:53592270).
- <span id="page-11-2"></span>Aniruddha Nrusimha, Mayank Mishra, Naigang Wang, Dan Alistarh, Rameswar Panda, and Yoon Kim. Mitigating the impact of outlier channels for language model quantization with activation regularization. *arXiv preprint arXiv:2404.03605*, 2024.
- <span id="page-11-9"></span>Team OLMo, Pete Walsh, Luca Soldaini, Dirk Groeneveld, Kyle Lo, Shane Arora, Akshita Bhagia, Yuling Gu, Shengyi Huang, Matt Jordan, et al. 2 olmo 2 furious. *arXiv preprint arXiv:2501.00656*, 2024.
- <span id="page-11-3"></span>Andrei Panferov, Jiale Chen, Soroush Tabesh, Roberto L Castro, Mahdi Nikdan, and Dan Alistarh. Quest: Stable training of llms with 1-bit weights and activations. *arXiv preprint arXiv:2502.05003*, 2025a.
- <span id="page-11-13"></span>Andrei Panferov, Jiale Chen, Soroush Tabesh, Mahdi Nikdan, and Dan Alistarh. QuEST: Stable training of LLMs with 1-bit weights and activations. In *Forty-second International Conference on Machine Learning*, 2025b. URL <https://openreview.net/forum?id=I0Ux2nAN6u>.
- <span id="page-11-7"></span>Thomas Pethick, Wanyun Xie, Kimon Antonakopoulos, Zhenyu Zhu, Antonio Silveti-Falls, and Volkan Cevher. Training deep learning models with norm-constrained LMOs. In *Forty-second International Conference on Machine Learning*, 2025. URL [https://openreview.net/](https://openreview.net/forum?id=2Oqm2IzTy9) [forum?id=2Oqm2IzTy9](https://openreview.net/forum?id=2Oqm2IzTy9).
- <span id="page-11-8"></span>Andrei Semenov, Matteo Pagliardini, and Martin Jaggi. Benchmarking optimizers for large language model pretraining. *arXiv preprint arXiv:2509.01440*, 2025.
- <span id="page-11-12"></span>David R. So, Wojciech Manke, Hanxiao Liu, Zihang Dai, Noam Shazeer, and Quoc V. Le. Primer: ´ Searching for efficient transformers for language modeling, 2022. URL [https://arxiv.](https://arxiv.org/abs/2109.08668) [org/abs/2109.08668](https://arxiv.org/abs/2109.08668).
- <span id="page-11-10"></span>Jianlin Su, Murtadha Ahmed, Yu Lu, Shengfeng Pan, Wen Bo, and Yunfeng Liu. Roformer: Enhanced transformer with rotary position embedding. *Neurocomputing*, 568:127063, 2024.
- <span id="page-11-6"></span>Nikhil Vyas, Depen Morwani, Rosie Zhao, Itai Shapira, David Brandfonbrener, Lucas Janson, and Sham M. Kakade. SOAP: Improving and stabilizing shampoo using adam for language modeling. In *The Thirteenth International Conference on Learning Representations*, 2025. URL [https:](https://openreview.net/forum?id=IDxZhXrpNf) [//openreview.net/forum?id=IDxZhXrpNf](https://openreview.net/forum?id=IDxZhXrpNf).
- <span id="page-11-1"></span>Xiuying Wei, Yunchen Zhang, Xiangguo Zhang, Ruihao Gong, Shanghang Zhang, Qi Zhang, Fengwei Yu, and Xianglong Liu. Outlier suppression: Pushing the limit of low-bit transformer language models. *Advances in Neural Information Processing Systems*, 35:17402–17414, 2022.

- <span id="page-12-2"></span>Kaiyue Wen, David Hall, Tengyu Ma, and Percy Liang. Fantastic pretraining optimizers and where to find them. *arXiv preprint arXiv:2509.02046*, 2025.
- <span id="page-12-1"></span>Haocheng Xi, Yuxiang Chen, Kang Zhao, Kai Jun Teh, Jianfei Chen, and Jun Zhu. Jetfire: Efficient and accurate transformer pretraining with int8 data flow and per-block quantization. *arXiv preprint arXiv:2403.12422*, 2024.
- <span id="page-12-0"></span>Guangxuan Xiao, Ji Lin, Mickael Seznec, Hao Wu, Julien Demouth, and Song Han. Smoothquant: Accurate and efficient post-training quantization for large language models. In *International conference on machine learning*, pp. 38087–38099. PMLR, 2023.
- <span id="page-12-4"></span>Greg Yang, James B Simon, and Jeremy Bernstein. A spectral condition for feature learning. *arXiv preprint arXiv:2310.17813*, 2023.
- <span id="page-12-5"></span>Rowan Zellers, Ari Holtzman, Yonatan Bisk, Ali Farhadi, and Yejin Choi. Hellaswag: Can a machine really finish your sentence? *arXiv preprint arXiv:1905.07830*, 2019.
- <span id="page-12-3"></span>Biao Zhang and Rico Sennrich. Root mean square layer normalization. *Advances in Neural Information Processing Systems*, 32, 2019.

#### A APPENDIX

#### <span id="page-13-1"></span>A.1 ADDITIONAL FULL-PRECISION RESULTS

<span id="page-13-0"></span>

| Optimizer | Avg. Zero-Shot Acc.( $\uparrow$ )  Test Loss( $\downarrow$ ) |               |               |               |               |               |  |  |
|-----------|--------------------------------------------------------------|---------------|---------------|---------------|---------------|---------------|--|--|
| opumier   | 50M                                                          | 125M          | 350M          | 500M          | 760M          | 1.5B          |  |  |
| AdamW     | 43.75   3.695                                                | 48.64   3.318 | 56.58   2.961 | 60.39   2.834 | 63.9   2.744  | 67.93   2.627 |  |  |
| Muon      | 45.03   3.632                                                | 49.62   3.263 | 58.08   2.915 | 61.86   2.804 | 64.63   2.719 | 69.19   2.612 |  |  |
| PSGD      | 45.08   3.615                                                | 49.95   3.283 | 55.99   2.978 | 60.85   2.841 | 61.47   2.799 | N/A           |  |  |
| Scion     | 45.41   3.615                                                | 49.83   3.269 | 57.53   2.932 | 61.68   2.805 | 63.82   2.726 | N/A           |  |  |
| Shampoo   | 44.81   3.648                                                | 49.53   3.311 | 56.51   2.959 | 61.03   2.831 | 63.05   2.741 | 68.16   2.622 |  |  |
| SOAP      | 45.73   3.589                                                | 50.24   3.241 | 58.07   2.916 | 61.34   2.803 | 62.27   2.754 | N/A           |  |  |

Table 5: Results for the best models trained with BFloat16. For each model, we show the average zero-shot accuracy ( $\uparrow$ ) on the left, and the test loss ( $\downarrow$ ) on the right. As expected, the two track each other closely. While SOAP does better for small sizes, Muon is consistently the best for bigger models.

#### <span id="page-13-2"></span>A.2 ADDITIONAL POST-TRAINING QUANTIZATION RESULTS

| Optimizer | Model Size |       |       |       |       |       |  |
|-----------|------------|-------|-------|-------|-------|-------|--|
| - F       | 50M        | 125M  | 350M  | 500M  | 760M  | 1.5B  |  |
| AdamW     | 5.445      | 4.233 | 4.274 | 3.730 | 3.480 | 3.769 |  |
| Muon      | 4.305      | 4.145 | 4.941 | 4.819 | 4.928 | 9.725 |  |
| PSGD      | 4.102      | 3.704 | 3.948 | 3.878 | 3.776 | N/A   |  |
| Scion     | 4.116      | 3.803 | 3.951 | 4.471 | 3.759 | N/A   |  |
| Shampoo   | 4.731      | 4.786 | 3.246 | 5.219 | 3.217 | 3.639 |  |
| SOAP      | 4.027      | 3.790 | 4.222 | 3.987 | 6.320 | N/A   |  |

Table 6: Test loss ( $\downarrow$ ) after we applied PTQ (row-wise W4A4) to the networks with the same common-loss (CL). The results mostly mirror Table 3, with Shampoo generally showing the mildest degradation. The exception is 500M, where Shampoo exhibits a noticeable degradation in test loss, despite outperforming other optimizers in downstream tasks.

#### <span id="page-13-3"></span>A.3 ADDITIONAL QUANTIZATION-AWARE TRAINING RESULTS

| Optimizer | Model Size |       |       |       |       |       |  |
|-----------|------------|-------|-------|-------|-------|-------|--|
| · F       | 50M        | 125M  | 350M  | 500M  | 760M  | 1.5B  |  |
| AdamW     | 3.757      | 3.375 | 3.009 | 2.905 | 2.787 | 2.655 |  |
| Muon      | 3.698      | 3.340 | 2.971 | 2.868 | 2.765 | 2.651 |  |
| PSGD      | 3.696      | 3.339 | 3.19  | 2.976 | 2.844 | N/A   |  |
| Scion     | 3.703      | 3.335 | 2.980 | 2.850 | 2.763 | N/A   |  |
| Shampoo   | 3.735      | 3.341 | 2.999 | 2.849 | 2.782 | 2.640 |  |
| SOAP      | 3.682      | 3.302 | 2.981 | 2.842 | 2.797 | N/A   |  |

Table 7: Final test loss  $(\downarrow)$  for the W4A4 QAT models. Comparing with Table 5, we see that Shampoo shows the smallest degradation relative to the full-precision baselines.

#### <span id="page-14-0"></span>A.4 ABC DECOMPOSITION

Consider a Feed-Forward Network (FFN) with L modules  $f_{\ell}(\cdot)$ , for  $\ell \in \{1, \dots, L\}$ . The output of the network  $f(x) \in \mathbb{R}^{n_L}$  for an input  $x \in \mathbb{R}^{n_0}$  is:

$$\begin{aligned} \bm{h}_0 &= \bm{x} \ \bm{h}_\ell &= f_\ell(\bm{h}_{\ell-1}) \text{ for } \ell \in \{1,\dots,L\} \ f(\bm{x}) &= \bm{h}_L \end{aligned}$$

where  $h_{\ell} \in \mathbb{R}^{n_{\ell}}$  are the activations of the network.

The modules  $f_\ell(\cdot)$  can be any arbitrary transformation, including linear layers, convolutions, activation functions, layer normalizations and self-attention. Thus, the class of networks we consider is quite general, and includes some of the most popular architectures, like Convolutional Networks (CNNs) and Transformers. Moreover, this framework is also flexible in terms of the granularity of the module partitioning. Even if a module also consists itself of submodules, we can arbitrarily choose to consider it as a whole. Therefore, we can study the network in any level of granularity desired.

Assume now that we "quantize" the modules, changing them from  $f_{\ell}(\cdot)$  to  $f_{\ell}^{q}(\cdot)$ . There is again flexibility on what "quantize" can mean in this context. For example, we can arbitrarily choose to apply weight and activation quantization on linear layers, activation quantization on activation functions, and no quantization on layer normalizations. Other choices are also possible, as we treat "quantization" as a general perturbation in the function space.

After quantizing, the activations of the network become:

$$\begin{aligned} \boldsymbol{h}_{\ell}^{\text{q}} &= \boldsymbol{x} \ \boldsymbol{h}_{\ell}^{\text{q}} &= f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1}^{\text{q}}) \text{ for } \ell \in \{1,\dots,L\} \end{aligned}$$
  $f^{\text{q}}(\boldsymbol{x}) = \boldsymbol{h}_{L}^{\text{q}}$ 

By comparing the activations pre and post-quantization:

$$\begin{aligned} \boldsymbol{h}_\ell &= f_\ell(\boldsymbol{h}_{\ell-1}) \ \boldsymbol{h}_\ell^{\mathrm{q}} &= f_\ell^{\mathrm{q}}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) \end{aligned}$$

we see that the change in the output  $h_{\ell}$  is caused by the change in the input  $h_{\ell-1}$  (activation space), as well as the change in the function  $f_{\ell}(\cdot)$  (function space). The change in the input  $h_{\ell-1}$  comes from the propagation of the quantization error through the previous  $(\ell-1)$  modules, while the change in the function  $f_{\ell}(\cdot)$  is the newly introduced layerwise perturbation.

We wish to precisely quantify these changes. In order to do this, we study the difference in the activations:

$$\boldsymbol{\Delta}\boldsymbol{h}_{\ell}\coloneqq\boldsymbol{h}_{\ell}^{\mathrm{q}}-\boldsymbol{h}_{\ell}=f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}})-f_{\ell}(\boldsymbol{h}_{\ell-1})$$

By adding and subtracting either  $f_{\ell}^{q}(\boldsymbol{h}_{\ell-1})$ , or  $f_{\ell}(\boldsymbol{h}_{\ell-1}^{q})$ , we can get:

$$\begin{split} \boldsymbol{\Delta}\boldsymbol{h}_{\ell} &= (f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) - f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1})) + (f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1})) - f_{\ell}(\boldsymbol{h}_{\ell-1})) \\ \boldsymbol{\Delta}\boldsymbol{h}_{\ell} &= (f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}})) + (f_{\ell}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1})) \end{split}$$

It is instructive to understand what the four terms on the right sides represent. The top left term stands for the change in the input under the function  $f_\ell^{\rm q}(\cdot)$ , the top right term for the change in the function under the input  $h_{\ell-1}$ , the bottom left for the change in the function under the input  $h_{\ell-1}^{\rm q}$ , and the last term for the change in the input under the function  $f_\ell(\cdot)$ .

Thus, the top equation implies that we first perturb  $f_{\ell}(\cdot)$  to  $f_{\ell}^{q}(\cdot)$ , and then  $h_{\ell-1}$  to  $h_{\ell-1}^{q}$ . On the other hand, the bottom equation implies that we first perturb the input, and then the function. Both equations are valid, but reflect different assumptions about the order of the perturbations. Arbitrarily choosing one can lead to attribution bias, and thus, following the Shapley principle<sup>3</sup>, we average both

<span id="page-14-1"></span><sup>&</sup>lt;sup>3</sup>According to the Shapley principle, the *unique* way to distribute contributions fairly across two players (here: input vs. function) is by averaging the possible orderings. This is the only allocation scheme that satisfies the three axioms of symmetry, efficiency and linearity.

as follows:

$$\begin{split} \boldsymbol{\Delta h_{\ell}} &= \frac{(f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1}^{\text{q}}) - f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1})) + (f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1})) - f_{\ell}(\boldsymbol{h}_{\ell-1}))}{2} + \\ &+ \frac{(f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1}^{\text{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1}^{\text{q}})) + (f_{\ell}(\boldsymbol{h}_{\ell-1}^{\text{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1}))}{2} = \\ &= \frac{(f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1}^{\text{q}}) - f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1})) + (f_{\ell}(\boldsymbol{h}_{\ell-1}^{\text{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1}))}{2} + \\ &+ \frac{(f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1}^{\text{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1}^{\text{q}})) + (f_{\ell}^{\text{q}}(\boldsymbol{h}_{\ell-1})) - f_{\ell}(\boldsymbol{h}_{\ell-1}))}{2} = \\ &= \boldsymbol{a}_{\ell} + \boldsymbol{b}_{\ell} \end{split}$$

with:

$$\begin{aligned} \bm{a}_{\ell} &\coloneqq \frac{(f_{\ell}^{\text{q}}(\bm{h}_{\ell-1}^{\text{q}}) - f_{\ell}^{\text{q}}(\bm{h}_{\ell-1})) + (f_{\ell}(\bm{h}_{\ell-1}^{\text{q}}) - f_{\ell}(\bm{h}_{\ell-1}))}{2} \ \bm{b}_{\ell} &\coloneqq \frac{(f_{\ell}^{\text{q}}(\bm{h}_{\ell-1}^{\text{q}}) - f_{\ell}(\bm{h}_{\ell-1}^{\text{q}})) + (f_{\ell}^{\text{q}}(\bm{h}_{\ell-1})) - f_{\ell}(\bm{h}_{\ell-1}))}{2} \end{aligned}$$

Hence, the change in the output  $\Delta h_{\ell} := h_{\ell}^{\mathrm{q}} - h_{\ell}$  can be *exactly* decomposed into two terms. The first term,  $a_{\ell}$  entirely captures the effect of the change in the input from  $h_{\ell-1}$  to  $h_{\ell-1}^{\mathrm{q}}$ , while the second term  $b_{\ell}$  completely encodes the change in the function from  $f_{\ell}(\cdot)$  to  $f_{\ell}^{\mathrm{q}}(\cdot)$ .

However,  $\Delta h_{\ell}$ ,  $a_{\ell}$ ,  $b_{\ell}$  are all still vectors. In order to reduce them to interpretable numbers, we compute the  $L_2$ -norm<sup>4</sup> of  $\Delta h_{\ell}$ . Specifically, since  $\|\Delta h_{\ell}\|$  should be interpreted relative to the scale of the initial unquantized activations, we normalize with respect to  $\|h_{\ell}\|$ . Thus, we study the  $L_2$ -norm of the relative change in the activations:

$$r_\ell \coloneqq \frac{\|\boldsymbol{\Delta} \boldsymbol{h}_\ell\|}{\|\boldsymbol{h}_\ell\|} = \frac{\|\boldsymbol{a}_\ell + \boldsymbol{b}_\ell\|}{\|\boldsymbol{h}_\ell\|} \iff r_\ell^2 = \frac{\|\boldsymbol{a}_\ell + \boldsymbol{b}_\ell\|^2}{\|\boldsymbol{h}_\ell\|^2}$$

By setting  $R_{\ell} \coloneqq r_{\ell}^2$  and using the Law of Cosines:

$$R_{\ell} = \frac{\|\boldsymbol{a}_{\ell}\|^{2} + 2\langle\boldsymbol{a}_{\ell},\boldsymbol{b}_{\ell}\rangle + \|\boldsymbol{b}_{\ell}\|^{2}}{\|\boldsymbol{h}_{\ell}\|^{2}} =$$

$$= \left(\frac{\|\boldsymbol{a}_{\ell}\|}{\|\boldsymbol{h}_{\ell}\|}\right)^{2} + 2\frac{\langle\boldsymbol{a}_{\ell},\boldsymbol{b}_{\ell}\rangle}{\|\boldsymbol{h}_{\ell}\|^{2}} + \left(\frac{\|\boldsymbol{b}_{\ell}\|}{\|\boldsymbol{h}_{\ell}\|}\right)^{2} =$$

$$= A_{\ell} + B_{\ell} + C_{\ell}$$

where:

$$\begin{aligned} A_\ell &\coloneqq \left( \frac{\|\boldsymbol{a}_\ell\|}{\|\boldsymbol{h}_\ell\|} \right)^2 \ B_\ell &\coloneqq \left( \frac{\|\boldsymbol{b}_\ell\|}{\|\boldsymbol{h}_\ell\|} \right)^2 \ C_\ell &\coloneqq 2\frac{\langle \boldsymbol{a}_\ell, \boldsymbol{b}_\ell\rangle}{\|\boldsymbol{h}_\ell\|^2} \end{aligned}$$

with  $A_{\ell}$  standing for the quantization error accumulated from the previous  $(\ell - 1)$  modules,  $B_{\ell}$  for the new quantization error, introduced in the  $\ell$ -th layer, and  $C_{\ell}$  for the interaction between the two.

A quantity of interest that helps us understand how a module amplifies or attenuates the quantization error from the previous layer is the gain:

$$G_{\ell} \coloneqq \frac{A_{\ell}}{R_{\ell-1}}$$

<span id="page-15-0"></span> $<sup>^4</sup>$ We can also use the "more natural" RMS-norm (as in Large et al. (2024)), which is normalized with respect to dimension, allowing us to compare numbers across networks with different widths. In the end, these two choices are equivalent, because we ultimately investigate ratios of  $L_2$ -norms, which are equal to ratios of RMS-norms.

 $G_{\ell}$  determines how the quantization error of the previous layer, expressed by  $R_{\ell-1}$ , propagates through the  $\ell$ -th module to appear as  $A_{\ell}$ .

In general, if we treat the module as a black-box, we cannot further analyze the gain  $G_{\ell}$  (even though we can calculate it from  $A_{\ell}$  and  $R_{\ell-1}$ ). However, for specific functional forms of  $f_{\ell}(\cdot)$  we can exactly recover  $G_{\ell}$  in closed-form. The most straightforward example is the case of a linear layer under weight and activation quantization.

Specifically, for a linear layer<sup>5</sup> under joint quantization:

$$\begin{split} \boldsymbol{h}_{\ell} &= f_{\ell}(\boldsymbol{h}_{\ell-1}) = \boldsymbol{W}_{\ell}\boldsymbol{h}_{\ell-1} \\ \boldsymbol{h}_{\ell}^{\mathrm{q}} &= f_{\ell}^{\mathrm{q}}(\boldsymbol{h}_{\ell-1}^{\mathrm{q}}) = (\boldsymbol{W}_{\ell} + \boldsymbol{\varepsilon}_{\ell}^{W})\boldsymbol{h}_{\ell-1}^{\mathrm{q}} + \boldsymbol{\varepsilon}_{\ell}^{h} \end{split}$$

where  $\varepsilon_\ell^W$  and  $\varepsilon_\ell^h$  are quantization noise introduced by weight and activation quantization<sup>6</sup>, respectively.

Moreover:

$$\begin{aligned} f_{\ell}^{\text{q}}(\bm{h}_{\ell-1}) &= (\bm{W}_{\ell} + \bm{\varepsilon}_{\ell}^W)\bm{h}_{\ell-1} + \bm{\varepsilon}_{\ell}^h \ f_{\ell}(\bm{h}_{\ell-1}^{\text{q}}) &= \bm{W}_{\ell}\bm{h}_{\ell-1}^{\text{q}} \end{aligned}$$

By using the last four equations:

$$\begin{split} f_{\ell}^{\mathbf{q}}(\boldsymbol{h}_{\ell-1}^{\mathbf{q}}) - f_{\ell}^{\mathbf{q}}(\boldsymbol{h}_{\ell-1}) &= (\boldsymbol{W}_{\ell} + \boldsymbol{\varepsilon}_{\ell}^{W}) \boldsymbol{\Delta} \boldsymbol{h}_{\ell-1} \\ f_{\ell}(\boldsymbol{h}_{\ell-1}^{\mathbf{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1}) &= \boldsymbol{W}_{\ell} \boldsymbol{\Delta} \boldsymbol{h}_{\ell-1} \\ f_{\ell}^{\mathbf{q}}(\boldsymbol{h}_{\ell-1}^{\mathbf{q}}) - f_{\ell}(\boldsymbol{h}_{\ell-1}^{\mathbf{q}}) &= \boldsymbol{\varepsilon}_{\ell}^{W} \boldsymbol{h}_{\ell-1}^{\mathbf{q}} + \boldsymbol{\varepsilon}_{\ell}^{h} \\ f_{\ell}^{\mathbf{q}}(\boldsymbol{h}_{\ell-1})) - f_{\ell}(\boldsymbol{h}_{\ell-1}) &= \boldsymbol{\varepsilon}_{\ell}^{W} \boldsymbol{h}_{\ell-1} + \boldsymbol{\varepsilon}_{\ell}^{h} \end{split}$$

In turn, by replacing those into the definitions of  $a_{\ell}$  and  $b_{\ell}$  we obtain:

$$\begin{aligned} \boldsymbol{a}_{\ell} &= (\boldsymbol{W}_{\ell} + \frac{1}{2} \boldsymbol{\varepsilon}_{\ell}^{W}) \boldsymbol{\Delta} \boldsymbol{h}_{\ell-1} \ \boldsymbol{b}_{\ell} &= \boldsymbol{\varepsilon}_{\ell}^{W} \left(\frac{\boldsymbol{h}_{\ell-1} + \boldsymbol{h}_{\ell-1}^{\text{q}}}{2}\right) + \boldsymbol{\varepsilon}_{\ell}^{h} \end{aligned}$$

Finally, by using the definition of  $A_{\ell}$ :

$$\begin{split} A_{\ell} &\coloneqq \left(\frac{\|\boldsymbol{a}_{\ell}\|}{\|\boldsymbol{h}_{\ell}\|}\right)^{2} = \\ &= \left(\frac{\|(\boldsymbol{W}_{\ell} + \frac{1}{2}\boldsymbol{\varepsilon}_{\ell}^{W})\boldsymbol{\Delta}\boldsymbol{h}_{\ell-1}\|}{\|\boldsymbol{W}_{\ell}\boldsymbol{h}_{\ell-1}\|}\right)^{2} = \\ &= \left(\frac{\|\boldsymbol{W}_{\ell} + \frac{1}{2}\boldsymbol{\varepsilon}_{\ell}^{W}\|_{*}\|\boldsymbol{\Delta}\boldsymbol{h}_{\ell-1}\|\cos\phi_{\ell}}{\|\boldsymbol{W}_{\ell}\|_{*}\|\boldsymbol{h}_{\ell-1}\|\cos\psi_{\ell}}\right)^{2} = (\|\cdot\|_{*} \text{ denotes the spectral norm}) \\ &= \left(\frac{\|\boldsymbol{W}_{\ell} + \frac{1}{2}\boldsymbol{\varepsilon}_{\ell}^{W}\|_{*}}{\|\boldsymbol{W}_{\ell}\|_{*}}\right)^{2} \left(\frac{\|\boldsymbol{\Delta}\boldsymbol{h}_{\ell-1}\|}{\|\boldsymbol{h}_{\ell-1}\|}\right)^{2} \left(\frac{\cos\phi_{\ell}}{\cos\psi_{\ell}}\right)^{2} = \\ &= G_{1,\ell}G_{2,\ell}R_{\ell-1} \iff \\ \iff G_{\ell} = G_{1,\ell}G_{2,\ell} \end{split}$$

<span id="page-16-1"></span><span id="page-16-0"></span><sup>&</sup>lt;sup>5</sup>We assume no bias for ease of exposition (this also coincides with our architecture).

<sup>&</sup>lt;sup>6</sup>Here, without loss of generality, we assume we quantize the activations after the matrix multiplication. Quantizing before the matrix multiplication would mean  $\boldsymbol{h}_{\ell}^{\mathrm{q}} = (\boldsymbol{W}_{\ell} + \boldsymbol{\varepsilon}_{\ell}^{W})(\boldsymbol{h}_{\ell-1}^{\mathrm{q}} + \boldsymbol{\varepsilon}_{\ell}^{h}) = (\boldsymbol{W}_{\ell} + \boldsymbol{\varepsilon}_{\ell}^{W})\boldsymbol{h}_{\ell-1}^{\mathrm{q}} + (\boldsymbol{W}_{\ell} + \boldsymbol{\varepsilon}_{\ell}^{W})\boldsymbol{\varepsilon}_{\ell}^{h}$ , which would lead to equivalent analysis, since we can treat the last term as a single quantity.

where we defined:

$$\cos \phi_{\ell} \coloneqq \frac{\|(\boldsymbol{W}_{\ell} + \frac{1}{2}\boldsymbol{\varepsilon}_{\ell}^{W})\boldsymbol{\Delta}\boldsymbol{h}_{\ell-1}\|}{\|\boldsymbol{W}_{\ell} + \frac{1}{2}\boldsymbol{\varepsilon}_{\ell}^{W}\|_{*}\|\boldsymbol{\Delta}\boldsymbol{h}_{\ell-1}\|}$$

$$\cos \psi_{\ell} \coloneqq \frac{\|\boldsymbol{W}_{\ell}\boldsymbol{h}_{\ell-1}\|}{\|\boldsymbol{W}_{\ell}\|_{*}\|\boldsymbol{h}_{\ell-1}\|}$$

$$G_{1,\ell} \coloneqq \left(\frac{\|\boldsymbol{W}_{\ell} + \frac{1}{2}\boldsymbol{\varepsilon}_{\ell}^{W}\|_{*}}{\|\boldsymbol{W}_{\ell}\|_{*}}\right)^{2} \text{ ("Spectral ratio")}$$

$$G_{2,\ell} \coloneqq \left(\frac{\cos \phi_{\ell}}{\cos \psi_{\ell}}\right)^{2} \text{ ("Alignment ratio")}$$

The angles  $\phi_\ell$  and  $\psi_\ell$  are between matrices and vectors. This is a non-standard definition, but quite intuitive nonetheless. The angles lie between  $0^\circ$  ( $\cos\phi_\ell/\psi_\ell=1$ ) and  $90^\circ$  ( $\cos\phi_\ell/\psi_\ell=0$ ), and indicate how close is the direction of the vector to the direction of the top right singular vector of the matrix. An angle of  $0^\circ$  means that the vector points towards a direction that is maximally stretched by the matrix. In other words, the vector is colinear with the top right singular vector. In contrast, an angle of  $90^\circ$  indicates that the vector and top right singular vector are orthogonal, and that the vector is being shrunk to 0.

The angle  $\phi_\ell$  is between the change in the activations  $\Delta h_{\ell-1}$  and the weight matrix after quantization  $(W_\ell + \frac{1}{2}\varepsilon_\ell^W)$  (the  $\frac{1}{2}$  comes from Shapley). The angle  $\psi_\ell$  is between the incoming activations  $h_{\ell-1}$  and the unquantized weight matrix  $W_\ell$ , and denotes how aligned are the incoming activations with the weights. The "spectral ratio"  $G_{1,\ell}$  is the (squared) ratio of the spectral norms of weights before and after quantization. Finally, the "alignment ratio"  $G_{2,\ell}$  just encodes the (squared) ratio of the alignment between the change in the activations and the weights after quantization, and the alignment between the incoming activations and the original weights.

To sum up, for a linear layer under joint quantization, we further factored the gain  $G_{\ell}$  of quantization error into a product of two interpretable terms, the spectral ratio  $G_{1,\ell}$ , and the "alignment ratio"  $G_{2,\ell}$ . We can do a similar analysis for the terms  $B_{\ell}$  and  $C_{\ell}$ , which we omit here because we found that  $R_{\ell}$  is dominated by  $A_{\ell}$  (see Figure 3). A similar-style analysis can also be done for other modules, like layer normalizations and self-attention, by using Taylor's theorem, but we leave this for future work.

#### <span id="page-17-0"></span>A.5 OPTIMIZERS' MEMORY AND COMPUTATIONAL COMPLEXITIES

<span id="page-17-1"></span>Table 8 shows the asymptotic memory (including gradients) and computational complexities for a one step of gradient update of a hidden layer with weight matrix  $W \in \mathbb{R}^{m \times n}$ .

| Optimizer   | Memory Overhead   | Computational Overhead                       |
|-------------|-------------------|----------------------------------------------|
| AdamW       | 3mn               | O(mn)                                        |
| Muon        | 2mn               | $O(T(2nm^2 + m^3)), \ m \le n$               |
| <b>PSGD</b> | $mn + m^2 + n^2$  | $O(\frac{m^3+n^3}{f}+2(m+n)mn)$              |
| Scion       | 2mn               | $O(T(2nm^2 + m^3)), \ m \le n$               |
| Shampoo     | $3mn + m^2 + n^2$ | $O((m^3 + n^3)(1 + \frac{1}{f}) + (m+n)mn)$  |
| SOAP        | $3mn + m^2 + n^2$ | $O((m^3 + n^3)(1 + \frac{1}{f}) + 2(m+n)mn)$ |

Table 8: Asymptotic memory (including gradients) and computational complexities **per one optimizer step** for a linear layer of size  $m \times n$ . Here T denotes the number of Newton-Schulz iterations in Muon and Scion algorithms, and f is the preconditioner update frequency for PSGD, Shampoo, and SOAP.

Recall that multiplication of 2 matrices AB, where  $A \in \mathbb{R}^{m \times k}$ ,  $B \in \mathbb{R}^{k \times n}$ , requires mnk multiplications and mn(k-1) additions, which totals in  $mn(k+k-1) \approx 2mnk$  operations.

| Optimizer | Iteration time (s)   Memory (GB) |           |           |           |           |            |  |  |
|-----------|----------------------------------|-----------|-----------|-----------|-----------|------------|--|--|
| opumzer   | 50M (128)                        | 125M (64) | 350M (64) | 500M (32) | 760M (32) | 1.5B (16)  |  |  |
| AdamW     | 0.66   63                        | 1.37   41 | 3.07   66 | 4.51   48 | 6.28   57 | 12.89   66 |  |  |
| Muon      | 0.70   63                        | 1.41   41 | 3.11   66 | 4.59   48 | 6.35   57 | 13.09   61 |  |  |
| PSGD      | 0.80   63                        | 1.70   41 | 3.49   66 | 5.12   50 | 7.08   63 | N/A        |  |  |
| Scion     | 0.71   63                        | 1.51   41 | 3.14   66 | 4.63   48 | 6.55   57 | N/A        |  |  |
| Shampoo   | 1.30   67                        | 2.18   48 | 4.34   83 | 6.43   72 | 8.38   89 | 16.38   91 |  |  |
| SOAP      | 0.82   63                        | 1.52   42 | 3.34   66 | 5.02   58 | 7.02   77 | N/A        |  |  |

Table 9: Measurements for full-precision training on a GH200 96GB GPU. Inside the parentheses next to each model size, we list the maximum batch size that works with all optimizers, also used for the measurements. AdamW and Muon have similar requirements, despite Muon leading to the strongest models (see Table 2). Even though models trained with Shampoo show the mildest degradation (see Table 3), they also take the longest to train, while also requiring the most memory.

#### 1. AdamW

Gradients + 1 and 2 moments = 3mn memory. The number of moments and weight update operations is linear with respect to mn, the number of elements in the weight matrix.

#### 2. Muon

Gradients (mn) and the first moment (mn) give the total memory overhead of 2mn.

Suppose m < n, one step of the Newton-Schulz iteration for matrix  $X \in \mathbb{R}^{m \times n}$  then becomes

$$X' = aX + b(XX^{T})X + c(XX^{T})^{2}X,$$
(3)

which gives  $O(mn+2m^2n+2m^3+2m^2n)=O(2m^2n+m^3)$  time complexity. For the total of T iterations it then becomes  $O(T(2m^2n+m^3))$ .

#### 3. **PSG**E

Gradients (mn) + 2 preconditioning matrices  $(m \times m \text{ and } n \times n)$  give  $mn + m^2 + n^2$  total memory.

Applying preconditioners  $P_L \in \mathbb{R}^{m \times m}$  and  $P_R \in \mathbb{R}^{n \times n}$  on both sides of the gradient  $P_L g P_R$  uses  $2m^2n + 2mn^2$  operations, and the preconditioner update has computational complexity  $O(m^3 + n^3)$ . Amortized by update frequency f, the total complexity is  $O(2m^2n + 2mn^2 + \frac{m^3 + n^3}{f})$ .

#### 4. Scion

Gradients (mn) and the first moment (mn) give the total memory overhead of 2mn.

Scion uses the same Spectral LMO as Muon, which results in  $O(T(2m^2n+m^3))$  complexity overhead.

#### 5. Shampoo

Memory overhead consists of gradients, 1st and 2nd moments (3mn), left and right preconditioners and eigenvector matrices  $(2m^2 + 2n^2)$ .

Updating the preconditioners takes  $O(m^3+n^3)$ , and applying them additional  $O(m^2n+mn^2)$  operations. Preconditioner change with frequency f adds extra  $O(\frac{m^3+n^3}{f})$  complexity. In practice  $f\sim 10-100$ , so other terms dominate.

#### 6. SOAP

The same as for Shampoo, the total memory complexity is  $3mn + 2m^2 + 2n^2$ .

The time complexity is same as for Shampoo with extra  $O(m^2n+mn^2)$  for projecting back from the eigen-space. Recomputing the eigenbasis  $Q_L,Q_R$  with frequency f adds extra  $O(\frac{m^3+n^3}{f})$  complexity. In practice  $f\sim 10-100$ , so other terms dominate.

### <span id="page-19-0"></span>A.6 SCALING LAWS FITTING PROCEDURE

To estimate the parameters of scaling law for each optimizer, we perform nonlinear least-squares regression using scipy.least squares. To improve robustness against outliers, we employ the Huber loss with parameter δ = 10−<sup>3</sup> . We minimize the residuals between the predicted and observed log-loss values, fitting f(log N<sup>i</sup> , log D<sup>i</sup> , ρb<sup>i</sup> ) to log L<sup>i</sup> , where N<sup>i</sup> is the model size, D<sup>i</sup> the dataset size, and b<sup>i</sup> is the precision. The loss values are transformed into logarithmic scale prior to fitting for numerical stability. For the total parameter count N, we include embedding parameters, which we found improves the fit. We report the values with confidence intervals, obtained by leaveone-out cross-validation, in Table [10.](#page-19-1)

We estimated the confidence intervals of the fitted hyperparameters by computing their standard deviations across folds in a leave-one-out cross-validation procedure. We found that excluding the loss value corresponding to the largest model size provides an unstable fit, so we retained the lowest loss point for all the folds.

<span id="page-19-1"></span>

| Optimizer | A′      | α         | E         | ρ4bit       |
|-----------|---------|-----------|-----------|-------------|
| AdamW     | 79±7    | 0.20±0.01 | 1.40±0.05 | 0.863±0.003 |
| Muon      | 208±40  | 0.27±0.01 | 1.85±0.04 | 0.852±0.010 |
| PSGD      | 77±6    | 0.18±0.05 | 1.39±0.44 | 0.739±0.049 |
| Scion     | 148±22  | 0.25±0.01 | 1.75±0.07 | 0.856±0.010 |
| Shampoo   | 142±26  | 0.24±0.01 | 1.72±0.09 | 0.879±0.018 |
| SOAP      | 706±132 | 0.35±0.01 | 2.22±0.03 | 0.822±0.010 |

Table 10: Scaling law coefficients for different optimizers.