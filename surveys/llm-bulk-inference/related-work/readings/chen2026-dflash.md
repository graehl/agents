**Source:** *DFlash: Block Diffusion for Flash Speculative Decoding* — [PDF](https://arxiv.org/pdf/2602.06036v2) · [arXiv](https://arxiv.org/abs/2602.06036v2)

## 2026-12-08 — 4-neon-high (purpose: high-batch speculative decoding for bulk Gemma 4 31B-IT MT; read: abstract, Sec 1, Sec 3)

- **Claims & mechanism:** Replaces sequential single-layer autoregressive drafters (e.g., EAGLE-3, `extract/chen2026-dflash/html/2602.06036v2.md:L105`) with a lightweight parallel block diffusion drafter (`L125`) that generates an entire draft block of \(\gamma\) tokens in a single forward pass. Crucially, instead of feeding target features only at the input token, DFlash injects fused multi-layer target context features as **persistent KV** into the drafter's attention layers (`L139-L157`), enabling multi-layer drafters with much higher acceptance length without sequential latency scaling.
- **Meaning for our MT teacher:** Translation is tightly conditioned on the source sentence, making parallel block drafting especially promising once adapted to multilingual MT traces; paired with `DSpark`'s confidence-scheduled verification (`cheng2026-dspark`), it addresses high-batch wasted verify FLOPs.
- **Not shown:** No multilingual MT benchmarks (only chat/math/code) and no published `Gemma 4 31B-IT` DFlash checkpoint yet; requires training a 4–5 layer drafter on 31B-IT teacher traces (tracked in `~/draft/research/mt/gaps/sketches/gemma4-31b-kv-arch-speedups.md` Option C2).
- **Leads:** `cheng2026-dspark` (confidence-scheduled verification over DFlash); `github.com/z-lab/dflash`.
