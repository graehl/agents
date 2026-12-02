# Glossary: speech-llm-translation

Survey-scoped vocabulary governing `surveys/speech-llm-translation/`.

| Term | Definition |
|---|---|
| **SFM (Speech Foundation Model)** | Pretrained speech encoder or encoder–decoder (e.g., Whisper, SeamlessM4T, Canary, USM, mHuBERT) that extracts acoustic/semantic frame representations from raw audio. |
| **SpeechLLM (Audio-LLM)** | A decoder-only LLM equipped to consume speech representations (continuous encoder states, soft token embeddings, or discrete speech units) and generate text (including translations) directly. |
| **Length Adapter (LA)** | Module reducing the temporal frame rate of SFM outputs (typically 50 Hz) before the LLM (e.g., Conv1D striding, frame stacking, pooling, WLQ-former, CTC compression, CIF). |
| **Modality Adapter (MA)** | Trainable projection (linear, MLP, Transformer layers) mapping LA outputs into the LLM's input embedding space. |
| **PSMix (Prompt-Speech Mixer)** | Strategy combining adapted speech representations with textual instruction embeddings (speech prepended, appended, or interleaved). |
| **CTC compression** | Length reduction that averages consecutive encoder frames sharing the same argmax CTC token (distinguished from *CTC blank filtering*, which drops `<blank>` frames). |
| **CTC-posterior bridge (LegoSLM)** | Interface multiplying frame-level CTC token probabilities by the LLM's token embedding table (\(s_t = E \cdot o_t\)), replacing learned continuous projectors with vocabulary-grounded soft embeddings. |
| **WLQ-former (Window-Level Q-Former)** | Chunked cross-attention resampler compressing fixed-duration speech windows into a fixed number of learned query vectors. |
| **Direct ST** | Single-step speech-to-text translation (`audio → target text`) without emitting an intermediate source transcript. |
| **CoT ST (SRT / `ASR <sep> ST`)** | Single-pass chain-of-thought speech translation where the SpeechLLM first decodes the source transcript and then conditions on both audio and transcript to generate the target translation. |
| **DUAL-CoT / NOISY-CoT** | Training interventions to cure CoT acoustic blindness: mixing direct and CoT objectives (`DUAL`) or conditioning translation on partially corrupted transcripts with masked ASR loss (`NOISY`). |
| **Modality gap** | Distribution mismatch between speech-derived and text-derived representations inside a SpeechLLM, measured via cross-modal KL divergence between next-token distributions on paired speech vs. text. |
| **Behavior alignment (BLSP)** | Training a speech adapter so speech inputs elicit the same free-form text continuations from a frozen LLM as the corresponding transcripts, avoiding pure-ASR instruction collapse. |
| **Cross-modal KL distillation (SALAD)** | Aligning a SpeechLLM's speech-conditioned output distribution to its text-conditioned distribution via KL divergence rather than NLL, paired with active TTS sample selection. |
| **Mixture-of-LoRAs** | Routing audio inputs through a dedicated modality LoRA while keeping the base LLM weights frozen, guaranteeing zero text-only forgetting by construction. |
| **Early-integrated vs. post-hoc SpeechLLM** | *Early-integrated* models (e.g., Qwen3-Omni, Voxtral) train speech and text jointly at scale; *post-hoc* models graft a speech adapter/LoRA onto an already-finished LLM. |
| **Value Zeroing** | Mechanistic attribution measure quantifying how much a transformer layer's output changes when specific input tokens' value vectors (e.g., speech tokens) are zeroed out. |
| **DSU (Discrete Speech Unit)** | K-means clustered self-supervised speech tokens (e.g., mHuBERT-25Hz 500-centroid units) fed into an LLM vocabulary instead of continuous encoder embeddings. |
