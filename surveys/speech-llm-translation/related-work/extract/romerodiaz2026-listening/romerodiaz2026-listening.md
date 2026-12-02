**Source:** *Listening or Reading? Evaluating Speech Awareness in Chain-of-Thought Speech-to-Text Translation* — [PDF](https://www.isca-archive.org/interspeech_2026/romerodiaz26_interspeech.pdf)

![](_page_0_Picture_1.svg)

# Listening or Reading? Evaluating Speech Awareness in Chain-of-Thought Speech-to-Text Translation

Jacobo Romero-Díaz<sup>1</sup>, Gerard I. Gállego<sup>1,2</sup>, Oriol Pareras<sup>1</sup>, Federico Costa<sup>1,2</sup>, Javier Hernando<sup>1,2</sup>, Cristina España-Bonet<sup>1,3</sup>

<sup>1</sup> Barcelona Supercomputing Center, AI Institute, Spain
 <sup>2</sup> Universitat Politècnica de Catalunya, Spain
 <sup>3</sup> DFKI GmbH, Saarland Informatics Campus, Germany

gerard.ion.gallego@upc.edu, {oriol.pareras; federico.costa}@bsc.es

#### **Abstract**

Speech-to-Text Translation (S2TT) systems that cascade Automatic Speech Recognition (ASR) and Text-to-Text Translation (T2TT) are fundamentally limited by error propagation and the loss of prosodic cues. Chain-of-Thought (CoT) prompting was introduced to address these limitations by providing joint access to both speech and transcription during generation. In this study, we systematically evaluate CoT's actual speech awareness through input attribution analysis, assessment of robustness against corrupted transcripts, and prosody-awareness evaluation. Our results indicate that CoT largely replicates cascaded behavior, relying heavily on textual transcripts. By applying simple training interventions (e.g., injecting noisy transcripts in the CoT), we demonstrate enhanced model robustness and increased acoustic reliance. Our findings challenge the presumed benefits of CoT S2TT and emphasize the necessity for techniques that help integrate acoustic information into the translation process.

**Index Terms**: Speech-to-Text Translation, Speech Large Language Model, Chain-of-Thought, Cascade, Prosody

#### 1. Introduction

Speech-to-Text Translation (S2TT) refers to converting spoken utterances in one language into written text in another. Historically, S2TT systems were built by cascading an Automatic Speech Recognition (ASR) module, which first transcribes the speech, and a Text-to-Text Translation (T2TT) module which translates it into the target language [1]. Such *cascade* systems are simple but have two main limitations. First, they can suffer from error propagation, as the T2TT stage cannot correct transcription errors. Second, they cannot preserve information in speech that can be relevant for translation, such as prosody, including emphasis, or breaks that convey a certain meaning [2].

To address these limitations, alternative approaches have been proposed. In *Direct* S2TT models, speech is directly translated without intermediate text representations [3]. However, these systems tend to underperform cascade models, mostly due to the scarcity of large-scale parallel S2TT data. More recently, research has shifted toward Speech Large Language Models (SLLMs), introducing a new paradigm of *Chain-of-Thought* (CoT) or *multi-turn* S2TT [4, 5]. Similar to cascade systems, these models first generate the transcription and then produce the translation. The key difference is that they retain access to both the speech input and the transcription during translation. This design is expected to overcome the limitations of cascade models by improving robustness to error propagation and enabling the use of acoustic cues [4]. However, this assumption

has not Okay been thoroughly validated, and to the best of our knowledge, no prior work has systematically examined whether CoT provides such benefits over cascade S2TT.

In this work, we investigate the hypothesized benefits of CoT models across three complementary perspectives. First, we analyze internal mechanisms of a model with an interpretability method, quantifying the amount of information the model uses from the source speech utterance during translation (§2.2). Second, we evaluate robustness to error propagation by simulating noisy ASR outputs. Measuring translation quality under such conditions provides indirect evidence of whether the model exploits speech information to compensate for degraded transcripts (§2.3). Third, we assess prosody awareness of the model using the CONTRAPROST [6] benchmark (§2.4), which directly tests whether the model leverages acoustic cues beyond the transcript to disambiguate meaning when prosody affects translation. We complement these analyses with simple training strategies to encourage greater reliance on speech information during translation on CoT setups (§2.1).

### 2. Methodology

This section describes how we analyze speech awareness in CoT S2TT. We assess their direct contribution to translation through attribution analyses, their indirect role via robustness and prosody evaluations, and compare different model variants to understand how training strategies shape CoT behavior.

## <span id="page-0-0"></span>2.1. Models

Architecture We carry out our study on models consisting of a Speech LLM architecture. Specifically, we extend an LLM-based translation model to accept spoken inputs and perform S2TT. Following recent approaches [7, 8], speech is discretized and incorporated into the model as additional tokens in its vocabulary. Each utterance is first encoded with a self-supervised (SSL) speech model to obtain continuous representations, which are then quantized with k-means clustering into discrete speech units (DSUs). The embedding layer of the base LLM is expanded to accommodate these tokens. After this discretization, training proceeds as in a text-only LLM.

**Inference Strategies** We compare the behavior of models under the **CoT** and the **CASCADE** strategies. Models are trained on a mixture of ASR, T2TT, and S2TT data (§3.2), which enables them to operate in both modes. In the CoT setup, the model generates a transcription followed by a translation while retaining the original speech input in the context. In the CASCADE setup, we adopt a *self-cascade* approach: the model first

generates a transcription from the speech input and then, conditioned solely on this transcription, produces the translation.

Training Configurations We first consider a BASE model trained with S2TT data exclusively in the CoT format. This serves as the baseline for comparing the two inference strategies. We hypothesize there will be minimal differences between them, implying that CoT provides no meaningful gains over CASCADE. To address this limitation, we introduce two interventions. The first is DUAL, a model trained on a mixture of CoT (25%) and Direct (75%) formats. Including samples where the model relies only on the DSUs (Direct) encourages greater awareness of the spoken signal during CoT generation. The second is Noisy, a novel training strategy in which, for some CoT samples, we replace the transcript with a noisy variant. This simulates error propagation during training and discourages over-reliance on transcriptions. We follow the same corruption strategy used in the analysis of robustness to transcription errors (§2.3), and we modify 25% of the training samples (selected by manual tuning). For these samples, we exclude the transcription from the loss to prevent ASR degradation.

#### <span id="page-1-0"></span>2.2. Attribution scores

We study how the model combines information from different parts of the input using *Value Zeroing* [9]. This method estimates the relative contribution of input tokens to the generated output and is more reliable than directly inspecting attention weights. By applying Value Zeroing, we can observe which modality the model relies on when producing translations.

We use the inseq library [10] to extract token-level contribution scores, represented as token-token interaction matrices. To analyze modality use, we aggregate these scores over spans of tokens. We focus on three input regions: the speech input (DSUs), the transcription, and the previously translated tokens. For each region, we compute its contribution by summing the scores of all tokens in the region and averaging across all output tokens. This yields a normalized distribution over input regions, where contributions sum to 1 (with a small portion attributed to special tokens). We then analyze these aggregated scores across layers of the model to trace how reliance on each modality evolves along the model depth (see Fig. 2).

#### <span id="page-1-1"></span>2.3. Robustness to transcription errors

We analyze robustness to transcription errors as an indirect way of testing whether CoT models exploit speech cues. If the model relies only on the transcript, its performance should degrade when the transcript is corrupted. Conversely, meaningful use of the audio input would mitigate this effect.

Following the suggestion of [5], who propose exploring how CoT behaves when fed with lower-quality ASR transcripts, our controlled corruption procedure provides a novel and reproducible way to simulate such conditions and evaluate robustness systematically. For each transcription in a test set, we replace a contiguous fragment of the transcript with an unrelated one (see Fig. 1). The replacement preserves the length and grammaticality of the sentence but alters its content entirely, ensuring that the corrupted transcript remains fluent while diverging semantically. We generated the corrupted fragment with Gemini-2.0-Flash [11]. The start position is sampled uniformly, and the fragment length is determined by the target corruption ratio (e.g., 2.5–30% of the words).

The corrupted transcripts are then paired with the original speech and inserted into a CoT prompt. Results are evaluated with xCOMET [12], a well-known translation metric that pre-

## <span id="page-1-4"></span>Transcription corruption example

#### Original sample

The **crust is** about 70 km thick on the near side and 100 km thick on the far side.

#### Corrupted version

The **sun shines** about 70 km thick on the near side and 100 km thick on the far side.

Figure 1: Example of corrupted transcription generated with Gemini-2.0-Flash (corruption ratio: 15%).

dicts human judgments from multilingual encoder representations. By measuring the translation quality drop as corrupted percentages increase, we can quantify the robustness of the model to error propagation.

#### <span id="page-1-2"></span>2.4. Prosody awareness

We aim to analyze whether CoT models make use of speech inputs to perform prosody-aware S2TT or instead behave like cascade models, which are effectively blind to prosody. To this end, we evaluate prosody awareness using CONTRAPROST [6], a benchmark providing paired utterances differing only in prosodic emphasis. These differences alter meaning and therefore require distinct translations, so poor performance indicates an inability to leverage speech information. For each pair, the model translates both utterances, and each output is scored with XCOMET [12] against both references, yielding a 2×2 matrix. From this matrix, [6] calculates two contrastive quality scores: Global and Directional. We focus on the Global metric, as it provides a stricter evaluation by measuring the percentage of double-contrastive pairs where both translations are preferred over their contrastive references. Additionally, we observed that the original formulation does not account for ties in the xCOMET score, which occur frequently in our experiments. To address this, we assign a score of 0.5 to each tied comparison. Finally, we average the scores across the multiple prosodic phenomena covered by the benchmark to obtain our final results.

## 3. Experimental Setup

#### 3.1. Model details

Our models are based on SALAMANDRATA [13], a translation LLM derived from SALAMANDRA [14] that supports 35 European languages. SALAMANDRA is a Llama-based model, following a decoder-only Transformer architecture and sharing most architectural and training design choices, diverging primarily in its tokenizer design, multilingual data curation strategy, and its focus on European languages. We use the instructed version with 7B parameters. The SSL speech model we employ to encode spoken inputs is mHuBERT, from TWIST [15]. This version downsamples the temporal resolution to just 25 Hz. DSUs are obtained by clustering the 11th-layer representations into 500 centroids using *k*-means. The speech encoder is frozen during training, and only the LLM parameters are updated.

## <span id="page-1-3"></span>3.2. Data

**Training Mixture** As we extend a T2TT model to perform S2TT, the main focus of the training is to add the speech un-

<span id="page-1-6"></span><span id="page-1-5"></span>https://hf.co/BSC-LT/salamandraTA-7b-instruct
https://hf.co/slprl/mhubert-base-25hz

<span id="page-2-0"></span>![](_page_2_Figure_0.svg)

Figure 2: Layer-wise attribution scores obtained with Value Zeroing, aggregated over Speech, Transcription, and Translation tokens. Each subfigure shows one model variant (BASE, DUAL, NOISY). Contributions from special tokens are omitted for clarity. Shaded areas indicate the variability across language pairs (mean  $\pm$  standard deviation).

<span id="page-2-1"></span>![](_page_2_Figure_2.svg)

Figure 3: Robustness to error propagation under controlled transcript corruption. Performance drop ( $\Delta$ xCOMET) is measured when noisy transcripts are injected into the CoT prompt, relative to ground-truth transcripts (0% noise percentage). Each subfigure corresponds to one model variant (Base, Dual, Noisy), with curves comparing CoT and Cascade inference. Results are averaged across languages, and shaded areas indicate the variability across language pairs (mean  $\pm$  standard deviation).

derstanding capability. Because S2TT data are scarce (orders of magnitude below ASR), we train on a mix of ASR and S2TT and keep some T2TT data to avoid catastrophic forgetting. Early experiments revealed that training with external T2TT datasets introduces confounding factors to the study. Therefore, to ensure a fair comparison between CoT and CASCADE approaches and avoid potential data quality mismatches, we deliberately reuse the same S2TT data, only using their text transcriptions and translations for the T2TT task. We restrict the T2TT split to 50k sentence pairs per language, to ensure ASR and S2TT constitute the majority of the data mixture. We employ simple random shuffling of all samples across tasks without any specific scheduling strategy.

Languages We train our models to translate from English into six European languages supported by the base translation LLM and with sufficient S2TT data: Catalan (CA), German (DE), Spanish (ES), French (FR), Italian (IT), and Portuguese (PT). To ensure a controlled setup, we restrict source speech to English, thereby minimizing confounding factors such as data scarcity and cross-language imbalance. This also follows the Englishto-X setting of CONTRAPROST (§2.4).

**Datasets** We combine several datasets for each task. For ASR, we use the English splits of Common Voice 21.0 [16] ( $\sim$ 1.6k hours), VoxPopuli [17] ( $\sim$ 500 hours), and an 8k-hour subset of MLS [18], totaling more than 10k hours. For S2TT, we include CoVoST 2 [19] (Catalan and German) and Europarl-ST [20] (all languages except Catalan), contributing an additional  $\sim$ 500 hours of speech paired with translations in multiple languages. All evaluations and analyses are conducted on the test subsets of FLEURS [21] and CONTRAPROST.

**Prompt Format** We follow the strategy of the base translation model and format training samples as instructions using OpenAI's chatml template, which casts them into user—assistant interactions. Spoken inputs (DSUs) are represented as strings by mapping them to private-use Unicode characters (PUA), following [22]. For ASR and T2TT tasks, the user turn contains the input (DSUs or text) followed by a short instruction (e.g.,

"Transcribe in English" or "Translate from English into Catalan"), and the assistant turn contains the expected output. For S2TT, we mainly use the CoT strategy, formatting the prompt as multiple turns: the model is first asked to transcribe and then to translate. Unlike a cascade approach, the transcription remains in context during the translation step. In the Direct setup (§2.1), S2TT samples are formatted as a single turn that requests the translation directly from the speech input. We train only the assistant outputs, including both turns in the CoT setup.

