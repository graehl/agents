**Source:** *TransMLA: Multi-Head Latent Attention Is All You Need* — [PDF](https://arxiv.org/pdf/2502.07864v5) · [arXiv](https://arxiv.org/abs/2502.07864v5)

## 2026-12-08 — 4-neon-high (purpose: architectural KV compression options for Gemma 4 31B-IT sketch; read: abstract, Sec 1, Sec 3)

- **Claims & mechanism:** Proves that at matched KV-cache budget, MLA is strictly more expressive than GQA (`extract/meng2025-transmla/html/2502.07864v5.md:L159-L161`), and converts existing GQA checkpoints into MLA via RoRoPE (concentrating positional information into `K_rope`) plus joint low-rank SVD compression of `(K_nope, V)` followed by lightweight fine-tuning (`L21-L41, L171-L245`). Compressed LLaMA-2 KV by 68.75% with only 1.65% drop prior to full recovery (`L41`).
- **Meaning for our MT teacher:** Directly applicable to Gemma 4 31B's 50 sliding-window layers (which consume 90.9% of total KV via `16 KV heads × 256 dim = 8192` K+V channels/tok). Captured as Option A in `~/draft/research/mt/gaps/sketches/gemma4-31b-kv-arch-speedups.md` for user triage.
- **Not shown:** Conversion of hybrid sliding/full attention models like Gemma 4 31B or multilingual MT MetricX-24 preservation.
