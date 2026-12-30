**Source:** *SVDQuant: Absorbing Outliers by Low-Rank Components for 4-Bit Diffusion Models* — [PDF](https://arxiv.org/pdf/2411.05007) · [arXiv](https://arxiv.org/abs/2411.05007)

# SVDQUANT: ABSORBING OUTLIERS BY LOW-RANK COMPONENTS FOR 4-BIT DIFFUSION MODELS

Muyang Li1∗ ‡ Yujun Lin1<sup>∗</sup> Zhekai Zhang1† Tianle Cai<sup>4</sup> Xiuyu Li5‡ Junxian Guo1,<sup>6</sup> Enze Xie<sup>2</sup> Chenlin Meng<sup>7</sup> Jun-Yan Zhu<sup>3</sup> Song Han1,<sup>2</sup> <sup>1</sup>MIT <sup>2</sup>NVIDIA <sup>3</sup>CMU <sup>4</sup>Princeton <sup>5</sup>UC Berkeley <sup>6</sup>SJTU <sup>7</sup>Pika Labs <https://hanlab.mit.edu/projects/svdquant>

<span id="page-0-0"></span>Prompt: *a cyberpunk cat holding a huge neon sign that says "SVDQuant is lite and fast", wearing fancy goggles and a black leather jacket.* FLUX.1-dev BF16 (25 Steps) DiT Memory: 22.7 GiB **E2E Latency: 111.7 s** NF4 (W4A16) LPIPS: 0.272 DiT Memory: 6.9 GiB (3.3× Less) **E2E Latency: 38.6 s (2.9× Faster)** Naïve INT4 (W4A4) LPIPS: 0.322 DiT Memory: 6.3 GiB (3.6× Less) **E2E Latency: 12.5 s (8.9× Faster)** SVDQuant INT4 (W4A4) LPIPS: **0.223** DiT Memory: **6.5 GiB (3.5× Less) E2E Latency: 12.9 s (8.7× Faster)** PixArt- FP16 (20 Steps) Σ ViDiT-Q (W4A8) LPIPS: 0.573 Naïve INT4 (W4A4) LPIPS: 0.762 SVDQuant INT4 (W4A4) LPIPS: **0.323** Prompt: *medium rare steak tenderloin super tasty photo.*

Figure 1: SVDQuant is a post-training quantization technique for 4-bit weights and activations that well maintains visual fidelity. On 12B FLUX.1-dev, it achieves 3.6× memory reduction compared to the BF16 model. By eliminating CPU offloading, it offers 8.7× speedup over the 16-bit model when on a 16GB laptop 4090 GPU, 3× faster than the NF4 W4A16 baseline. On PixArt-Σ, it demonstrates significantly superior visual quality over other W4A4 or even W4A8 baselines. "E2E" means the end-to-end latency including the text encoder and VAE decoder.

# ABSTRACT

Diffusion models can effectively generate high-quality images. However, as they scale, rising memory demands and higher latency pose substantial deployment challenges. In this work, we aim to accelerate diffusion models by quantizing their weights and activations to 4 bits. At such an aggressive level, both weights and activations are highly sensitive, where existing post-training quantization methods like smoothing become insufficient. To overcome this limitation, we propose *SVDQuant*, a new 4-bit quantization paradigm. Different from smoothing, which redistributes outliers between weights and activations, our approach *absorbs* these outliers using a low-rank branch. We first consolidate the outliers by shifting them from activations to weights. Then, we use a high-precision, low-rank branch to take in the weight outliers with Singular Value Decomposition (SVD), while a low-bit quantized branch handles the residuals. This process eases the quantization on both sides. However, naïvely running the low-rank branch independently incurs significant overhead due to extra data movement of activations, negating the quantization speedup. To address this, we co-design an inference engine *Nunchaku* that fuses the kernels of the low-rank branch into those of the low-bit branch to cut

<sup>∗</sup>Algorithm co-lead. † System lead. ‡ Part of the work done during an internship at NVIDIA.

<span id="page-1-4"></span>off redundant memory access. It can also seamlessly support off-the-shelf low-rank adapters (LoRAs) without re-quantization. Extensive experiments on SDXL, PixArt- $\Sigma$ , and FLUX.1 validate the effectiveness of SVDQuant in preserving image quality. We reduce the memory usage for the 12B FLUX.1 models by 3.5×, achieving 3.0× speedup over the 4-bit weight-only quantization (W4A16) baseline on the 16GB laptop 4090 GPU with INT4 precision. On the latest RTX 5090 desktop with Blackwell architecture, we achieve a 3.1× speedup compared to the W4A16 model using NVFP4 precision. Our quantization library\* and inference engine  $^{\dagger}$  are open-sourced.

#### 1 Introduction

Diffusion models have shown remarkable capabilities in generating high-quality images (Ho et al., 2020), with recent advances further enhancing user control over the generation process. Trained on vast data, these models can create stunning images from simple text prompts, unlocking diverse image editing and synthesis applications (Meng et al., 2022b; Ruiz et al., 2023; Zhang et al., 2023).

To pursue higher image quality and more precise text-to-image alignment, researchers are scaling up diffusion models. As shown in Figure 2, Stable Diffusion (SD) (Rombach et al., 2022) 1.4 only has 800M parameters, while SDXL (Podell et al., 2024) scales this up to 2.6B parameters. AuraFlow v0.1 (fal.ai, 2024) extends this further to 6B parameters, with the latest model, FLUX.1 (Black-Forest-Labs, 2024), pushing the boundary to 12B parameters. Compared to large language models (LLMs), diffusion models are significantly more computationally intensive. Their computational costs<sup>‡</sup> increase more rapidly with model size, posing a prohibitive memory and latency barrier for real-world model deployment, particularly for interactive use cases that demand low latency.

As Moore's law slows down, hardware vendors are turning to low-precision inference to sustain performance improvements. For instance, NVIDIA's Blackwell Tensor Cores introduce a new 4-bit floating point (FP4) precision, doubling the performance compared to FP8 (NVIDIA, 2024). Therefore, using 4-bit inference

<span id="page-1-2"></span>![](_page_1_Figure_6.webp)

Figure 2: Computation *vs.* parameters for LLMs and diffusion models. LLMs' computation is measured with 512 context and 256 output tokens, and diffusion models' computation is for a single step. Dashed lines show trends.

to accelerate diffusion models is appealing. In the realm of LLMs, researchers have leveraged quantization to compress model sizes and boost inference speed (Dettmers et al., 2022; Xiao et al., 2023). However, unlike LLMs—where latency is primarily constrained by loading model weights on modern GPUs, especially with small batch sizes—diffusion models are heavily computationally bounded, even with a single batch. As a result, weight-only quantization cannot accelerate diffusion models. To achieve speedup on these devices, both weights and activations must be quantized to the same bit width; otherwise, the lower-precision weight will be upcast during computation, negating potential performance enhancements.

In this work, we focus on quantizing both the weights and activations of diffusion models to 4 bits. This challenging and aggressive scheme is often prone to severe quality degradation. Existing methods like smoothing (Xiao et al., 2023; Lin et al., 2024), which transfer the outliers between the weights and activations, are less effective since both sides are highly vulnerable to outliers. To address this issue, we propose a general-purpose quantization paradigm, SVDQuant. Our core idea is to use a low-cost branch to absorb outliers on both sides. To achieve this, as illustrated in Figure 3, we first aggregate the outliers by migrating them from activation X to weight W via smoothing. Then we apply Singular Value Decomposition (SVD) to the updated weight,  $\hat{W}$ , decomposing it into a low-rank branch  $L_1L_2$  and a residual  $\hat{W} - L_1L_2$ . The low-rank branch operates at 16 bits, allowing us to quantize only the residual to 4 bits, significantly reducing outliers and magnitude. However, naively running the low-rank branch separately incurs substantial memory access overhead,

<span id="page-1-0"></span><sup>\*</sup>Quantization library: github.com/mit-han-lab/deepcompressor

<span id="page-1-1"></span><sup>†</sup>Inference Engine: github.com/mit-han-lab/nunchaku

<span id="page-1-3"></span><sup>\*</sup>Measured by the number of Multiply-Accumulate operations (MACs). 1 MAC=2 FLOPs.

<span id="page-2-1"></span><span id="page-2-0"></span>Figure 3: Overview of SVDQuant. (a) Originally, both the activation X and weight W contain outliers, making 4-bit quantization challenging. (b) We migrate the outliers from the activation to weight, resulting in the updated activation  $\hat{X}$  and weight  $\hat{W}$ . While  $\hat{X}$  becomes easier to quantize,  $\hat{W}$  now becomes more difficult. (c) SVDQuant further decomposes  $\hat{W}$  into a low-rank component  $L_1L_2$  and a residual  $\hat{W} - L_1L_2$  with SVD. Thus, the quantization difficulty is alleviated by the low-rank branch, which runs at 16-bit precision.

offsetting the speedup of 4-bit inference. To overcome this, we co-design a specialized inference engine *Nunchaku*, which fuses the low-rank branch computation into the 4-bit quantization and computation kernels. This design enables us to achieve measured inference speedup even with additional branches.

SVDQuant can quantize various text-to-image diffusion architectures into 4 bits, including both UNet (Ho et al., 2020; Ronneberger et al., 2015) and DiT (Peebles & Xie, 2023) backbones, while maintaining visual quality. It supports both INT4 and FP4 data types and integrates seamlessly with pre-trained low-rank adapters (LoRA) (Hsu et al., 2022) without requiring re-quantization. To our knowledge, we are the first to successfully apply 4-bit post-training quantization to both the weights and activations of diffusion models, and achieve measured speedup on NVIDIA GPUs. On the latest 12B FLUX.1, our 4-bit models largely preserve the image quality and reduce the memory footprint of the original BF16 model by 3.5×. Furthermore, our INT4 and FP4 model delivers a 3.0× and 3.1× speedup over the NF4 weight-only quantized baseline on the 16GB laptop-level RTX 4090 and desktop-level RTX 5090 GPU, respectively. See Figure 1 for visual examples.

#### 2 Related Work

**Diffusion models** (Sohl-Dickstein et al., 2015; Ho et al., 2020) have emerged as a powerful class of generative models, known for generating high-quality samples by modeling the data distribution through an iterative denoising process. Recent advancements in text-to-image diffusion models (Balaji et al., 2022; Rombach et al., 2022; Podell et al., 2024) have already revolutionized content generation. Researchers further shifted from convolution-based UNet architectures (Ronneberger et al., 2015; Ho et al., 2020) to transformers (Peebles & Xie, 2023; Bao et al., 2023) and scaled up the model size (Esser et al., 2024). However, diffusion models suffer from extremely slow inference speed due to their long denoising sequences and intense computation. To address this, various approaches have been proposed, including few-step samplers (Zhang & Chen, 2022; Zhang et al., 2022; Lu et al., 2022) or distilling fewer-step models from pre-trained ones (Salimans & Ho, 2021; Meng et al., 2022a; Song et al., 2023; Luo et al., 2023; Sauer et al., 2024; Yin et al., 2024b;a; kan, 2024). Another line of works choose to optimize or accelerate computation via efficient architecture design (Li et al., 2023b; 2020; Cai et al., 2024; Liu et al., 2024a), quantization (Shang et al., 2023; Li et al., 2023a), sparse inference (Li et al., 2022; Ma et al., 2024c;b), and distributed inference (Li et al., 2024b; Wang et al., 2024c; Chen et al., 2024b). This work focuses on quantizing the diffusion models to 4 bits to reduce the computation complexity. Our method can also be applied to few-step diffusion models to further reduce the latency (see Section 5.2).

Quantization has been recognized as an effective approach for LLMs to reduce the model size and accelerate inference (Dettmers et al., 2022; Frantar et al., 2023; Xiao et al., 2023; Lin et al., 2025; 2024; Kim et al., 2024; Zhao et al., 2024d). For diffusion models, Q-Diffusion (Li et al., 2023a) and PTQ4DM (Shang et al., 2023) first achieved 8-bit quantization. Subsequent works refined these techniques with approaches like sensitivity analysis (Yang et al., 2023) and timestep-aware quantization (He et al., 2023; Huang et al., 2024; Liu et al., 2024b; Wang et al., 2024a). Some recent works extended the setting to text-to-image models (Tang et al., 2024; Zhao et al., 2024c), DiT backbones (Wu et al., 2024), quantization-aware training (He et al., 2024; Zheng et al., 2024; Wang et al., 2024b; Sui et al., 2024), video generation (Zhao et al., 2024b), and different data types (Liu & Zhang, 2024). Among these works, only MixDQ (Zhao et al., 2024c) and ViDiT-Q (Zhao et al., 2024b) implement low-bit inference engines and report measured 8-bit speedup on GPUs. In this

<span id="page-3-1"></span>work, we push the boundary further by quantizing ffusion models to 4 bits, supporting both the integer or floating-point data types, compatible with the UNet backbone [\(Ho et al.,](#page-11-0) [2020\)](#page-11-0) and recent DiT architecture [\(Peebles & Xie,](#page-13-5) [2023\)](#page-13-5). Our co-designed inference engine, Nunchaku, further ensures on-hardware speedup. Additionally, when applying LoRA to the model, existing methods require fusing the LoRA branch to the main branch and re-quantizing the model to avoid tremendous memoryaccess overhead in the LoRA branch. Nunchaku cuts off this overhead via kernel fusion, allowing the low-rank branch to run efficiently as a separate branch, eliminating the need for re-quantization.

Low-rank decomposition has gained significant attention in deep learning for enhancing computational and memory efficiency [\(Hu et al.,](#page-11-13) [2022;](#page-11-13) [Zhao et al.,](#page-15-4) [2024a;](#page-15-4) [Jaiswal et al.,](#page-11-14) [2024\)](#page-11-14). While directly applying this approach to model weights can reduce the compute and memory demands [\(Hsu et al.,](#page-11-2) [2022;](#page-11-2) [Yuan et al.,](#page-14-11) [2023;](#page-14-11) [Li et al.,](#page-12-12) [2023c\)](#page-12-12), it often leads to performance degradation. Instead, [Yao et al.](#page-14-12) [\(2024\)](#page-14-12) combined it with quantization for model compression, employing a low-rank branch to compensate for the quantization error. Low-Rank Adaptation (LoRA) [\(Hu et al.,](#page-11-13) [2022\)](#page-11-13) introduces another active line of research using low-rank matrices to adjust a subset of pre-trained weights for efficient fine-tuning. This has sparked numerous advancements [\(Dettmers et al.,](#page-10-7) [2023;](#page-10-7) [Guo et al.,](#page-11-15) [2024;](#page-11-15) [Li et al.,](#page-12-13) [2024c;](#page-12-13) [Xu et al.,](#page-14-13) [2024b;](#page-14-13) [Meng et al.,](#page-12-14) [2024\)](#page-12-14), which combines quantized models with low-rank adapters to reduce memory usage during model fine-tuning. However, our work differs in two major aspects. First, our goal is different, as we aim to accelerate model inference through quantization, while previous works focus on model compression or efficient fine-tuning. Thus, they primarily consider weightonly quantization, resulting in no speedup. Second, as shown in our experiments (Figure [6](#page-5-0) and ablation study in Section [5.2\)](#page-6-0), directly applying these methods not only degrades the image quality, but also introduces significant overhead. In contrast, our method yields much better performance due to our joint quantization of weights and activations and overhead reduction of our inference engine Nunchaku.

# 3 QUANTIZATION PRELIMINARY

Quantization is an effective approach to accelerate linear layers in networks. Given a tensor X, the quantization process is defined as:

<span id="page-3-0"></span>
$$Q_X = \text{round}\left(\frac{X}{s_X}\right), s_X = \frac{\max(|X|)}{q_{\max}}.$$
 (1)

Here, Q<sup>X</sup> is the low-bit representation of X, s<sup>X</sup> is the scaling factor, and qmax is the maximum quantized value. For signed k-bit integer quantization, qmax = 2k−<sup>1</sup> − 1. For 4-bit floating-point quantization with 1-bit mantissa and 2-bit exponent, qmax = 6. Thus, the dequantized tensor can be formulated as Q(X) = s<sup>X</sup> · QX. For a linear layer with input X and weight W, its computation can be approximated by

$$XW \approx Q(X)Q(W) = s_X s_W \cdot Q_X Q_W.$$
 (2)

The same approximation applies to convolutional layers. To speed up computation, modern commercial GPUs require both Q<sup>X</sup> and Q<sup>W</sup> using the same bit width. Otherwise, the low-bit weights need to be upcast to match the higher bit width of activations, or vice versa, negating the speed advantage. Following the notation in QServe [\(Lin et al.,](#page-12-9) [2025\)](#page-12-9), we denote x-bit weight, y-bit activation as WxAy. "INT" and "FP" refer to the integer and floating-point data types, respectively.

In this work, we focus on W4A4 quantization for acceleration, where outliers in both weights and activations place substantial obstacles. Traditional methods to suppress these outliers include quantization-aware training (QAT) [\(He et al.,](#page-11-12) [2024\)](#page-11-12) and rotation [\(Ashkboos et al.,](#page-10-8) [2024;](#page-10-8) [Liu et al.,](#page-12-15) [2024c;](#page-12-15) [Lin et al.,](#page-12-9) [2025\)](#page-12-9). QAT requires massive computing resources, especially for tuning models with more than 10B parameters such as FLUX.1. Rotation is inapplicable due to the usage of adaptive normalization layers [\(Peebles & Xie,](#page-13-5) [2023\)](#page-13-5) in diffusion models. The runtime-generated normalization weights preclude the offline rotation with the weights of projection layers, while online rotation of both activations and weights incurs significant runtime overhead.

# 4 METHOD

In this section, we first formulate our problem and discuss where the quantization error comes from. Next, we present SVDQuant, a new W4A4 quantization paradigm for diffusion models. Our key

<span id="page-4-6"></span><span id="page-4-4"></span><span id="page-4-0"></span>![](_page_4_Figure_1.webp)

Figure 4: Example value distribution of inputs and weights in PixArt- $\Sigma$  (Chen et al., 2024a)  $\lambda$  is the smooth factor. Red indicates the outliers. Initially, both the input X and weight W contain significant outliers. After smoothing, the range of  $\hat{X}$  is reduced with much fewer outliers, while  $\hat{W}$  shows more outliers. Once the SVD low-rank branch  $L_1L_2$  is subtracted, the residual R has a narrower range and is free from outliers.

idea is to introduce an additional low-rank branch that can absorb quantization difficulties in both weights and activations. Finally, we provide a co-designed inference engine Nunchaku with kernel fusion to minimize the overhead of the low-rank branches in the 4-bit model.

#### 4.1 PROBLEM FORMULATION

Consider a linear layer with input  $X \in \mathbb{R}^{b \times m}$  and weight  $W \in \mathbb{R}^{m \times n}$ , where b represents the batch size, and m and n denote the input and output channels, respectively. The quantization error can be defined as

<span id="page-4-5"></span>
$$E(X, W) = ||XW - Q(X)Q(W)||_F,$$
(3)

where  $\|\cdot\|_F$  denotes Frobenius Norm.

<span id="page-4-2"></span>**Proposition 4.1** (Error decomposition). The quantization error can be decomposed as follows:

$$E(X, W) \le ||X||_F ||W - Q(W)||_F + ||X - Q(X)||_F (||W||_F + ||W - Q(W)||_F).$$
 (4)

See Appendix A.1 for the proof. From the proposition, we can see that the error is bounded by four elements – the magnitude of the weight and input,  $\|\boldsymbol{W}\|_F$  and  $\|\boldsymbol{X}\|_F$ , and their respective quantization errors,  $\|\boldsymbol{W}-Q(\boldsymbol{W})\|_F$  and  $\|\boldsymbol{X}-Q(\boldsymbol{X})\|_F$ . To minimize the overall quantization error, we aim to optimize these four terms.

### <span id="page-4-3"></span>4.2 SVDQuant: Absorbing Outliers via Low-Rank Branch

Migrate outliers from activation to weight. Smoothing (Xiao et al., 2023; Lin et al., 2024) is an effective approach for reducing outliers. We can smooth outliers in activations by scaling down the input X and adjusting the weight matrix W correspondingly using a per-channel smoothing factor  $\lambda \in \mathbb{R}^m$ . As shown in Figure 4(a)(c), the smoothed input  $\hat{X} = X \cdot \operatorname{diag}(\lambda)^{-1}$  exhibits reduced magnitude and fewer outliers, resulting in lower input quantization error. However, in Figure 4(b)(d), the transformed weight  $\hat{W} = W \cdot \operatorname{diag}(\lambda)$  has a significant increase in both magnitude and the presence of outliers, which in turn raises the weight quantization error. Consequently, the overall error reduction is limited.

**Absorb magnified weight outliers with a low-rank branch.** Our core insight is to introduce a 16-bit low-rank branch to further migrate the weight quantization difficulty. Specifically, we decompose the transformed weight as  $\hat{W} = L_1 L_2 + R$ , where  $L_1 \in \mathbb{R}^{m \times r}$  and  $L_2 \in \mathbb{R}^{r \times n}$  are two low-rank factors of rank r, and R is the residual. Then XW can be approximated as

<span id="page-4-1"></span>
$$XW = \hat{X}\hat{W} = \hat{X}L_1L_2 + \hat{X}R \approx \underbrace{\hat{X}L_1L_2}_{\text{16-bit low-rank branch}} + \underbrace{Q(\hat{X})Q(R)}_{\text{4-bit residual}}.$$
 (5)

Compared to direct 4-bit quantization, i.e.,  $Q(\hat{X})Q(W)$ , our method first computes the low-rank branch  $\hat{X}L_1L_2$  in 16-bit precision, and then approximates the residual  $\hat{X}R$  with 4-bit quantization. Empirically,  $r \ll \min(m,n)$ , and is typically set to 16 or 32. As a result, the additional parameters and computation for the low-rank branch are negligible, contributing only  $\frac{mr+nr}{mn}$  to the overall costs. However, it still requires careful system design to eliminate redundant memory access, which we will discuss in Section 4.3.

<span id="page-5-4"></span><span id="page-5-0"></span>![](_page_5_Figure_1.webp)

Figure 6: (a) Naïvely running low-rank branch with rank 32 will introduce 57% latency overhead due to extra read of 16-bit inputs in *Down Projection* and extra write of 16-bit outputs in *Up Projection*. Our Nunchaku engine optimizes this overhead with kernel fusion. (b) *Down Projection* and *Quantize* kernels use the same input, while *Up Projection* and *4-Bit Compute* kernels share the same output. To reduce data movement overhead, we fuse the first two and the latter two kernels together.

From Equation 5, the quantization error can be expressed as

$$\left\|\hat{\boldsymbol{X}}\hat{\boldsymbol{W}} - (\hat{\boldsymbol{X}}\boldsymbol{L}_{1}\boldsymbol{L}_{2} + Q(\hat{\boldsymbol{X}})Q(\boldsymbol{R}))\right\|_{F} = \left\|\hat{\boldsymbol{X}}\boldsymbol{R} - Q(\hat{\boldsymbol{X}})Q(\boldsymbol{R})\right\|_{F} = E(\hat{\boldsymbol{X}},\boldsymbol{R}),$$
(6)

where  $\mathbf{R} = \hat{\mathbf{W}} - \mathbf{L}_1 \mathbf{L}_2$ . According to Proposition 4.1, since  $\hat{\mathbf{X}}$  is already free from outliers, we only need to focus on optimizing the magnitude of  $\mathbf{R}$ ,  $\|\mathbf{R}\|_F$  and its quantization error,  $\|\mathbf{R} - Q(\mathbf{R})\|_F$ .

**Proposition 4.2** (Quantization error bound). For any tensor R and quantization method described in Equation 1 as  $Q(R) = s_R \cdot Q_R$ . Assuming the elements of R follow a distribution that satisfies the following regularity condition: There exists a constant c such that

$$\mathbb{E}\left[\max(|\mathbf{R}|)\right] \le c \cdot \mathbb{E}\left[\|\mathbf{R}\|_{F}\right]. \tag{7}$$

Then, we have

$$\mathbb{E}\left[\left\|\boldsymbol{R} - Q(\boldsymbol{R})\right\|_{F}\right] \leq \frac{c\sqrt{\textit{size}(\boldsymbol{R})}}{q_{\max}} \cdot \mathbb{E}\left[\left\|\boldsymbol{R}\right\|_{F}\right] \tag{8}$$

where  $size(\mathbf{R})$  denotes the number of elements in  $\mathbf{R}$ . Especially if the elements of  $\mathbf{R}$  follow a normal distribution, Equation 7 holds for  $c = \sqrt{\frac{\log(size(\mathbf{R}))\pi}{size(\mathbf{R})}}$ .

See Appendix A.2 for the proof. From this proposition, we obtain the intuition that the quantization error  $\|\boldsymbol{R}-Q(\boldsymbol{R})\|_F$  is bounded by the magnitude of the residual  $\|\boldsymbol{R}\|_F$ . Thus, our goal is to find the optimal  $\boldsymbol{L}_1\boldsymbol{L}_2$  that minimizes  $\|\boldsymbol{R}\|_F = \|\hat{\boldsymbol{W}}-\boldsymbol{L}_1\boldsymbol{L}_2\|_F$ , which can be solved by Singular Value Decomposition (SVD) (Eckart & Young, 1936; Mirsky, 1960). Given the SVD of  $\hat{\boldsymbol{W}} = \boldsymbol{U}\boldsymbol{\Sigma}\boldsymbol{V}$ , the optimal solution is  $\boldsymbol{L}_1 = \boldsymbol{U}\boldsymbol{\Sigma}_{:,:r}$  and  $\boldsymbol{L}_2 = \boldsymbol{V}_{:r,:}$ . Figure 5 illustrates the singular value distribution of the original weight  $\boldsymbol{W}$ , transformed weight  $\hat{\boldsymbol{W}}$  and residual  $\boldsymbol{R}$ . The singular values of the original weight  $\boldsymbol{W}$  are highly imbalanced. After smoothing, the singular value distribution of  $\hat{\boldsymbol{W}}$  becomes even sharper, with only the first several values being significantly larger. By removing these dominant values, the magnitude of the residual  $\boldsymbol{R}$  is dramatically reduced, as  $\|\boldsymbol{R}\|_F =$ 

<span id="page-5-3"></span><span id="page-5-2"></span>![](_page_5_Figure_12.webp)

Figure 5: First 64 singular values of W,  $\hat{W}$ , and R. The first 32 singular values of  $\hat{W}$  exhibit a steep drop, while the remaining values are much more gradual.

$$\sqrt{\sum_{i=r+1}^{\min(m,n)} \sigma_i^2}$$
, compared to the original magnitude  $\|\hat{\boldsymbol{W}}\|_F = \sqrt{\sum_{i=1}^{\min(m,n)} \sigma_i^2}$ , where  $\sigma_i$  is the  $i$ -th singular value of  $\hat{\boldsymbol{W}}$ . Furthermore, Figure 4(d)(e) show that  $\boldsymbol{R}$  exhibits fewer outliers with a

*i*-th singular value of W. Furthermore, Figure 4(d)(e) show that R exhibits fewer outliers with a substantially compressed value range compared to  $\hat{W}$ . In practice, we further reduce quantization errors by iteratively updating the low-rank branch through decomposing W - Q(R) and adjusting R accordingly for several iterations, and then picking the result with the smallest error.

#### <span id="page-5-1"></span>4.3 NUNCHAKU: FUSING LOW-RANK AND LOW-BIT BRANCH KERNELS

Although the low-rank branch introduces negligible computation in theory, running it as a separate branch incurs large latency overhead—approximately 50% of the 4-bit branch latency, as shown in Figure 6(a). This occurs because, for a small rank r, even though the computational cost decreases

<span id="page-6-2"></span>significantly, the input and output activation sizes remain unchanged, shifting the bottleneck from computation to memory access. This issue worsens, especially when the activation cannot fit into the GPU L2 cache. For example, in the diffusion transformer block, the up projection in the low-rank branch for QKV projection is much slower since its output exceeds the available L2 cache, resulting in the extra DRAM load and store operations. Fortunately, the down projection L<sup>1</sup> in the low-rank branch shares the same input as the quantization kernel in the low-bit branch, while the up projection L<sup>2</sup> shares the same output as the 4-bit computation kernel, as illustrated in Figure [6\(](#page-5-0)b). By fusing the down projection with the quantization kernel and the up projection with the 4-bit computation kernel, the low-rank branch can share the activations with the low-bit branch, eliminating the extra memory access and halving the number of kernel calls. As a result, our low-rank branch adds only 5∼10% latency, making it nearly cost-free.

# 5 EXPERIMENTS

### 5.1 SETUPS

Models. We benchmark our methods using FLUX.1 [\(Black-Forest-Labs,](#page-10-0) [2024\)](#page-10-0), PixArt-Σ [\(Chen](#page-10-9) [et al.,](#page-10-9) [2024a\)](#page-10-9), SANA [\(Xie et al.,](#page-14-14) [2025\)](#page-14-14), Stable Diffusion XL (SDXL) [\(Podell et al.,](#page-13-2) [2024\)](#page-13-2) and SDXL-Turbo [\(Sauer et al.,](#page-13-9) [2024\)](#page-13-9), including both the UNet [\(Ronneberger et al.,](#page-13-4) [2015;](#page-13-4) [Ho et al.,](#page-11-0) [2020\)](#page-11-0) and DiT [\(Peebles & Xie,](#page-13-5) [2023\)](#page-13-5) backbones. See Appendix [B](#page-17-0) for more details.

Datasets. Following previous works [\(Li et al.,](#page-11-5) [2023a;](#page-11-5) [Zhao et al.,](#page-15-1) [2024c;](#page-15-1)[b\)](#page-15-3), we randomly sample the prompts in COCO Captions 2024 [\(Chen et al.,](#page-10-11) [2015\)](#page-10-11) for calibration. To evaluate the generalization capability of our method, we sample 5K prompts from the MJHQ-30K [\(Li et al.,](#page-11-16) [2024a\)](#page-11-16) and the summarized Densely Captioned Images (sDCI) [\(Urbanek et al.,](#page-13-14) [2024\)](#page-13-14) for benchmarking. See Appendix [C](#page-17-1) for more details.

Baselines. We compare SVDQuant against the following post-training quantization (PTQ) methods:

- 4-bit NormalFloat (NF4) is an information-theoretically optimal 4-bit data type for weight-only quantization [\(Dettmers et al.,](#page-10-7) [2023\)](#page-10-7), which assumes that weights follow a normal distribution. We use the community-quantized NF4 FLUX.1 models [\(Lllyasviel,](#page-12-16) [2024\)](#page-12-16) as the baselines.
- ViDiT-Q [\(Zhao et al.,](#page-15-3) [2024b\)](#page-15-3) uses per-token quantization and smoothing [\(Xiao et al.,](#page-14-1) [2023\)](#page-14-1) to alleviate the outliers across different batches and tokens and achieves lossless 8-bit quantization on PixArt-Σ.
- MixDQ [\(Zhao et al.,](#page-15-1) [2024c\)](#page-15-1) identifies the outliers in the begin-of-sentence token of text embedding and protects them with 16-bit pre-computation. This method enables up to W4A8 quantization with negligible performance degradation on SDXL-Turbo.
- [TensorRT](https://developer.nvidia.com/blog/tensorrt-accelerates-stable-diffusion-nearly-2x-faster-with-8-bit-post-training-quantization/) contains an industry-level PTQ toolkit to quantize the diffusion models to 8 bits. It uses smoothing and only calibrates activations over a selected timestep range with a percentile scheme.

Metrics. Following previous works [\(Li et al.,](#page-11-6) [2022;](#page-11-6) [2024b\)](#page-11-7), we evaluate image quality and image similarity with respect to the 16-bit models' results. For image quality assessment, we use Fréchet Inception Distance (FID, lower is better) to measure the distribution distance between the generated images and the ground-truth images [\(Heusel et al.,](#page-11-17) [2017;](#page-11-17) [Parmar et al.,](#page-13-15) [2022\)](#page-13-15). Besides, we employ Image Reward (higher is better) to approximate the human rating of the generated images [\(Xu et al.,](#page-14-15) [2024a\)](#page-14-15). We use LPIPS (lower is better) to measure the perceptual similarity [\(Zhang et al.,](#page-14-16) [2018\)](#page-14-16) and Peak Signal Noise Ratio (PSNR, higher is better) to measure the numerical similarity of the images from the 16-bit models. Please refer to our Appendix [E.1](#page-19-0) for more metrics (CLIP IQA [\(Wang et al.,](#page-14-17) [2023b\)](#page-14-17), CLIP Score [\(Hessel et al.,](#page-11-18) [2021\)](#page-11-18) and SSIM[§](#page-6-1) ).

Implementation details. Please refer to Appendix [D](#page-18-0) fore more details.

### <span id="page-6-0"></span>5.2 RESULTS

Visual quality results. We report the quantitative results in Table [1](#page-7-0) across various models and precision levels, and show some corresponding 4-bit qualitative comparisons in Figure [7.](#page-8-0) Among all models, our 8-bit results can perfectly mirror the 16-bit results, achieving PSNR higher than 21, beating all other 8-bit baselines. On FLUX.1-dev, our INT8 PSNR even reaches 27 on MJHQ.

<span id="page-6-1"></span><sup>§</sup>[https://en.wikipedia.org/wiki/Structural\\_similarity\\_index\\_measure](https://en.wikipedia.org/wiki/Structural_similarity_index_measure)

<span id="page-7-0"></span>Table 1: Quantitative quality comparisons across different models. RTN stands for round-to-nearest. IR means ImageReward. Our 8-bit results closely match the quality of the 16-bit models. Moreover, our 4-bit results outperform other 4-bit baselines, effectively preserving the visual quality of 16-bit models.

|          | Model                       | Precision                                     | Method                         | MJHQ                        |                                  |                                  |                              | sDCI                        |                                  |                                  |                              |
|----------|-----------------------------|-----------------------------------------------|--------------------------------|-----------------------------|----------------------------------|----------------------------------|------------------------------|-----------------------------|----------------------------------|----------------------------------|------------------------------|
| Backbone |                             |                                               |                                | Quality                     |                                  | Similarity                       |                              | Quality                     |                                  | Similarity                       |                              |
|          |                             |                                               |                                | FID (↓)                     | IR (↑)                           | LPIPS (↓)                        | PSNR( ↑)                     | FID (↓)                     | IR (↑)                           | LPIPS (↓)                        | PSNR (↑)                     |
|          |                             | BF16                                          | –                              | 20.3                        | 0.953                            | –                                | –                            | 24.8                        | 1.02                             | –                                | –                            |
|          | FLUX.1                      | INT W8A8                                      | Ours                           | 20.4                        | 0.948                            | 0.089                            | 27.0                         | 24.7                        | 1.02                             | 0.106                            | 24.9                         |
|          | -dev<br>(50 Steps)          | W4A16<br>INT W4A4                             | NF4<br>Ours                    | 20.6<br>19.9                | 0.910<br>0.935                   | 0.272<br>0.223                   | 19.5<br>21.0                 | 24.9<br>24.2                | 0.986<br>1.01                    | 0.292<br>0.240                   | 18.2<br>19.7                 |
|          |                             | NVFP W4A4                                     | Ours                           | 20.4                        | 0.937                            | 0.208                            | 21.4                         | 24.7                        | 1.01                             | 0.218                            | 20.2                         |
|          |                             | BF16                                          | –                              | 19.2                        | 0.938                            | –                                | –                            | 20.8                        | 0.932                            | –                                | –                            |
|          | FLUX.1                      | INT W8A8                                      | Ours                           | 19.2                        | 0.966                            | 0.120                            | 22.9                         | 20.7                        | 0.975                            | 0.133                            | 21.3                         |
|          | -schnell<br>(4 Steps)       | W4A16                                         | NF4                            | 18.9                        | 0.943                            | 0.257                            | 18.2                         | 20.7                        | 0.953                            | 0.263                            | 17.1                         |
|          |                             | INT W4A4<br>NVFP W4A4                         | Ours<br>Ours                   | 18.3<br>19.0                | 0.951<br>0.968                   | 0.258<br>0.227                   | 18.3<br>19.0                 | 20.1<br>20.5                | 0.979<br>0.979                   | 0.260<br>0.226                   | 17.2<br>18.1                 |
|          |                             | FP16                                          | –                              | 16.6                        | 0.944                            | –                                | –                            | 24.8                        | 0.966                            |                                  |                              |
| DiT      | PixArt-Σ<br>(20 Steps)      | INT W8A8<br>INT W8A8                          | ViDiT-Q<br>Ours                | 15.7<br>16.3                | 0.944<br>0.955                   | 0.137<br>0.109                   | 22.5<br>23.7                 | 23.5<br>24.2                | 0.974<br>0.969                   | 0.163<br>0.129                   | 20.4<br>21.8                 |
|          |                             | INT W4A8<br>INT W4A4<br>INT W4A4              | ViDiT-Q<br>ViDiT-Q<br>Ours     | 37.3<br>412<br>19.2         | 0.573<br>-2.27<br>0.878          | 0.611<br>0.854<br>0.323          | 12.0<br>6.44<br>17.6         | 40.6<br>425<br>25.9         | 0.600<br>-2.28<br>0.918          | 0.629<br>0.838<br>0.352          | 11.2<br>6.70<br>16.5         |
|          |                             | NVFP W4A4                                     | Ours                           | 16.6                        | 0.940                            | 0.271                            | 18.5                         | 22.9                        | 0.971                            | 0.298                            | 17.2                         |
|          |                             | BF16                                          | –                              | 20.6                        | 0.952                            | –                                | –                            | 29.9                        | 0.847                            | –                                | –                            |
|          | SANA<br>-1.6B<br>(20 Steps) | INT W4A4<br>INT W4A4                          | RTN<br>Ours                    | 20.5<br>19.3                | 0.894<br>0.935                   | 0.339<br>0.220                   | 15.3<br>17.8                 | 28.6<br>28.1                | 0.807<br>0.846                   | 0.371<br>0.242                   | 13.8<br>16.2                 |
|          |                             | NVFP W4A4<br>NVFP W4A4                        | RTN<br>Ours                    | 19.7<br>20.0                | 0.932<br>0.955                   | 0.237<br>0.177                   | 17.3<br>19.0                 | 29.0<br>29.3                | 0.829<br>0.846                   | 0.265<br>0.196                   | 15.6<br>17.3                 |
|          | SDXL<br>-Turbo<br>(4 Steps) | FP16                                          | –                              | 24.3                        | 0.845                            | –                                | –                            | 24.7                        | 0.705                            | –                                | –                            |
|          |                             | INT W8A8<br>INT W8A8                          | MixDQ<br>Ours                  | 24.1<br>24.3                | 0.834<br>0.845                   | 0.147<br>0.100                   | 21.7<br>24.0                 | 25.0<br>24.8                | 0.690<br>0.701                   | 0.157<br>0.110                   | 21.6<br>23.7                 |
| UNet     |                             | INT W4A8<br>INT W4A4<br>INT W4A4<br>NVFP W4A4 | MixDQ<br>MixDQ<br>Ours<br>Ours | 27.7<br>353<br>24.6<br>24.4 | 0.708<br>-2.26<br>0.816<br>0.832 | 0.402<br>0.685<br>0.262<br>0.231 | 15.7<br>11.0<br>18.1<br>18.9 | 25.9<br>373<br>26.0<br>25.2 | 0.610<br>-2.28<br>0.671<br>0.688 | 0.415<br>0.686<br>0.272<br>0.238 | 15.7<br>11.3<br>18.0<br>18.9 |
|          | SDXL<br>(30 Steps)          | FP16                                          | –                              | 16.6                        | 0.729                            | –                                | –                            | 22.5                        | 0.573                            | –                                | –                            |
|          |                             | INT W8A8<br>INT W8A8                          | TensorRT<br>Ours               | 20.2<br>16.6                | 0.591<br>0.718                   | 0.247<br>0.119                   | 22.0<br>26.4                 | 25.4<br>22.4                | 0.453<br>0.574                   | 0.265<br>0.129                   | 21.7<br>25.9                 |
|          |                             | INT W4A4<br>NVFP W4A4                         | Ours<br>Ours                   | 20.6<br>18.3                | 0.601<br>0.640                   | 0.288<br>0.250                   | 21.0<br>21.8                 | 26.2<br>23.9                | 0.477<br>0.502                   | 0.307<br>0.261                   | 20.7<br>21.7                 |

For 4-bit quantization, NVFP4 outperforms INT4, thanks to the native hardware support of smaller microscaling group size on Blackwell. On FLUX.1, our SVDQuant consistently surpasses the NF4 W4A16 baseline regarding all metrics. For the dev variant, our method even exceeds the original BF16 model regarding Image Reward, suggesting stronger human preference. On PixArt-Σ, while our INT4 method shows slight degradation, our NVFP4 model achieves a comparable score to the FP16 model. This is likely due to PixArt-Σ's highly compact model size (600M parameters), which benefits from a smaller group size. Remarkably, our INT4 and NVFP4 models significantly outperform ViDiT-Q's W4A8 results by a large margin across all metrics. Note that our FP16 PixArt-Σ model differs slightly from ViDiT's, though both offer the same quality. For fair comparisons, ViDiT-Q's similarity results are calculated using their FP16 results.

For UNet-based models, on SDXL-Turbo, our 4-bit models substantially outperform MixDQ W4A8, and our FID scores are on par with the FP16 models, indicating no quality loss. On SDXL, our INT4 and NVFP4 results achieve comparable quality to TensorRT's W8A8 performance, which represents the 8-bit SoTA. As shown in Figure [14](#page-21-0) in the Appendix, our visual quality only shows minor degradation.

Memory save and speedup. In Figure [8,](#page-8-1) we report measured model size, memory savings, and speedup for FLUX.1. Our INT4 and NVFP4 quantization reduce the original transformer size from 22.2 GiB to 6.1 GiB, including a 0.3 GiB overhead due to the low-rank branch, resulting in an overall 3.6× reduction. Since both weights and activations are quantized, compared to the NF4

<span id="page-8-2"></span><span id="page-8-0"></span>![](_page_8_Figure_1.jpeg)

Figure 7: Qualitative visual results on MJHQ. Image Reward is calculated over the entire dataset. On FLUX.1 models, our 4-bit models outperform the NF4 W4A16 baselines, demonstrating superior text alignment and closer similarity to the 16-bit models. For instance, NF4 misses the swinging chair in the top right example. On PixArt- $\Sigma$  and SDXL-Turbo, our 4-bit results demonstrate noticeably better visual quality than ViDiT-Q's and MixDQ's W4A8 results.

<span id="page-8-1"></span>![](_page_8_Figure_3.webp)

Figure 8: SVDQuant reduces the 12B FLUX.1 model size by 3.6× and cuts the 16-bit model's memory usage by 3.5×. With Nunchaku, our INT4 model runs 3.0× faster than the NF4 W4A16 baseline on both desktop and laptop NVIDIA RTX 4090 GPUs. Notably, on the laptop 4090, it achieves a total 10.1× speedup by eliminating CPU offloading. Our NVFP4 model is also 3.1× faster than both BF16 and NF4 on the RTX 5090 GPU.

weight-only-quantized variant, our inference engine Nunchaku even saves more memory footprint. It offers a 3.0× speedup on both desktop- and laptop-level NVIDIA RTX 4090 GPUs with INT4 precision and a 3.1× speedup on the RTX 5090 GPU with NVFP4 precision, compared to both NF4 and the original 16-bit models. Notably, while the original BF16 model requires per-layer CPU offloading on the 16GB laptop 4090, our INT4 model fits entirely in GPU memory, resulting in a 10.1× speedup by avoiding offloading.

**Integrate with LoRA.** Previous quantization methods require fusing the LoRA branches and re-quantizing the model when integrating LoRAs. In contrast, our Nunchaku eliminates redundant memory access, allowing adding a separate LoRA branch. In practice, we can fuse the LoRA branch into our low-rank branch by slightly increasing the rank, further enhancing efficiency. In Figure 9, we exhibit some visual examples of applying LoRAs of five different styles (Realism, Ghibsky Illustration, Anime, Children Sketch, and Yarn Art) to our INT4 FLUX.1-dev model. Our INT4 model successfully adapts to each style while preserving the image quality of the 16-bit version. For more visual examples, see Appendix E.2. For FLUX.1-schnell, we further support LoRAs from one-step conditional model pix2pix-turbo (Parmar et al., 2024), enabling additional controls like sketch. An interactive demo is available here.

<span id="page-9-2"></span><span id="page-9-0"></span>![](_page_9_Figure_1.jpeg)

Figure 9: Our 4-bit model seamlessly integrates with off-the-shelf LoRAs without requiring requantization. When applying LoRAs, it matches the image quality of the original 16-bit FLUX.1-dev. See Appendix [F](#page-27-0) for the text prompts.

<span id="page-9-1"></span>![](_page_9_Figure_3.jpeg)

Figure 10: Ablation study of SVDQuant on PixArt-Σ. The rank of the low-rank branch is 64. Image Reward is measured over 1K samples from MJHQ. Our results significantly outperform the others, achieving the highest image quality by a wide margin.

Ablation study. In Figure [10,](#page-9-1) we present several ablation studies of SVDQuant on PixArt-Σ. First, both SVD-only and naïve quantization perform poorly in the 4-bit setting, resulting in severe quality degradation. While applying smoothing to the quantization slightly improves image quality compared to naïve quantization, the results remain unsatisfactory. LoRC [\(Yao et al.,](#page-14-12) [2024\)](#page-14-12) introduces a low-rank branch to compensate for quantization errors, but this approach is suboptimal, as quantization errors exhibit a well-spread distribution of singular values. Consequently, low-rank compensation fails to effectively mitigate these errors, as discussed in Section [4.2.](#page-4-3) In contrast, we first decompose the weights and quantize only the residual. As demonstrated in Figure [5,](#page-5-3) the first several singular values are significantly larger than the rest, allowing us to shift them to the low-rank branch, effectively reducing weight magnitude. Finally, smoothing consolidates the outliers, enabling the low-rank branch to absorb outliers from the activations and substantially improving image quality.

Trade-off of increasing rank. Please refer to Appendix [E.5](#page-26-0) for more details.

# 6 CONCLUSION

In this work, we introduce a novel 4-bit post-training quantization paradigm, SVDQuant, for diffusion models. It adopts a low-rank branch to absorb the outliers in both the weights and activations, easing the process of quantization. Our inference engine Nunchaku further fuses the low-rank and low-bit branch kernels, reducing memory usage and cutting off redundant data movement overhead. Extensive experiments demonstrate that SVDQuant preserves image quality. Nunchaku further achieves a 3.5× reduction in memory usage over the original 16-bit model and 3.0× speedup over the W4A16 on an NVIDIA RTX 4090 and 5090 GPUs. This advancement enables the efficient deployment of largescale diffusion models on edge devices, unlocking broader potential for interactive AI applications.

# ACKNOWLEDGMENTS

We thank MIT-IBM Watson AI Lab, MIT and Amazon Science Hub, MIT AI Hardware Program, National Science Foundation, Packard Foundation, Dell, LG, Hyundai, and Samsung for supporting this research. We thank NVIDIA for donating the DGX server.

#### CHANGELOG

V1 Initial preprint release.

V2 Fix a typo.

V3 ICLR 2025 camera-ready version. Upgrade the models by combining SVDQuant and GPTQ. Update NVFP4 and SANA results.

# REFERENCES

<span id="page-10-4"></span>*Distilling Diffusion Models into Conditional GANs*, 2024. [3](#page-2-1)

<span id="page-10-8"></span>Saleh Ashkboos, Amirkeivan Mohtashami, Maximilian Croci, Bo Li, Pashmina Cameron, Martin Jaggi, Dan Alistarh, Torsten Hoefler, and James Hensman. Quarot: Outlier-free 4-bit inference in rotated llms. *NeurIPS*, 2024. [4](#page-3-1)

<span id="page-10-2"></span>Yogesh Balaji, Seungjun Nah, Xun Huang, Arash Vahdat, Jiaming Song, Karsten Kreis, Miika Aittala, Timo Aila, Samuli Laine, Bryan Catanzaro, et al. ediffi: Text-to-image diffusion models with an ensemble of expert denoisers. *arXiv preprint arXiv:2211.01324*, 2022. [3](#page-2-1)

<span id="page-10-3"></span>Fan Bao, Shen Nie, Kaiwen Xue, Yue Cao, Chongxuan Li, Hang Su, and Jun Zhu. All are worth words: A vit backbone for diffusion models. In *CVPR*, 2023. [3](#page-2-1)

<span id="page-10-0"></span>Black-Forest-Labs. Flux.1, 2024. URL <https://blackforestlabs.ai/>. [2,](#page-1-4) [7,](#page-6-2) [18](#page-17-2)

<span id="page-10-5"></span>Han Cai, Muyang Li, Qinsheng Zhang, Ming-Yu Liu, and Song Han. Condition-aware neural network for controlled image generation. In *CVPR*, 2024. [3](#page-2-1)

<span id="page-10-9"></span>Junsong Chen, Chongjian Ge, Enze Xie, Yue Wu, Lewei Yao, Xiaozhe Ren, Zhongdao Wang, Ping Luo, Huchuan Lu, and Zhenguo Li. Pixart-σ: Weak-to-strong training of diffusion transformer for 4k text-to-image generation. In *ECCV*, 2024a. [5,](#page-4-4) [7,](#page-6-2) [18](#page-17-2)

<span id="page-10-13"></span>Junyu Chen, Han Cai, Junsong Chen, Enze Xie, Shang Yang, Haotian Tang, Muyang Li, Yao Lu, and Song Han. Deep compression autoencoder for efficient high-resolution diffusion models. *ICLR*, 2025. [18](#page-17-2)

<span id="page-10-11"></span>Xinlei Chen, Hao Fang, Tsung-Yi Lin, Ramakrishna Vedantam, Saurabh Gupta, Piotr Dollár, and C Lawrence Zitnick. Microsoft coco captions: Data collection and evaluation server. *arXiv preprint arXiv:1504.00325*, 2015. [7](#page-6-2)

<span id="page-10-6"></span>Zigeng Chen, Xinyin Ma, Gongfan Fang, Zhenxiong Tan, and Xinchao Wang. Asyncdiff: Parallelizing diffusion models by asynchronous denoising. *arXiv preprint arXiv:2406.06911*, 2024b. [3](#page-2-1)

<span id="page-10-12"></span>Mostafa Dehghani, Josip Djolonga, Basil Mustafa, Piotr Padlewski, Jonathan Heek, Justin Gilmer, Andreas Peter Steiner, Mathilde Caron, Robert Geirhos, Ibrahim Alabdulmohsin, et al. Scaling vision transformers to 22 billion parameters. In *ICML*. PMLR, 2023. [18](#page-17-2)

<span id="page-10-1"></span>Tim Dettmers, Mike Lewis, Younes Belkada, and Luke Zettlemoyer. Gpt3. int8 (): 8-bit matrix multiplication for transformers at scale. *NeurIPS*, 2022. [2,](#page-1-4) [3,](#page-2-1) [27](#page-26-1)

<span id="page-10-7"></span>Tim Dettmers, Artidoro Pagnoni, Ari Holtzman, and Luke Zettlemoyer. QLoRA: Efficient finetuning of quantized LLMs. In *NeurIPS*, 2023. [4,](#page-3-1) [7](#page-6-2)

<span id="page-10-10"></span>Carl Eckart and Gale Young. The approximation of one matrix by another of lower rank. *Psychometrika*, 1(3):211–218, 1936. [6](#page-5-4)

- <span id="page-11-3"></span>Patrick Esser, Sumith Kulal, Andreas Blattmann, Rahim Entezari, Jonas Müller, Harry Saini, Yam Levi, Dominik Lorenz, Axel Sauer, Frederic Boesel, et al. Scaling rectified flow transformers for high-resolution image synthesis. In *ICML*, 2024. [3,](#page-2-1) [18](#page-17-2)
- <span id="page-11-1"></span>fal.ai. Auraflow v0.1, 2024. URL <https://blog.fal.ai/auraflow/>. [2](#page-1-4)
- <span id="page-11-8"></span>Elias Frantar, Saleh Ashkboos, Torsten Hoefler, and Dan Alistarh. GPTQ: Accurate post-training compression for generative pretrained transformers. *ICLR*, 2023. [3,](#page-2-1) [19,](#page-18-1) [25](#page-24-0)
- <span id="page-11-15"></span>Han Guo, Philip Greengard, Eric Xing, and Yoon Kim. Lq-lora: Low-rank plus quantized matrix decomposition for efficient language model finetuning. *ICLR*, 2024. [4](#page-3-1)
- <span id="page-11-19"></span>Kaiming He, Xiangyu Zhang, Shaoqing Ren, and Jian Sun. Deep residual learning for image recognition. In *CVPR*, 2016. [18](#page-17-2)
- <span id="page-11-10"></span>Yefei He, Luping Liu, Jing Liu, Weijia Wu, Hong Zhou, and Bohan Zhuang. Ptqd: Accurate post-training quantization for diffusion models. *NeurIPS*, 2023. [3](#page-2-1)
- <span id="page-11-12"></span>Yefei He, Jing Liu, Weijia Wu, Hong Zhou, and Bohan Zhuang. Efficientdm: Efficient quantizationaware fine-tuning of low-bit diffusion models. In *ICLR*, 2024. [3,](#page-2-1) [4](#page-3-1)
- <span id="page-11-18"></span>Jack Hessel, Ari Holtzman, Maxwell Forbes, Ronan Le Bras, and Yejin Choi. Clipscore: A referencefree evaluation metric for image captioning. *arXiv preprint arXiv:2104.08718*, 2021. [7,](#page-6-2) [20](#page-19-1)
- <span id="page-11-17"></span>Martin Heusel, Hubert Ramsauer, Thomas Unterthiner, Bernhard Nessler, and Sepp Hochreiter. Gans trained by a two time-scale update rule converge to a local nash equilibrium. *NeurIPS*, 2017. [7](#page-6-2)
- <span id="page-11-0"></span>Jonathan Ho, Ajay Jain, and Pieter Abbeel. Denoising diffusion probabilistic models. *NeurIPS*, 2020. [2,](#page-1-4) [3,](#page-2-1) [4,](#page-3-1) [7](#page-6-2)
- <span id="page-11-2"></span>Yen-Chang Hsu, Ting Hua, Sungen Chang, Qian Lou, Yilin Shen, and Hongxia Jin. Language model compression with weighted low-rank factorization. In *ICLR*, 2022. [3,](#page-2-1) [4](#page-3-1)
- <span id="page-11-13"></span>Edward J. Hu, Yelong Shen, Phillip Wallis, Zeyuan Allen-Zhu, Yuanzhi Li, Shean Wang, Lu Wang, and Weizhu Chen. Lora: Low-rank adaptation of large language models. In *ICLR*, 2022. [4](#page-3-1)
- <span id="page-11-11"></span>Yushi Huang, Ruihao Gong, Jing Liu, Tianlong Chen, and Xianglong Liu. Tfmq-dm: Temporal feature maintenance quantization for diffusion models. In *CVPR*, 2024. [3](#page-2-1)
- <span id="page-11-14"></span>Ajay Jaiswal, Lu Yin, Zhenyu Zhang, Shiwei Liu, Jiawei Zhao, Yuandong Tian, and Zhangyang Wang. From galore to welore: How low-rank weights non-uniformly emerge from low-rank gradients. *arXiv preprint arXiv: 2407.11239*, 2024. [4](#page-3-1)
- <span id="page-11-9"></span>Sehoon Kim, Coleman Richard Charles Hooper, Amir Gholami, Zhen Dong, Xiuyu Li, Sheng Shen, Michael W. Mahoney, and Kurt Keutzer. SqueezeLLM: Dense-and-sparse quantization. In *ICML*, 2024. [3](#page-2-1)
- <span id="page-11-16"></span>Daiqing Li, Aleks Kamko, Ehsan Akhgari, Ali Sabet, Linmiao Xu, and Suhail Doshi. Playground v2.5: Three insights towards enhancing aesthetic quality in text-to-image generation, 2024a. [7,](#page-6-2) [18,](#page-17-2) [25](#page-24-0)
- <span id="page-11-4"></span>Muyang Li, Ji Lin, Yaoyao Ding, Zhijian Liu, Jun-Yan Zhu, and Song Han. Gan compression: Efficient architectures for interactive conditional gans. In *CVPR*, 2020. [3](#page-2-1)
- <span id="page-11-6"></span>Muyang Li, Ji Lin, Chenlin Meng, Stefano Ermon, Song Han, and Jun-Yan Zhu. Efficient spatially sparse inference for conditional gans and diffusion models. In *NeurIPS*, 2022. [3,](#page-2-1) [7](#page-6-2)
- <span id="page-11-7"></span>Muyang Li, Tianle Cai, Jiaxin Cao, Qinsheng Zhang, Han Cai, Junjie Bai, Yangqing Jia, Ming-Yu Liu, Kai Li, and Song Han. Distrifusion: Distributed parallel inference for high-resolution diffusion models. In *CVPR*, 2024b. [3,](#page-2-1) [7](#page-6-2)
- <span id="page-11-5"></span>Xiuyu Li, Yijiang Liu, Long Lian, Huanrui Yang, Zhen Dong, Daniel Kang, Shanghang Zhang, and Kurt Keutzer. Q-diffusion: Quantizing diffusion models. In *ICCV*, 2023a. [3,](#page-2-1) [7,](#page-6-2) [27](#page-26-1)

- <span id="page-12-5"></span>Yanyu Li, Huan Wang, Qing Jin, Ju Hu, Pavlo Chemerys, Yun Fu, Yanzhi Wang, Sergey Tulyakov, and Jian Ren. Snapfusion: Text-to-image diffusion model on mobile devices within two seconds. *NeurIPS*, 2023b. [3](#page-2-1)
- <span id="page-12-12"></span>Yixiao Li, Yifan Yu, Qingru Zhang, Chen Liang, Pengcheng He, Weizhu Chen, and Tuo Zhao. LoSparse: Structured compression of large language models based on low-rank and sparse approximation. In *ICML*, volume 202. PMLR, 2023c. [4](#page-3-1)
- <span id="page-12-13"></span>Yixiao Li, Yifan Yu, Chen Liang, Nikos Karampatziakis, Pengcheng He, Weizhu Chen, and Tuo Zhao. Loftq: Lora-fine-tuning-aware quantization for large language models. In *ICLR*, 2024c. [4](#page-3-1)
- <span id="page-12-1"></span>Ji Lin, Jiaming Tang, Haotian Tang, Shang Yang, Wei-Ming Chen, Wei-Chen Wang, Guangxuan Xiao, Xingyu Dang, Chuang Gan, and Song Han. Awq: Activation-aware weight quantization for on-device llm compression and acceleration. In *MLSys*, 2024. [2,](#page-1-4) [3,](#page-2-1) [5,](#page-4-4) [27](#page-26-1)
- <span id="page-12-9"></span>Yujun Lin, Haotian Tang, Shang Yang, Zhekai Zhang, Guangxuan Xiao, Chuang Gan, and Song Han. Qserve: W4a8kv4 quantization and system co-design for efficient llm serving. In *MLSys*, 2025. [3,](#page-2-1) [4,](#page-3-1) [27](#page-26-1)
- <span id="page-12-6"></span>Songhua Liu, Weihao Yu, Zhenxiong Tan, and Xinchao Wang. Linfusion: 1 gpu, 1 minute, 16k image. *arXiv preprint arXiv:2409.02097*, 2024a. [3](#page-2-1)
- <span id="page-12-11"></span>Wenxuan Liu and Saiqian Zhang. Hq-dit: Efficient diffusion transformer with fp4 hybrid quantization. *arXiv preprint arXiv:2405.19751*, 2024. [3](#page-2-1)
- <span id="page-12-10"></span>Xuewen Liu, Zhikai Li, Junrui Xiao, and Qingyi Gu. Enhanced distribution alignment for post-training quantization of diffusion models. *arXiv preprint arXiv:2401.04585*, 2024b. [3](#page-2-1)
- <span id="page-12-15"></span>Zechun Liu, Changsheng Zhao, Igor Fedorov, Bilge Soran, Dhruv Choudhary, Raghuraman Krishnamoorthi, Vikas Chandra, Yuandong Tian, and Tijmen Blankevoort. Spinquant–llm quantization with learned rotations. *arXiv preprint arXiv:2405.16406*, 2024c. [4](#page-3-1)
- <span id="page-12-16"></span>Lllyasviel. [major update] bitsandbytes guidelines and flux · lllyasviel stable-diffusionwebui-forge · discussion #981, 2024. URL [https://github.com/lllyasviel/](https://github.com/lllyasviel/stable-diffusion-webui-forge/discussions/981) [stable-diffusion-webui-forge/discussions/981](https://github.com/lllyasviel/stable-diffusion-webui-forge/discussions/981). [7](#page-6-2)
- <span id="page-12-2"></span>Cheng Lu, Yuhao Zhou, Fan Bao, Jianfei Chen, Chongxuan Li, and Jun Zhu. Dpm-solver: A fast ode solver for diffusion probabilistic model sampling in around 10 steps. In *NeurIPS*, 2022. [3](#page-2-1)
- <span id="page-12-4"></span>Simian Luo, Yiqin Tan, Longbo Huang, Jian Li, and Hang Zhao. Latent consistency models: Synthesizing high-resolution images with few-step inference. *arXiv preprint arXiv: 2310.04378*, 2023. [3](#page-2-1)
- <span id="page-12-18"></span>Shuming Ma, Hongyu Wang, Lingxiao Ma, Lei Wang, Wenhui Wang, Shaohan Huang, Li Dong, Ruiping Wang, Jilong Xue, and Furu Wei. The era of 1-bit llms: All large language models are in 1.58 bits. *arXiv preprint arXiv:2402.17764*, 2024a. [27](#page-26-1)
- <span id="page-12-8"></span>Xinyin Ma, Gongfan Fang, Michael Bi Mi, and Xinchao Wang. Learning-to-cache: Accelerating diffusion transformer via layer caching. *NeurIPS*, 2024b. [3](#page-2-1)
- <span id="page-12-7"></span>Xinyin Ma, Gongfan Fang, and Xinchao Wang. Deepcache: Accelerating diffusion models for free. In *CVPR*, 2024c. [3](#page-2-1)
- <span id="page-12-17"></span>Pascal Massart. *Concentration inequalities and model selection: Ecole d'Eté de Probabilités de Saint-Flour XXXIII-2003*. Springer, 2007. [18](#page-17-2)
- <span id="page-12-3"></span>Chenlin Meng, Ruiqi Gao, Diederik P Kingma, Stefano Ermon, Jonathan Ho, and Tim Salimans. On distillation of guided diffusion models. *arXiv preprint arXiv:2210.03142*, 2022a. [3](#page-2-1)
- <span id="page-12-0"></span>Chenlin Meng, Yutong He, Yang Song, Jiaming Song, Jiajun Wu, Jun-Yan Zhu, and Stefano Ermon. SDEdit: Guided image synthesis and editing with stochastic differential equations. In *ICLR*, 2022b. [2](#page-1-4)
- <span id="page-12-14"></span>Fanxu Meng, Zhaohui Wang, and Muhan Zhang. Pissa: Principal singular values and singular vectors adaptation of large language models. *NeurIPS*, 2024. [4](#page-3-1)

- <span id="page-13-13"></span>Leon Mirsky. Symmetric gauge functions and unitarily invariant norms. *The quarterly journal of mathematics*, 11(1):50–59, 1960. [6](#page-5-4)
- <span id="page-13-3"></span>NVIDIA. Nvidia blackwell architecture technical brief, 2024. URL [https://resources.](https://resources.nvidia.com/en-us-blackwell-architecture) [nvidia.com/en-us-blackwell-architecture](https://resources.nvidia.com/en-us-blackwell-architecture). [2](#page-1-4)
- <span id="page-13-17"></span>NVIDIA Corporation. *Block Scaling in cuDNN Frontend API*, 2025. URL [https:](https://docs.nvidia.com/deeplearning/cudnn/frontend/latest/operations/BlockScaling.html) [//docs.nvidia.com/deeplearning/cudnn/frontend/latest/operations/](https://docs.nvidia.com/deeplearning/cudnn/frontend/latest/operations/BlockScaling.html) [BlockScaling.html](https://docs.nvidia.com/deeplearning/cudnn/frontend/latest/operations/BlockScaling.html). [19](#page-18-1)
- <span id="page-13-15"></span>Gaurav Parmar, Richard Zhang, and Jun-Yan Zhu. On aliased resizing and surprising subtleties in gan evaluation. In *CVPR*, 2022. [7](#page-6-2)
- <span id="page-13-16"></span>Gaurav Parmar, Taesung Park, Srinivasa Narasimhan, and Jun-Yan Zhu. One-step image translation with text-to-image models. *arXiv preprint arXiv:2403.12036*, 2024. [9](#page-8-2)
- <span id="page-13-5"></span>William Peebles and Saining Xie. Scalable diffusion models with transformers. In *ICCV*, 2023. [3,](#page-2-1) [4,](#page-3-1) [7](#page-6-2)
- <span id="page-13-2"></span>Dustin Podell, Zion English, Kyle Lacey, Andreas Blattmann, Tim Dockhorn, Jonas Müller, Joe Penna, and Robin Rombach. Sdxl: Improving latent diffusion models for high-resolution image synthesis. In *ICLR*, 2024. [2,](#page-1-4) [3,](#page-2-1) [7,](#page-6-2) [18](#page-17-2)
- <span id="page-13-18"></span>Alec Radford, Jong Wook Kim, Chris Hallacy, Aditya Ramesh, Gabriel Goh, Sandhini Agarwal, Girish Sastry, Amanda Askell, Pamela Mishkin, Jack Clark, et al. Learning transferable visual models from natural language supervision. In *ICML*, 2021. [20](#page-19-1)
- <span id="page-13-1"></span>Robin Rombach, Andreas Blattmann, Dominik Lorenz, Patrick Esser, and Björn Ommer. Highresolution image synthesis with latent diffusion models. In *CVPR*, 2022. [2,](#page-1-4) [3](#page-2-1)
- <span id="page-13-4"></span>Olaf Ronneberger, Philipp Fischer, and Thomas Brox. U-net: Convolutional networks for biomedical image segmentation. In *Medical Image Computing and Computer-Assisted Intervention–MICCAI 2015: 18th International Conference, Munich, Germany, October 5-9, 2015, Proceedings, Part III 18*, pp. 234–241. Springer, 2015. [3,](#page-2-1) [7](#page-6-2)
- <span id="page-13-0"></span>Nataniel Ruiz, Yuanzhen Li, Varun Jampani, Yael Pritch, Michael Rubinstein, and Kfir Aberman. Dreambooth: Fine tuning text-to-image diffusion models for subject-driven generation. In *CVPR*, 2023. [2](#page-1-4)
- <span id="page-13-7"></span>Tim Salimans and Jonathan Ho. Progressive distillation for fast sampling of diffusion models. In *ICLR*, 2021. [3](#page-2-1)
- <span id="page-13-9"></span>Axel Sauer, Dominik Lorenz, Andreas Blattmann, and Robin Rombach. Adversarial diffusion distillation. In *ECCV*, 2024. [3,](#page-2-1) [7,](#page-6-2) [18](#page-17-2)
- <span id="page-13-10"></span>Yuzhang Shang, Zhihang Yuan, Bin Xie, Bingzhe Wu, and Yan Yan. Post-training quantization on diffusion models. In *CVPR*, 2023. [3](#page-2-1)
- <span id="page-13-6"></span>Jascha Sohl-Dickstein, Eric Weiss, Niru Maheswaranathan, and Surya Ganguli. Deep unsupervised learning using nonequilibrium thermodynamics. In *ICML*, 2015. [3](#page-2-1)
- <span id="page-13-8"></span>Yang Song, Prafulla Dhariwal, Mark Chen, and Ilya Sutskever. Consistency models. In *ICML*, 2023. [3](#page-2-1)
- <span id="page-13-12"></span>Yang Sui, Yanyu Li, Anil Kag, Yerlan Idelbayev, Junli Cao, Ju Hu, Dhritiman Sagar, Bo Yuan, Sergey Tulyakov, and Jian Ren. Bitsfusion: 1.99 bits weight quantization of diffusion model. In *NeurIPS*, 2024. [3](#page-2-1)
- <span id="page-13-11"></span>Siao Tang, Xin Wang, Hong Chen, Chaoyu Guan, Zewen Wu, Yansong Tang, and Wenwu Zhu. Post-training quantization with progressive calibration and activation relaxing for text-to-image diffusion models. In *ECCV*, 2024. [3](#page-2-1)
- <span id="page-13-14"></span>Jack Urbanek, Florian Bordes, Pietro Astolfi, Mary Williamson, Vasu Sharma, and Adriana Romero-Soriano. A picture is worth more than 77 text tokens: Evaluating clip-style models on dense captions. In *CVPR*, 2024. [7,](#page-6-2) [18](#page-17-2)

- <span id="page-14-8"></span>Changyuan Wang, Ziwei Wang, Xiuwei Xu, Yansong Tang, Jie Zhou, and Jiwen Lu. Towards accurate post-training quantization for diffusion models. In *CVPR*, 2024a. [3](#page-2-1)
- <span id="page-14-10"></span>Haoxuan Wang, Yuzhang Shang, Zhihang Yuan, Junyi Wu, and Yan Yan. Quest: Low-bit diffusion model quantization via efficient selective finetuning. *arXiv preprint arXiv:2402.03666*, 2024b. [3](#page-2-1)
- <span id="page-14-18"></span>Hongyu Wang, Shuming Ma, Li Dong, Shaohan Huang, Huaijie Wang, Lingxiao Ma, Fan Yang, Ruiping Wang, Yi Wu, and Furu Wei. Bitnet: Scaling 1-bit transformers for large language models. *arXiv preprint arXiv:2310.11453*, 2023a. [27](#page-26-1)
- <span id="page-14-6"></span>Jiannan Wang, Jiarui Fang, Aoyu Li, and PengCheng Yang. Pipefusion: Displaced patch pipeline parallelism for inference of diffusion transformer models. *arXiv preprint arXiv:2405.14430*, 2024c. [3](#page-2-1)
- <span id="page-14-17"></span>Jianyi Wang, Kelvin CK Chan, and Chen Change Loy. Exploring clip for assessing the look and feel of images. In *AAAI*, 2023b. [7,](#page-6-2) [20](#page-19-1)
- <span id="page-14-9"></span>Junyi Wu, Haoxuan Wang, Yuzhang Shang, Mubarak Shah, and Yan Yan. Ptq4dit: Post-training quantization for diffusion transformers. In *NeurIPS*, 2024. [3](#page-2-1)
- <span id="page-14-1"></span>Guangxuan Xiao, Ji Lin, Mickael Seznec, Hao Wu, Julien Demouth, and Song Han. Smoothquant: Accurate and efficient post-training quantization for large language models. In *ICML*, 2023. [2,](#page-1-4) [3,](#page-2-1) [5,](#page-4-4) [7,](#page-6-2) [19,](#page-18-1) [27](#page-26-1)
- <span id="page-14-14"></span>Enze Xie, Junsong Chen, Junyu Chen, Han Cai, Haotian Tang, Yujun Lin, Zhekai Zhang, Muyang Li, Ligeng Zhu, Yao Lu, et al. Sana: Efficient high-resolution image synthesis with linear diffusion transformers. *ICLR*, 2025. [7,](#page-6-2) [18](#page-17-2)
- <span id="page-14-15"></span>Jiazheng Xu, Xiao Liu, Yuchen Wu, Yuxuan Tong, Qinkai Li, Ming Ding, Jie Tang, and Yuxiao Dong. Imagereward: Learning and evaluating human preferences for text-to-image generation. *NeurIPS*, 2024a. [7](#page-6-2)
- <span id="page-14-13"></span>Yuhui Xu, Lingxi Xie, Xiaotao Gu, Xin Chen, Heng Chang, Hengheng Zhang, Zhengsu Chen, Xiaopeng Zhang, and Qi Tian. Qa-lora: Quantization-aware low-rank adaptation of large language models. In *ICLR*, 2024b. [4](#page-3-1)
- <span id="page-14-7"></span>Yuewei Yang, Xiaoliang Dai, Jialiang Wang, Peizhao Zhang, and Hongbo Zhang. Efficient quantization strategies for latent diffusion models. *arXiv preprint arXiv:2312.05431*, 2023. [3](#page-2-1)
- <span id="page-14-12"></span>Zhewei Yao, Xiaoxia Wu, Cheng Li, Stephen Youn, and Yuxiong He. Exploring post-training quantization in llms from comprehensive study to low rank compensation. In *AAAI*, 2024. [4,](#page-3-1) [10](#page-9-2)
- <span id="page-14-5"></span>Tianwei Yin, Michaël Gharbi, Taesung Park, Richard Zhang, Eli Shechtman, Fredo Durand, and William T Freeman. Improved distribution matching distillation for fast image synthesis. In *NeurIPS*, 2024a. [3](#page-2-1)
- <span id="page-14-4"></span>Tianwei Yin, Michaël Gharbi, Richard Zhang, Eli Shechtman, Fredo Durand, William T Freeman, and Taesung Park. One-step diffusion with distribution matching distillation. In *CVPR*, 2024b. [3](#page-2-1)
- <span id="page-14-11"></span>Zhihang Yuan, Yuzhang Shang, Yue Song, Qiang Wu, Yan Yan, and Guangyu Sun. Asvd: Activationaware singular value decomposition for compressing large language models. *arXiv preprint arXiv: 2312.05821*, 2023. [4](#page-3-1)
- <span id="page-14-0"></span>Lvmin Zhang, Anyi Rao, and Maneesh Agrawala. Adding conditional control to text-to-image diffusion models. In *ICCV*, 2023. [2](#page-1-4)
- <span id="page-14-2"></span>Qinsheng Zhang and Yongxin Chen. Fast sampling of diffusion models with exponential integrator. In *ICLR*, 2022. [3](#page-2-1)
- <span id="page-14-3"></span>Qinsheng Zhang, Molei Tao, and Yongxin Chen. gddim: Generalized denoising diffusion implicit models. In *ICLR*, 2022. [3](#page-2-1)
- <span id="page-14-16"></span>Richard Zhang, Phillip Isola, Alexei A Efros, Eli Shechtman, and Oliver Wang. The unreasonable effectiveness of deep features as a perceptual metric. In *CVPR*, 2018. [7](#page-6-2)

- <span id="page-15-4"></span>Jiawei Zhao, Zhenyu Zhang, Beidi Chen, Zhangyang Wang, Anima Anandkumar, and Yuandong Tian. GaLore: Memory-efficient LLM training by gradient low-rank projection. In *ICML*, 2024a. [4](#page-3-1)
- <span id="page-15-3"></span>Tianchen Zhao, Tongcheng Fang, Enshu Liu, Wan Rui, Widyadewi Soedarmadji, Shiyao Li, Zinan Lin, Guohao Dai, Shengen Yan, Huazhong Yang, et al. Vidit-q: Efficient and accurate quantization of diffusion transformers for image and video generation. *arXiv preprint arXiv:2406.02540*, 2024b. [3,](#page-2-1) [7](#page-6-2)
- <span id="page-15-1"></span>Tianchen Zhao, Xuefei Ning, Tongcheng Fang, Enshu Liu, Guyue Huang, Zinan Lin, Shengen Yan, Guohao Dai, and Yu Wang. Mixdq: Memory-efficient few-step text-to-image diffusion models with metric-decoupled mixed precision quantization. In *ECCV*, 2024c. [3,](#page-2-1) [7](#page-6-2)
- <span id="page-15-0"></span>Yilong Zhao, Chien-Yu Lin, Kan Zhu, Zihao Ye, Lequn Chen, Size Zheng, Luis Ceze, Arvind Krishnamurthy, Tianqi Chen, and Baris Kasikci. Atom: Low-bit quantization for efficient and accurate llm serving. *MLSys*, 2024d. [3,](#page-2-1) [27](#page-26-1)
- <span id="page-15-2"></span>Xingyu Zheng, Haotong Qin, Xudong Ma, Mingyuan Zhang, Haojie Hao, Jiakai Wang, Zixiang Zhao, Jinyang Guo, and Xianglong Liu. Binarydm: Towards accurate binarization of diffusion model. *arXiv preprint arXiv:2404.05662*, 2024. [3](#page-2-1)

#### A PROOFS

#### A.1 Proof of Proposition 4.1

**Proposition 4.1.** The quantization error  $E(X, W) = ||XW - Q(X)Q(W)||_F$  in Equation 3 can be decomposed as follows:

$$E(X, W) \le ||X||_F ||W - Q(W)||_F + ||X - Q(X)||_F (||W||_F + ||W - Q(W)||_F).$$
 (9)

Proof.

$$\begin{split} & \| \boldsymbol{X} \boldsymbol{W} - Q(\boldsymbol{X}) Q(\boldsymbol{W}) \|_F \\ = & \| \boldsymbol{X} \boldsymbol{W} - \boldsymbol{X} Q(\boldsymbol{W}) + \boldsymbol{X} Q(\boldsymbol{W}) - Q(\boldsymbol{X}) Q(\boldsymbol{W}) \|_F \\ \leq & \| \boldsymbol{X} (\boldsymbol{W} - Q(\boldsymbol{W})) \|_F + \| (\boldsymbol{X} - Q(\boldsymbol{X})) Q(\boldsymbol{W}) \|_F \\ \leq & \| \boldsymbol{X} \|_F \| \boldsymbol{W} - Q(\boldsymbol{W}) \|_F + \| \boldsymbol{X} - Q(\boldsymbol{X}) \|_F \| Q(\boldsymbol{W}) \|_F \\ \leq & \| \boldsymbol{X} \|_F \| \boldsymbol{W} - Q(\boldsymbol{W}) \|_F + \| \boldsymbol{X} - Q(\boldsymbol{X}) \|_F \| \boldsymbol{W} - (\boldsymbol{W} - Q(\boldsymbol{W})) \|_F \\ \leq & \| \boldsymbol{X} \|_F \| \boldsymbol{W} - Q(\boldsymbol{W}) \|_F + \| \boldsymbol{X} - Q(\boldsymbol{X}) \|_F (\| \boldsymbol{W} \|_F + \| \boldsymbol{W} - Q(\boldsymbol{W}) \|_F). \end{split}$$

#### A.2 Proof of Proposition 4.2

**Proposition 4.2.** For any tensor  $\mathbf{R}$  and quantization method described in Equation 1 as  $Q(\mathbf{R}) = s_{\mathbf{R}} \cdot Q_{\mathbf{R}}$ . Assuming the elements of  $\mathbf{R}$  follow a distribution that satisfies the following regularity condition: There exists a constant c such that

$$\mathbb{E}\left[\max(|\mathbf{R}|)\right] \le c \cdot \mathbb{E}\left[\|\mathbf{R}\|_{E}\right]. \tag{10}$$

<span id="page-16-2"></span><span id="page-16-1"></span><span id="page-16-0"></span>

Then, we have

$$\mathbb{E}\left[\|\boldsymbol{R} - Q(\boldsymbol{R})\|_{F}\right] \leq \frac{c\sqrt{\operatorname{size}(\boldsymbol{R})}}{q_{\max}} \cdot \mathbb{E}\left[\|\boldsymbol{R}\|_{F}\right]$$
(11)

where  $size(\mathbf{R})$  denotes the number of elements in  $\mathbf{R}$ . Especially if the elements of  $\mathbf{R}$  follow a normal distribution, Equation 10 holds for  $c = \sqrt{\frac{\log(size(\mathbf{R}))\pi}{size(\mathbf{R})}}$ .

Proof.

$$\begin{split} & \| \boldsymbol{R} - Q(\boldsymbol{R}) \|_F \\ &= \| \boldsymbol{R} - s_{\boldsymbol{R}} \cdot \boldsymbol{Q}_{\boldsymbol{R}} \|_F \\ &= \left\| s_{\boldsymbol{R}} \cdot \frac{\boldsymbol{R}}{s_{\boldsymbol{R}}} - s_{\boldsymbol{R}} \cdot \operatorname{round} \left( \frac{\boldsymbol{R}}{s_{\boldsymbol{R}}} \right) \right\|_F \\ &= |s_{\boldsymbol{R}}| \left\| \frac{\boldsymbol{R}}{s_{\boldsymbol{R}}} - \operatorname{round} \left( \frac{\boldsymbol{R}}{s_{\boldsymbol{R}}} \right) \right\|_F. \end{split}$$

So,

$$\begin{split} & \mathbb{E}\left[\left\|\boldsymbol{R} - Q(\boldsymbol{R})\right\|_F\right] \\ \leq & \mathbb{E}\left[\left|s_{\boldsymbol{R}}\right|\right] \sqrt{\operatorname{size}(\boldsymbol{R})} \\ = & \frac{\sqrt{\operatorname{size}(\boldsymbol{R})}}{q_{\max}} \cdot \mathbb{E}\left[\max(|\boldsymbol{R}|)\right] \\ \leq & \frac{c\sqrt{\operatorname{size}(\boldsymbol{R})}}{q_{\max}} \cdot \mathbb{E}\left[\left\|\boldsymbol{R}\right\|_F\right] \end{split}$$

Especially, if the elements of R follows a normal distribution, we have

<span id="page-16-3"></span>
$$\mathbb{E}\left[\max(|\mathbf{R}|)\right] \le \sigma \sqrt{2\log\left(\operatorname{size}(\mathbf{R})\right)} \tag{12}$$

<span id="page-17-2"></span>where σ is the std deviation of the normal distribution. Equation [12](#page-16-3) comes from the maximal inequality of Gaussian variables (Lemma 2.3 in [Massart](#page-12-17) [\(2007\)](#page-12-17)).

On the other hand,

<span id="page-17-4"></span><span id="page-17-3"></span>
$$\mathbb{E}\left[\|\boldsymbol{R}\|_{F}\right]$$

$$=\mathbb{E}\left[\sqrt{\sum_{x\in\boldsymbol{R}}x^{2}}\right]$$

$$\geq\mathbb{E}\left[\frac{\sum_{x\in\boldsymbol{R}}|x|}{\sqrt{\operatorname{size}(\boldsymbol{R})}}\right]$$

$$=\sigma\sqrt{\frac{2\operatorname{size}(\boldsymbol{R})}{\pi}},$$
(13)

where Equation [13](#page-17-3) comes from Cauchy-Schwartz inequality and Equation [14](#page-17-4) comes from the expectation of half-normal distribution.

Together, we have that for a normal distribution,

$$\begin{split} & \mathbb{E}\left[\max(|\boldsymbol{R}|)\right] \\ \leq & \sigma \sqrt{2\log\left(\text{size}(\boldsymbol{R})\right)} \\ \leq & \sqrt{\frac{\log\left(\text{size}(\boldsymbol{R})\right)\pi}{\text{size}(\boldsymbol{R})}} \mathbb{E}\left[\|\boldsymbol{R}\|_F\right]. \end{split}$$

In other words, Equation [10](#page-16-2) holds for c = qlog(size(R))π size(R) .

# <span id="page-17-0"></span>B BENCHMARK MODELS

We benchmark our methods using the following six text-to-image models:

- FLUX.1 [\(Black-Forest-Labs,](#page-10-0) [2024\)](#page-10-0) is the SoTA open-sourced DiT-based diffusion model. It consists of 19 joint attention blocks [\(Esser et al.,](#page-11-3) [2024\)](#page-11-3) and 38 parallel attention blocks [\(Dehghani](#page-10-12) [et al.,](#page-10-12) [2023\)](#page-10-12), totaling 12B parameters. We evaluate both the 50-step guidance-distilled (FLUX.1 dev) and 4-step timestep-distilled (FLUX.1-schnell) variants.
- PixArt-Σ [\(Chen et al.,](#page-10-9) [2024a\)](#page-10-9) is another DiT-based model. Instead of using joint attention, it stacks 28 attention blocks composed of self-attention, cross-attention, and feed-forward layers, amounting to 600M parameters. We evaluate it on the default 20-step setting.
- SANA [\(Xie et al.,](#page-14-14) [2025\)](#page-14-14) is a 1.6B DiT model. It utilizes a 32× compression autoencoder [\(Chen](#page-10-13) [et al.,](#page-10-13) [2025\)](#page-10-13) and replaces Softmax attention with linear attention to accelerate image generation.
- Stable Diffusion XL (SDXL) is a widely-used UNet-based model with 2.6B parameters [\(Podell](#page-13-2) [et al.,](#page-13-2) [2024\)](#page-13-2). It predicts noise with three resolution scales. The highest-resolution stage is processed entirely by ResBlocks [\(He et al.,](#page-11-19) [2016\)](#page-11-19), while the other two stages jointly use ResBlocks and attention layers. Like PixArt-Σ, SDXL uses cross-attention layers for text conditioning. We evaluate it in the 30-step setting, along with its 4-step distilled variant, SDXL-Turbo [\(Sauer et al.,](#page-13-9) [2024\)](#page-13-9).

# <span id="page-17-1"></span>C BENCHMARK DATASETS

To assess the generalization capability of our method, we adopt two distinct prompt sets with varying styles for benchmarking:

- MJHQ-30K [\(Li et al.,](#page-11-16) [2024a\)](#page-11-16) consists of 30K samples from Midjourney with 10 common categories, 3K samples each. We randomly select 5K prompts from this dataset to evaluate model performance on artistic image generation.
- Densely Captioned Images (DCI) [\(Urbanek et al.,](#page-13-14) [2024\)](#page-13-14) is a dataset containing ∼8K images with detailed human-annotated captions, averaging over 1,000 words. For our experiments, we use

<span id="page-18-1"></span>the summarized version (sDCI), where captions are condensed to 77 tokens using large language models (LLMs) to accommodate diffusion models. Similarly, we randomly sample 5K prompts for realistic image generation.

### <span id="page-18-0"></span>D IMPLEMENTATION DETAILS

For the 8-bit setting, we use per-token dynamic activation quantization and per-channel weight quantization with a low-rank branch of rank 16. For the 4-bit setting, we adopt per-group symmetric quantization for both activations and weights, along with a low-rank branch of rank 32. INT4 quantization uses a group size of 64 with 16-bit scales. We use NVFP4 for FP4 quantization, which has native hardware support of group size of 16 with FP8 scales on Blackwell GPUs (NVIDIA Corporation, 2025). We use GPTQ (Frantar et al., 2023) to quantize the residual weights. For FLUX.1 models, the inputs of linear layers in adaptive normalization are kept in 16 bits (*i.e.*, W4A16). For other models, key and value projections in the cross-attention are retained at 16 bits since their latency only covers less than 5% of total runtime.

The smoothing factor  $\lambda \in \mathbb{R}^m$  is a per-channel vector whose i-th element is computed as  $\lambda_i = \max(|X_{:,i}|)^{\alpha}/\max(|W_{i,:}|)^{1-\alpha}$  following SmoothQuant (Xiao et al., 2023) Here,  $X \in \mathbb{R}^{b \times m}$  and  $W \in \mathbb{R}^{m \times n}$ . It is decided offline by searching for the best migration strength  $\alpha$  for each layer to minimize the layer output mean squared error (MSE) after SVD on the calibration dataset.

# <span id="page-19-1"></span>E ADDITIONAL RESULTS

#### <span id="page-19-0"></span>E.1 VISUAL QUALITY RESULTS

We report extra quantitative quality results with additional metrics in Table [2.](#page-19-2) Specifically, CLIP IQA [\(Wang et al.,](#page-14-17) [2023b\)](#page-14-17) and CLIP Score [\(Hessel et al.,](#page-11-18) [2021\)](#page-11-18) assesses the image quality and text-image alignment with CLIP [\(Radford et al.,](#page-13-18) [2021\)](#page-13-18), respectively. Structural Similarity Index Measure (SSIM) is used to measure the luminance, contrast, and structure similarity of images produced by our 4-bit model against the original 16-bit model. We also visualize more qualitative comparsions in Figures [11,](#page-20-0) [12,](#page-20-1) [13,](#page-21-1) [14](#page-21-0) and [15.](#page-22-0)

<span id="page-19-2"></span>Table 2: Additional quantitative quality comparisons across different models. RTN stands for round-to-nearest. C.IQA means CLIP IQA, and C.SCR means CLIP Score.

|          |                             |           |          |           | MJHQ      |            | sDCI      |           |            |
|----------|-----------------------------|-----------|----------|-----------|-----------|------------|-----------|-----------|------------|
| Backbone | Model                       | Precision | Method   | Quality   |           | Similarity | Quality   |           | Similarity |
|          |                             |           |          | C.IQA (↑) | C.SCR (↑) | SSIM( ↑)   | C.IQA (↑) | C.SCR (↑) | SSIM (↑)   |
|          |                             | BF16      | –        | 0.952     | 26.0      | –          | 0.955     | 25.4      | –          |
|          | FLUX.1                      | INT W8A8  | Ours     | 0.953     | 26.0      | 0.748      | 0.955     | 25.4      | 0.697      |
|          | -dev<br>(50 Steps)          | W4A16     | NF4      | 0.947     | 25.8      | 0.748      | 0.951     | 25.4      | 0.697      |
|          |                             | INT W4A4  | Ours     | 0.950     | 25.8      | 0.797      | 0.951     | 25.3      | 0.751      |
|          |                             | NVFP W4A4 | Ours     | 0.952     | 25.8      | 0.808      | 0.955     | 25.4      | 0.768      |
|          |                             | BF16      | –        | 0.938     | 26.6      | –          | 0.932     | 26.2      | –          |
|          | FLUX.1                      | INT W8A8  | Ours     | 0.938     | 26.6      | 0.844      | 0.932     | 26.2      | 0.811      |
|          | -schnell<br>(4 Steps)       | W4A16     | NF4      | 0.941     | 26.6      | 0.713      | 0.933     | 26.2      | 0.674      |
|          |                             | INT W4A4  | Ours     | 0.937     | 26.5      | 0.720      | 0.932     | 26.2      | 0.681      |
|          |                             | NVFP W4A4 | Ours     | 0.939     | 26.6      | 0.745      | 0.932     | 26.1      | 0.712      |
|          | PixArt-Σ<br>(20 Steps)      | FP16      | –        | 0.944     | 26.8      | –          | 0.966     | 26.1      | –          |
| DiT      |                             | INT W8A8  | ViDiT-Q  | 0.948     | 26.7      | 0.815      | 0.966     | 26.1      | 0.756      |
|          |                             | INT W8A8  | Ours     | 0.947     | 26.8      | 0.849      | 0.967     | 26.0      | 0.800      |
|          |                             | INT W4A8  | ViDiT-Q  | 0.912     | 25.7      | 0.356      | 0.917     | 25.4      | 0.295      |
|          |                             | INT W4A4  | ViDiT-Q  | 0.185     | 13.3      | 0.077      | 0.176     | 13.3      | 0.080      |
|          |                             | INT W4A4  | Ours     | 0.926     | 26.6      | 0.655      | 0.948     | 26.1      | 0.577      |
|          |                             | NVFP W4A4 | Ours     | 0.938     | 26.7      | 0.692      | 0.956     | 26.1      | 0.618      |
|          | SANA<br>-1.6B<br>(20 Steps) | BF16      | –        | 0.934     | 26.8      | –          | 0.958     | 26.4      | –          |
|          |                             | INT W4A4  | RTN      | 0.915     | 26.9      | 0.604      | 0.943     | 26.4      | 0.538      |
|          |                             | INT W4A4  | Ours     | 0.926     | 26.9      | 0.710      | 0.951     | 26.4      | 0.649      |
|          |                             | NVFP W4A4 | RTN      | 0.929     | 26.8      | 0.694      | 0.953     | 26.4      | 0.626      |
|          |                             | NVFP W4A4 | Ours     | 0.932     | 26.9      | 0.755      | 0.955     | 26.4      | 0.701      |
|          | SDXL<br>-Turbo<br>(4 Steps) | FP16      | –        | 0.926     | 26.5      | –          | 0.913     | 26.5      | –          |
|          |                             | INT W8A8  | MixDQ    | 0.922     | 26.5      | 0.763      | 0.907     | 26.5      | 0.750      |
| UNet     |                             | INT W8A8  | Ours     | 0.925     | 26.5      | 0.821      | 0.912     | 26.5      | 0.808      |
|          |                             | INT W4A8  | MixDQ    | 0.893     | 25.9      | 0.512      | 0.895     | 26.1      | 0.493      |
|          |                             | INT W4A4  | MixDQ    | 0.556     | 13.1      | 0.289      | 0.548     | 11.9      | 0.296      |
|          |                             | INT W4A4  | Ours     | 0.915     | 26.5      | 0.631      | 0.894     | 26.8      | 0.614      |
|          |                             | FP W4A4   | Ours     | 0.919     | 26.5      | 0.663      | 0.902     | 26.6      | 0.649      |
|          | SDXL<br>(30 Steps)          | FP16      | –        | 0.907     | 27.2      | –          | 0.911     | 26.5      | –          |
|          |                             | INT W8A8  | TensorRT | 0.905     | 26.7      | 0.733      | 0.901     | 26.1      | 0.697      |
|          |                             | INT W8A8  | Ours     | 0.912     | 27.0      | 0.843      | 0.910     | 26.3      | 0.814      |
|          |                             | INT W4A4  | Ours     | 0.878     | 26.7      | 0.717      | 0.862     | 26.2      | 0.672      |
|          |                             | NVFP W4A4 | Ours     | 0.892     | 26.8      | 0.739      | 0.877     | 26.4      | 0.701      |

<span id="page-20-0"></span>![](_page_20_Figure_1.webp)

<span id="page-20-1"></span>Prompt: *the word FLORIDA spelled out, with each letter having its own beach coastal theme* Figure 12: Qualitative visual results of FLUX.1-schnell on MJHQ.

<span id="page-21-1"></span>![](_page_21_Figure_1.jpeg)

*Mark II, 70mm lens, f 1. 8, amazing and breathtaking amazing, super realistic, super detailed, accent lighting, global illumination, 32k, production quality, depth of field, professional color grading, ultra detail, soft lighting, rtx lighting, studio lighting, ambient lighting, insane detail, extreme Fine Detail, Fine Detail, Sharp Focus, Diffuse Backlighting, Realistic Photography by Ishi Hako, Ray Tracing Global Illumination, Optics, Glowing, Shadows, Rough, Shimmering, Lumen Reflections, Screen Space Reflections, Grating, GB Displacement, ray tracing, 8k, anti aliasing SSAA, SSAO, MSAA, SMAA, CAA, EQAA, FKAA, TXAA, RTX, CGI, VFX, SFX, shaders, tone mapping, chromatic aberration, incredibly detailed and complex, no pole, orange, pink, yellow*

Figure 13: Qualitative visual results of PixArt-Σ on MJHQ.

<span id="page-21-0"></span>![](_page_21_Figure_4.webp)

Figure 14: Qualitative visual results of SDXL on MJHQ.

<span id="page-22-0"></span>![](_page_22_Figure_1.jpeg)

Figure 15: Qualitative visual results of SDXL-Turbo on MJHQ.

### <span id="page-23-0"></span>E.2 LORA RESULTS

In Figure [16,](#page-23-1) we showcase more visual results of applying the aforementioned five communitycontributed LoRAs of different styles [\(Realism,](https://huggingface.co/XLabs-AI/flux-RealismLora) [Ghibsky Illustration,](https://huggingface.co/aleksa-codes/flux-ghibsky-illustration) [Anime,](https://huggingface.co/alvdansen/sonny-anime-fixed) [Children Sketch,](https://huggingface.co/Shakker-Labs/FLUX.1-dev-LoRA-Children-Simple-Sketch) and [Yarn Art\)](https://huggingface.co/linoyts/yarn_art_Flux_LoRA) to our INT4 quantized models.

<span id="page-23-1"></span>![](_page_23_Figure_3.webp)

Figure 16: Additional LoRA results on FLUX.1-dev. When applying LoRAs, our INT4 model matches the image quality of the original BF16 model. See Appendix [F](#page-27-0) for the detailed used text prompts.

### <span id="page-24-0"></span>E.3 ADDITIONAL ABLATION OF SVDQUANT

<span id="page-24-1"></span>Table 3: Quantitative comparisons of different SVDQuant settings on MJHQ. NVFP4 outperforms INT4. SVDQuant leverages a low-rank branch to ease quantization, significantly enhancing image quality. It can further apply GPTQ to quantize the weight residual, further improving quality.

| Model            | Precision | Low-rank Branch | GPTQ | Image Reward (†) | LPIPS (↓) | PSNR (†) |
|------------------|-----------|-----------------|------|------------------|-----------|----------|
|                  | BF16      | -               | -    | 0.953            | -         | -        |
|                  |           | Х               | Х    | 0.908            | 0.322     | 18.5     |
|                  | INT4      | X               | ✓    | 0.933            | 0.297     | 19.1     |
|                  | 11/14     | ✓               | X    | 0.926            | 0.256     | 20.1     |
| FLUX.1-dev       |           | ✓               | ✓    | 0.935            | 0.223     | 21.0     |
|                  | NVFP4     | Х               | X    | 0.928            | 0.244     | 20.3     |
|                  |           | X               | ✓    | 0.936            | 0.204     | 21.5     |
|                  | 14 111 4  | ✓               | X    | 0.935            | 0.223     | 20.9     |
|                  |           | ✓               | ✓    | 0.937            | 0.208     | 21.4     |
|                  | BF16      | _               | -    | 0.968            | -         | -        |
|                  |           | Х               | X    | 0.962            | 0.345     | 16.3     |
|                  | INT4      | X               | ✓    | 0.962            | 0.317     | 16.8     |
|                  | 11117     | ✓               | X    | 0.957            | 0.289     | 17.6     |
| FLUX.1-schnell   |           | ✓               | ✓    | 0.951            | 0.258     | 18.3     |
|                  |           | X               | X    | 0.957            | 0.280     | 17.5     |
|                  | NVFP4     | X               | ✓    | 0.956            | 0.247     | 18.5     |
|                  | NVFP4     | ✓               | X    | 0.968            | 0.247     | 18.4     |
|                  |           | ✓               | ✓    | 0.968            | 0.227     | 19.0     |
|                  | BF16      | -               | -    | 0.944            | -         | -        |
|                  |           | Х               | X    | -1.226           | 0.762     | 9.1      |
|                  | INT4      | X               | ✓    | -0.902           | 0.763     | 9.9      |
|                  | 11114     | ✓               | X    | 0.858            | 0.356     | 17.0     |
| PixArt- $\Sigma$ |           | ✓               | ✓    | 0.878            | 0.323     | 17.6     |
|                  |           | X               | Х    | 0.660            | 0.517     | 14.8     |
|                  | NVFP4     | X               | ✓    | 0.696            | 0.480     | 15.6     |
|                  | NVFP4     | ✓               | X    | 0.945            | 0.290     | 18.0     |
|                  |           | ✓               | ✓    | 0.940            | 0.271     | 18.5     |
|                  | BF16      | -               | -    | 0.952            | -         | -        |
|                  |           | ×               | Х    | 0.894            | 0.339     | 15.3     |
|                  | INT4      | X               | ✓    | 0.881            | 0.288     | 16.4     |
|                  | 11114     | ✓               | X    | 0.922            | 0.234     | 17.4     |
| SANA-1.6B        |           | ✓               | ✓    | 0.935            | 0.220     | 17.8     |
|                  |           | Х               | X    | 0.932            | 0.237     | 17.3     |
|                  | NVFP4     | X               | ✓    | 0.927            | 0.202     | 18.3     |
|                  | 14 41.1 4 | <b>✓</b>        | X    | 0.957            | 0.188     | 18.7     |
|                  |           | ✓               | ✓    | 0.955            | 0.177     | 19.0     |

In Table 3, we provide additional quantitative ablation results of SVDQuant on the MJHQ prompt set (Li et al., 2024a). Across all models, NVFP4 outperforms INT4 due to its native support for smaller microscaling group sizes on Blackwell. SVDQuant leverages a low-rank branch to absorb outliers, significantly enhancing image quality in all settings. Additionally, it can incorporate GPTQ (Frantar et al., 2023) instead of round-to-nearest for weight quantization, further improving quality in most cases. Notably, combining SVDQuant with NVFP4 precision achieves the best results, reaching a PSNR of 21.5 on FLUX.1-dev, closely matching the image quality of the original 16-bit model. In Figure 17, we provide qualitative comparisons across different precision settings.

<span id="page-25-0"></span>![](_page_25_Figure_1.jpeg)

Figure 17: Qualitative comparisons of different precisions on MJHQ. NVFP4+SVDQuant yields the highest image fidelity.

### <span id="page-26-1"></span>E.4 LATENCY RESULTS

In Table [4,](#page-26-2) we compare FLUX latency on a laptop-level 4090 GPU across different precisions. Compared to INT8, 4-bit quantization delivers a 1.3× speedup. However, without optimization, SVDQuant incurs an 18% overhead due to the low-rank branch. By eliminating redundant memory access, Nunchaku achieves latency comparable to naive INT4.

<span id="page-26-2"></span>Table 4: Single-step latency comparisons of FLUX on a desktop-level 4090 GPU.

| Method       | BF16 | INT8 | Naïve INT4 | SVDQuant | SVDQuant +Nunchaku |
|--------------|------|------|------------|----------|--------------------|
| Latency (ms) | 657  | 282  | 212        | 250      | 218                |

### <span id="page-26-0"></span>E.5 TRADE-OFF OF INCREASING RANK

Figure [18](#page-26-3) presents the results of different rank r in SVDQuant on PixArt-Σ. Increasing the rank from 16 to 64 significantly enhances image quality but increases parameter and latency overhead. In our experiments, we select a rank of 32, which offers a decent quality with minor overhead.

<span id="page-26-3"></span>![](_page_26_Figure_7.webp)

Figure 18: Increasing the rank r of the low-rank branch in SVDQuant can enhance image quality, but it also leads to higher parameter and latency overhead.

#### E.6 TRADE-OFF BETWEEN QUALITY AND BITWIDTH

We evaluate LPIPS across different bitwidths for various quantization methods on PixArt-Σ and FLUX.1-schnell using the MJHQ dataset in Figure [19,](#page-26-4) with weights and activations sharing the same bitwidth. Following the convention [\(Xiao et al.,](#page-14-1) [2023;](#page-14-1) [Lin et al.,](#page-12-1) [2024;](#page-12-1) [2025;](#page-12-9) [Li et al.,](#page-11-5) [2023a;](#page-11-5) [Zhao](#page-15-0) [et al.,](#page-15-0) [2024d;](#page-15-0) [Dettmers et al.,](#page-10-1) [2022\)](#page-10-1), for bitwidths above 4, we apply per-channel quantization; for 4 or below, we use per-group quantization (group size 64). SVDQuant consistently outperforms naive quantization and SmoothQuant. Notably, on PixArt–Σ and FLUX.1-schnell, our 4-bit results match 7-bit and 6-bit naive quantization, respectively.

Our SVDQuant can still generate images in the 3-bit settings on both PixArt-Σ and FLUX.1-schnell, performing much better than SmoothQuant. Below this precision (e.g., W2A4 or W4A2), SVDQuant cannot produce images either since 2-bit symmetric quantization is essentially a ternary quantization. Prior work [\(Ma et al.,](#page-12-18) [2024a;](#page-12-18) [Wang et al.,](#page-14-18) [2023a\)](#page-14-18) has shown that ternary neural networks require quantization-aware training even for weight-only quantization to adapt the weights and activations to the low-bit distribution.

<span id="page-26-4"></span>![](_page_26_Figure_12.webp)

Figure 19: LPIPS of different quantization methods on PixArt-Σ and FLUX.1-schnell across different bitwidths.

# <span id="page-27-0"></span>F TEXT PROMPTS

Below we provide the text prompts we use in Figure [9](#page-9-0) (from left to right).

```
a man in armor with a beard and a sword
GHIBSKY style, a fisherman casting a line into a peaceful village lake
,→ surrounded by quaint cottages
girl, neck tuft, white hair, sheep horns, blue eyes, nm22 style
sketched style, A squirrel wearing glasses and reading a tiny book under
,→ an oak tree
a panda playing in the snow, yarn art style
The text prompts we use in Figure 16 are (in the rasterizing order):
A male secret agent in a tuxedo, holding a gun, standing in front of a
,→ burning building
A handsome man in a suit, 25 years old, cool, futuristic
A knight in shining armor, standing in front of a castle under siege
A knight fighting a fire-breathing dragon in front of a medieval castle,
,→ flames and smoke
A male wizard with a long white beard casting a lightning spell in the
,→ middle of a storm
A young woman with long flowing hair, standing on a mountain peak at dawn,
,→ overlooking a misty valley
GHIBSKY style, a cat on a windowsill gazing out at a starry night sky and
,→ distant city lights
GHIBSKY style, a quiet garden at twilight, with blooming flowers and the
,→ soft glow of lanterns lighting up the path
GHIBSKY style, a serene mountain lake with crystal-clear water,
,→ surrounded by towering pine trees and rocky cliffs
GHIBSKY style, an enchanted forest at night, with glowing mushrooms and
,→ fireflies lighting up the underbrush
GHIBSKY style, a peaceful beach town with colorful houses lining the
,→ shore and a calm ocean stretching out into the horizon
GHIBSKY style, a cozy living room with a view of a snow-covered forest,
,→ the fireplace crackling and a blanket draped over a comfy chair
a dog wearing a wizard hat, nm22 anime style
a girl looking at the stars, nm22 anime style
a fish swimming in a pond, nm22 style
a giraffe with a long scarf, nm22 style
a bird sitting on a branch, nm22 minimalist style
a girl wearing a flower crown, nm22 style
sketched style, A garden full of colorful butterflies and blooming
,→ flowers with a gentle breeze blowing
sketched style, A beach scene with kids building sandcastles and seagulls
,→ flying overhead
sketched style, A hot air balloon drifting peacefully over a patchwork of
,→ fields and forests below
sketched style, A sunny meadow with a girl in a flowy dress chasing
,→ butterflies
sketched style, A little boy dressed as a pirate, steering a toy ship on
,→ a small stream
sketched style, A small boat floating on a peaceful lake, surrounded by
,→ trees and mountains
a hot air balloon flying over mountains, yarn art style
a cat chasing a butterfly, yarn art style
a squirrel collecting acorns, yarn art style
a wizard casting a spell, yarn art style
a jellyfish floating in the ocean, yarn art style
a sea turtle swimming through a coral reef, yarn art style
```