## 3.3. Training details

**DSU Embeddings Adaptation** To accommodate the new DSU tokens, the base LLM expands its embedding layer (§2.1). This layer then combines pretrained text embeddings from the base model with newly initialized embeddings for the DSUs. Prior work suggests adapting these new embeddings to the LLM's representation space before full training [7], which accelerates convergence and improves performance [23]. For this adaptation, we train the model with a next-token prediction objective on discretized speech-only data, keeping the base LLM frozen except for the embedding layer and the output projection.

**Hyperparameters** We train our model with the AdamW optimizer [24] for 16.7k steps with a maximum learning rate (LR) of  $1 \cdot 10^{-5}$ . The LR follows a cosine schedule, starting with a warmup for the 10% of the training and decaying until  $1 \cdot 10^{-6}$ . The effective batch size is 256 (16 GPUs  $\times$  16 samples per device). We set a maximum length of 2048 tokens, and we clip the gradients to a maximum norm of 1.0. For generation, we use beam-search multinomial sampling, setting 5 beams, a temperature of 0.2, a top-p of 0.95, and a top-k of 50.

**Implementation** We use transformers [25] and Deepspeed for training. We reduce memory usage through mixed precision, gradient checkpointing and Liger Kernel [26]. All trainings are run on NVIDIA H100 GPUs.

