**Source:** *How Much Context Does My Attention-Based ASR System Need?* — [PDF](https://arxiv.org/pdf/2310.15672v2) · [arXiv](https://arxiv.org/abs/2310.15672v2)

# flynn2024-context

2026-12-05, 4-neon-high. Purpose: determine the true useful acoustic context window for attention-based ASR once context fragmentation is controlled, and measure how positional encodings limit long-context gain. Read: full text (lines 1–178).

**Claims.** Controlling for boundary/context fragmentation via sliding-window evaluation on a Conformer-CTC model trained on 58k h Spotify Podcasts: on in-domain Rev16 (10 s baseline 15.0% WER), scaling sequence length beyond 20 s yields no significant WER benefit ([extract](../extract/flynn2024-context/html/2310.15672v2.md):94-96). Under domain shift—noisy/multi-accent Earnings-22 (10 s baseline 27.7% WER) and TED-LIUM (10 s baseline 6.8% WER)—longer context helps up to 21.8 min (up to 12.2% WERR on Earnings-22) and 5.5 min on TED-LIUM, with the majority of gain captured by 5.5 min; adding synthetic music noise to Rev16 restores long-context gains, mostly within 20 s ([extract](../extract/flynn2024-context/html/2310.15672v2.md):94,104). Positional encoding is decisive past 80 s: all schemes perform similarly at 10 s, RoPE with \(\theta = 10\text{k}\) plateaus at 80 s, and only RoPE with \(\theta = 1.5\text{M}\) improves past 328 s (3.2% WERR over sinusoidal at 1 h) ([extract](../extract/flynn2024-context/html/2310.15672v2.md):114). Models under 90M params or very shallow (3-layer 315M) degrade on Earnings-22 beyond 5–10 min ([extract](../extract/flynn2024-context/html/2310.15672v2.md):124).

**Means for us.** Strong evidence that in-domain ASR needs at most ~20 s of acoustic context (validating 10–20 s chunked/split regimes for in-domain deployment), while OOD/accent adaptation can use multi-minute context *only* if positional encodings (high-base RoPE) and depth support it—sinusoidal encoders plateau early.

**Not shown.** AED or RNN-T decoders (CTC only); silence-aligned segmentation vs. fixed sliding windows; low-resource or multilingual corpora.

**Leads worth fetching.** Flynn & Ragni 2026 (`flynn2026-beyond`, already fetched) expands this study with buffered vs. moving-averaged decoding and multi-speaker degradation analysis.