<span id="page-3-1"></span>Table 1: *Results on the CONTRAPROST benchmark (*↑*), measuring contrastive translation quality (Global score), for three model variants and two generation strategies. Best results are indicated by a more intense background, those with statistically significant*[3](#page-3-0) *improvements over BASE are underlined, and bold indicates cases where COT significantly outperforms CASCADE in the same model variant.*

|                          | DE    | ES    | AVG.  |  |
|--------------------------|-------|-------|-------|--|
| BASE-CASCADE             | 16.82 | 13.84 | 15.33 |  |
| BASE-COT                 | 17.76 | 15.47 | 16.62 |  |
| DUAL-CASCADE<br>DUAL-COT | 17.28 | 13.47 | 15.37 |  |
|                          | 18.36 | 14.99 | 16.67 |  |
| NOISY-CASCADE            | 17.27 | 13.56 | 15.42 |  |
| NOISY-COT                | 18.64 | 16.66 | 17.65 |  |

# 4. Results

COT models tend to overlook speech inputs. The interpretability analysis ([§2.2\)](#page-1-0) shows that during translation generation, COT models rely primarily on the transcription and the previously translated tokens. Figure [2](#page-2-0) presents a layer-wise view of the contributions. In BASE, the contribution of speech tokens is close to zero across all layers, whereas DUAL and especially NOISY exhibit increased speech attribution in mid-late layers. Averaging the speech contribution across layers confirms these observations: from 0.0228 ± 0.0005 in BASE, the contribution increases to 0.035 ± 0.001 (∼1.54×) in DUAL, and reaches 0.051 ± 0.002 (∼2.24×) in NOISY. Interestingly, we observe a peak at layer 4 across models, though a detailed analysis of this phenomenon is left to future work. In summary, COT models internally behave close to CASCADE systems, and these training interventions mitigate the over-reliance on the transcript.

COT is vulnerable to transcription errors. The robustness analysis against error propagation ([§2.3\)](#page-1-1) shows that COT generation behaves similarly to CASCADE. Figure [3](#page-2-1) illustrates that BASE performance decreases at almost the same rate for both strategies as noise increases in the transcript. This similarity suggests that COT, like CASCADE, heavily relies on the transcript and largely disregards speech tokens at inference, consistent with our interpretability findings. DUAL is slightly more robust, yielding a shallower slope. The most notable improvement comes with NOISY, which displays a much slower performance decline, indicating minimal degradation even when up to 30% of the words in the transcription are corrupted. While this might suggest that NOISY behaves similarly to a DIRECT system (over-penalizing transcript reliance and losing the advantages of COT), our interpretability results (Fig. [2\)](#page-2-0) demonstrate that the model still depends primarily on the transcript. Therefore, this model seems to have an error recovery capability that leverages the speech input to recover from degraded text.

Injecting noisy transcripts increases prosody awareness. As shown in Table [1,](#page-3-1) COT inference yields some improvement in prosodic sensitivity ([§2.4\)](#page-1-2) across all model variants compared to CASCADE, which is expected since CASCADE does not have access to acoustic cues from the source speech, resulting in relatively consistent scores across variants. Importantly, NOISY-COT achieves the highest scores and substan-

<span id="page-3-3"></span>Table 2: *<sup>X</sup>COMET (*↑*) results on FLEURS (EN*→*XX) across three model variants and two generation strategies.*[4](#page-3-2) *Best results are indicated by a more intense background, those with statistically significant*[3](#page-3-0) *improvements over BASE are underlined, and bold indicates cases where COT significantly outperforms CASCADE in the same model variant.*

|               | CA    | DE    | ES    | FR    | IT    | PT    | AVG.  |
|---------------|-------|-------|-------|-------|-------|-------|-------|
| BASE-CASCADE  | 86.39 | 92.41 | 87.30 | 81.00 | 87.19 | 87.91 | 87.03 |
| BASE-COT      | 85.41 | 92.40 | 86.86 | 81.47 | 87.00 | 87.20 | 86.72 |
| DUAL-CASCADE  | 88.48 | 93.78 | 89.71 | 83.21 | 89.10 | 89.80 | 89.01 |
| DUAL-COT      | 87.97 | 93.56 | 89.42 | 83.89 | 89.77 | 89.50 | 89.02 |
| NOISY-CASCADE | 86.48 | 92.55 | 88.03 | 81.25 | 88.05 | 88.47 | 87.47 |
| NOISY-COT     | 86.94 | 93.08 | 87.76 | 83.29 | 87.98 | 87.99 | 87.84 |

tially widens the gap between COT and CASCADE compared to BASE and DUAL, whose benefits are limited, revealing that there is still margin for improvement in the prosody awareness of CoT S2TT systems.

Our interventions do not harm translation quality. We study methods to increase speech input awareness, which transfer to better robustness to error propagation and improved use of prosodic information. However, these interventions would not be helpful if they harmed performance in general translation benchmarks. As shown in Table [2,](#page-3-3) both interventions yield gains over BASE, particularly DUAL. This aligns with the common practice in the field of mixing Direct and CoT samples in training data [\[4\]](#page-4-3), providing new insights into why this mixture might be crucial. Our interventions also allow COT to close the gap with CASCADE, achieving comparable performance in DUAL and surpassing it in NOISY.

# 5. Conclusions

We analyzed CoT S2TT beyond general translation quality by examining input attributions, robustness to transcription errors, and prosody awareness. While it is often assumed that the joint availability of speech tokens and transcripts allows the model to leverage the speech signal directly, our results show that CoT heavily resembles a cascade system in practice. It relies primarily on transcripts, remains vulnerable to error propagation, and yields only limited improvements in prosody awareness compared to the cascaded approach.

Our experiments demonstrate that while introducing Direct S2TT data into the training mixture (DUAL) improves overall translation quality, speech utilization remains limited. Conversely, injecting noisy transcripts during training (NOISY) yields marginal improvements on general benchmarks, but significantly enhances speech awareness. This results in much better robustness to error propagation and increased sensitivity to prosody. Future work could explore whether combining DUAL and NOISY strategies yields complementary benefits.

This work provides an initial study of CoT S2TT behavior in scenarios not fully captured by general translation benchmarks. Our analysis of different training interventions offers practical insights into how these systems can be improved, moving toward S2TT models that can integrate more effectively speech and text signals.

<sup>3</sup>Using paired bootstrap resampling (10k resamples) with 95% CI.

<span id="page-3-2"></span><span id="page-3-0"></span><sup>4</sup>Scores computed with xCOMET-XL version.

# 6. Generative AI Use Disclosure

The code used along this article was developed with the assistance of GitHub Copilot and Cursor as programming aids. Training data for the NOISY configuration and the corrupted transcripts used to assess the robustness to error propagation were generated with Gemini 2.0 Flash. Lastly, ChatGPT and Gemini were used to improve spelling, grammar, clarity, and overall readability during manuscript preparation.

# 7. Acknowledgments

This work is funded by the Ministerio para la Transformacion Digital y de la Funci ´ on P ´ ublica and Plan de Re- ´ cuperacion, Transformaci ´ on y Resiliencia - Funded by EU ´ – NextGenerationEU within the project Desarrollo Modelos ALIA. Project AIA2025-163322-C66 funded by MICI-U/AEI/10.13039/501100011033. Federico Costa and Cristina Espana-Bonet acknowledge their AI4S fellowship within the ˜ "Generacion D" initiative by Red.es, Ministerio para la Trans- ´ formacion Digital y de la Funci ´ on P ´ ublica, for talent attrac- ´ tion (C005/24-ED CV1), funded by NextGenerationEU through PRTR.

# 8. References

- <span id="page-4-0"></span>[1] H. Ney, "Speech translation: coupling of recognition and translation," in *1999 IEEE International Conference on Acoustics, Speech, and Signal Processing. Proceedings. ICASSP99 (Cat. No.99CH36258)*, vol. 1, 1999, pp. 517–520 vol.1.
- <span id="page-4-1"></span>[2] M. Sperber and M. Paulik, "Speech translation and the end-to-end promise: Taking stock of where we are," in *Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics*. Online: Association for Computational Linguistics, Jul. 2020, pp. 7409–7421. [Online]. Available:<https://aclanthology.org/2020.acl-main.661/>
- <span id="page-4-2"></span>[3] A. Berard, O. Pietquin, L. Besacier, and C. Servan, "Listen and ´ Translate: A Proof of Concept for End-to-End Speech-to-Text Translation," in *NIPS Workshop on end-to-end learning for speech and audio processing*, Barcelona, Spain, Dec. 2016. [Online]. Available:<https://hal.science/hal-01408086>
- <span id="page-4-3"></span>[4] Z. Huang, R. Ye, T. Ko, Q. Dong, S. Cheng, M. Wang, and H. Li, "Speech translation with large language models: An industrial practice," *arXiv preprint arXiv:2312.13585*, 2023.
- <span id="page-4-4"></span>[5] K. Hu, Z. Chen, C.-H. H. Yang, P. Zelasko, O. Hrinchuk, ˙ V. Lavrukhin, J. Balam, and B. Ginsburg, "Chain-of-thought prompting for speech translation," in *ICASSP 2025 - 2025 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)*, 2025, pp. 1–5.
- <span id="page-4-5"></span>[6] I. Tsiamas, M. Sperber, A. Finch, and S. Garg, "Speech is more than words: Do speech-to-text translation systems leverage prosody?" in *Proceedings of the Ninth Conference on Machine Translation*. Miami, Florida, USA: Association for Computational Linguistics, Nov. 2024, pp. 1235–1257. [Online]. Available:<https://aclanthology.org/2024.wmt-1.119/>
- <span id="page-4-6"></span>[7] D. Zhang, S. Li, X. Zhang, J. Zhan, P. Wang, Y. Zhou, and X. Qiu, "SpeechGPT: Empowering large language models with intrinsic cross-modal conversational abilities," in *Findings of the Association for Computational Linguistics: EMNLP 2023*. Singapore: Association for Computational Linguistics, Dec. 2023, pp. 15 757–15 773. [Online]. Available: [https:](https://aclanthology.org/2023.findings-emnlp.1055/) [//aclanthology.org/2023.findings-emnlp.1055/](https://aclanthology.org/2023.findings-emnlp.1055/)
- <span id="page-4-7"></span>[8] P. K. Rubenstein, C. Asawaroengchai, D. D. Nguyen, A. Bapna, Z. Borsos, F. d. C. Quitry, P. Chen, D. E. Badawy, W. Han, E. Kharitonov *et al.*, "Audiopalm: A large language model that can speak and listen," *arXiv preprint arXiv:2306.12925*, 2023.
- <span id="page-4-8"></span>[9] H. Mohebbi, W. Zuidema, G. Chrupała, and A. Alishahi, "Quantifying context mixing in transformers," in *Proceedings*

- *of the 17th Conference of the European Chapter of the Association for Computational Linguistics*. Dubrovnik, Croatia: Association for Computational Linguistics, May 2023, pp. 3378–3400. [Online]. Available: [https://aclanthology.org/2023.](https://aclanthology.org/2023.eacl-main.245/) [eacl-main.245/](https://aclanthology.org/2023.eacl-main.245/)
- <span id="page-4-9"></span>[10] G. Sarti, N. Feldhus, L. Sickert, and O. van der Wal, "Inseq: An interpretability toolkit for sequence generation models," in *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 3: System Demonstrations)*. Toronto, Canada: Association for Computational Linguistics, Jul. 2023, pp. 421–435. [Online]. Available:<https://aclanthology.org/2023.acl-demo.40/>
- <span id="page-4-10"></span>[11] G. DeepMind, "Gemini 2.0 flash," [https:](https://blog.google/technology/google-deepmind/google-gemini-ai-update-december-2024/) [//blog.google/technology/google-deepmind/](https://blog.google/technology/google-deepmind/google-gemini-ai-update-december-2024/) [google-gemini-ai-update-december-2024/,](https://blog.google/technology/google-deepmind/google-gemini-ai-update-december-2024/) accessed: Sept. 3, 2025.
- <span id="page-4-11"></span>[12] N. M. Guerreiro, R. Rei, D. v. Stigt, L. Coheur, P. Colombo, and A. F. T. Martins, "xcomet: Transparent machine translation evaluation through fine-grained error detection," *Transactions of the Association for Computational Linguistics*, vol. 12, pp. 979–995, 2024. [Online]. Available: [https://aclanthology.org/](https://aclanthology.org/2024.tacl-1.54/) [2024.tacl-1.54/](https://aclanthology.org/2024.tacl-1.54/)
- <span id="page-4-12"></span>[13] J. Garcia Gilabert, X. Liao, S. Da Dalt, E. Bohman, A. Mash, F. De Luca Fornaciari, I. Baucells, J. Llop, M. Claramunt, C. Escolano, and M. Melero, "From SALAMANDRA to SALAMANDRATA: BSC submission for WMT25 general machine translation shared task," in *Proceedings of the Tenth Conference on Machine Translation*. Suzhou, China: Association for Computational Linguistics, Nov. 2025, pp. 614– 637. [Online]. Available: [https://aclanthology.org/2025.wmt-1.](https://aclanthology.org/2025.wmt-1.37/) [37/](https://aclanthology.org/2025.wmt-1.37/)
- <span id="page-4-13"></span>[14] A. Gonzalez-Agirre, M. Pamies, J. Llop, I. Baucells, S. D. ` Dalt, D. Tamayo, J. J. Saiz, F. Espuna, J. Prats, J. Aula- ˜ Blasco, M. Mina, I. Pikabea, A. Rubio, A. Shvets, A. Salles, ´ I. Lacunza, J. Palomar, J. Falcao, L. Tormo, L. Vasquez- ˜ Reina, M. Marimon, O. Pareras, V. Ruiz-Fernandez, and ´ M. Villegas, "Salamandra technical report," 2025. [Online]. Available:<https://arxiv.org/abs/2502.08489>
- <span id="page-4-14"></span>[15] M. Hassid, T. Remez, T. A. Nguyen, I. Gat, A. Conneau, F. Kreuk, J. Copet, A. Defossez, G. Synnaeve, E. Dupoux *et al.*, "Textually pretrained speech language models," *Advances in Neural Information Processing Systems*, vol. 36, pp. 63 483–63 501, 2023.
- <span id="page-4-15"></span>[16] R. Ardila, M. Branson, K. Davis, M. Kohler, J. Meyer, M. Henretty, R. Morais, L. Saunders, F. Tyers, and G. Weber, "Common voice: A massively-multilingual speech corpus," in *Proceedings of the Twelfth Language Resources and Evaluation Conference*. Marseille, France: European Language Resources Association, May 2020, pp. 4218–4222. [Online]. Available: <https://aclanthology.org/2020.lrec-1.520/>
- <span id="page-4-16"></span>[17] C. Wang, M. Riviere, A. Lee, A. Wu, C. Talnikar, D. Haziza, M. Williamson, J. Pino, and E. Dupoux, "VoxPopuli: A largescale multilingual speech corpus for representation learning, semi-supervised learning and interpretation," in *Proceedings of the 59th Annual Meeting of the Association for Computational Linguistics and the 11th International Joint Conference on Natural Language Processing (Volume 1: Long Papers)*. Online: Association for Computational Linguistics, Aug. 2021, pp. 993–1003. [Online]. Available: [https://aclanthology.org/2021.](https://aclanthology.org/2021.acl-long.80/) [acl-long.80/](https://aclanthology.org/2021.acl-long.80/)
- <span id="page-4-17"></span>[18] V. Pratap, Q. Xu, A. Sriram, G. Synnaeve, and R. Collobert, "Mls: A large-scale multilingual dataset for speech research," in *Interspeech 2020*, 2020, pp. 2757–2761.
- <span id="page-4-18"></span>[19] C. Wang, A. Wu, J. Gu, and J. Pino, "Covost 2 and massively multilingual speech translation." in *Interspeech*, vol. 2021, 2021, pp. 2247–2251.
- <span id="page-4-19"></span>[20] J. Iranzo-Sanchez, J. A. Silvestre-Cerd ´ a, J. Jorge, N. Rosell ` o,´ A. Gimenez, A. Sanchis, J. Civera, and A. Juan, "Europarl-st: ´ A multilingual corpus for speech translation of parliamentary debates," in *ICASSP 2020 - 2020 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)*, 2020, pp. 8229–8233.

- <span id="page-5-0"></span>[21] A. Conneau, M. Ma, S. Khanuja, Y. Zhang, V. Axelrod, S. Dalmia, J. Riesa, C. Rivera, and A. Bapna, "Fleurs: Few-shot learning evaluation of universal representations of speech," in *2022 IEEE Spoken Language Technology Workshop (SLT)*. IEEE, 2023, pp. 798–805.
- <span id="page-5-1"></span>[22] K. Ambilduke, B. Peters, S. Sannigrahi, A. Keshwani, T. K. Lam, B. Martins, A. Martins, and M. Zanon Boito, "From tower to spire: Adding the speech modality to a translation-specialist LLM," in *Findings of the Association for Computational Linguistics: EMNLP 2025*. Suzhou, China: Association for Computational Linguistics, Nov. 2025, pp. 19 658–19 673. [Online]. Available: [https://aclanthology.org/](https://aclanthology.org/2025.findings-emnlp.1071/) [2025.findings-emnlp.1071/](https://aclanthology.org/2025.findings-emnlp.1071/)
- <span id="page-5-2"></span>[23] G. I. Gallego, O. Pareras, M. Cortada Garcia, L. Takanori, ´ and J. Hernando, "Speech-to-Text Translation with Phoneme-Augmented CoT: Enhancing Cross-Lingual Transfer in Low-Resource Scenarios," in *Interspeech 2025*, 2025, pp. 31–35.
- <span id="page-5-3"></span>[24] I. Loshchilov and F. Hutter, "Decoupled Weight Decay Regularization," in *International Conference on Learning Representations*, 2019. [Online]. Available: [https://openreview.](https://openreview.net/forum?id=Bkg6RiCqY7) [net/forum?id=Bkg6RiCqY7](https://openreview.net/forum?id=Bkg6RiCqY7)
- <span id="page-5-4"></span>[25] T. Wolf, L. Debut, V. Sanh, J. Chaumond, C. Delangue, A. Moi, P. Cistac, T. Rault, R. Louf, M. Funtowicz, J. Davison, S. Shleifer, P. von Platen, C. Ma, Y. Jernite, J. Plu, C. Xu, T. Le Scao, S. Gugger, M. Drame, Q. Lhoest, and A. Rush, "Transformers: State-of-the-Art Natural Language Processing," in *Proceedings of the 2020 Conference on EMNLP: System Demonstrations*. Online: Association for Computational Linguistics, Oct. 2020, pp. 38–45. [Online]. Available:<https://aclanthology.org/2020.emnlp-demos.6/>
- <span id="page-5-5"></span>[26] P.-L. Hsu, Y. Dai, V. Kothapalli, Q. Song, S. Tang, S. Zhu, S. Shimizu, S. Sahni, H. Ning, and Y. Chen, "Liger Kernel: Efficient Triton Kernels for LLM Training," Jan. 2025, arXiv:2410.10989. [Online]. Available: [http://arxiv.org/abs/2410.](http://arxiv.org/abs/2410.10989) [10989](http://arxiv.org/abs/2410.10989)