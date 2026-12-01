**Source:** *Gated Delta Networks: Improving Mamba2 with Delta Rule* — [PDF](https://arxiv.org/pdf/2412.06464) · [arXiv](https://arxiv.org/abs/2412.06464)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Ground the gated delta rule (Gated DeltaNet) and its chunkwise parallel algorithm as the core recurrent primitive underlying modern hybrid linear attention models (including Kimi Linear).
- **Coverage read:** `extract/yang2024-gated-deltanet/html/2412.06464.md:1-949` (full text, including Appendix A WY-representation proof and Appendix B ablations).

### Claims and Verified Numbers

- **Gated delta rule:** Combines Mamba2's scalar forget gate \(\alpha_t \in (0,1)\) with DeltaNet's rank-1 Householder-style delta update (`extract/yang2024-gated-deltanet/html/2412.06464.md:208-213`):
  \[\mathbf{S}_t = \mathbf{S}_{t-1}\left(\alpha_t(\mathbf{I} - \beta_t \mathbf{k}_t \mathbf{k}_t^\top)\right) + \beta_t \mathbf{v}_t \mathbf{k}_t^\top.\]
  Interpreted as one-step test-time SGD on \(\frac{1}{2}\|\mathbf{S}_t \mathbf{k}_t - \mathbf{v}_t\|^2\) with learning rate \(\beta_t\) and adaptive weight decay \(\alpha_t\) (`:219-229`, Table 1 `:233-239`). Enables both rapid global memory erasure (\(\alpha_t \to 0\)) and targeted key-value overwrite (\(\alpha_t \to 1\)) (`:31`).
- **Hardware-efficient chunkwise parallel algorithm:** Extends the WY representation and UT transform to incorporate cumulative scalar decay \(\gamma_{[t]}^r\), casting intra- and inter-chunk updates into Tensor-Core-friendly matmuls (`:340-381`, Appendix A `:862-892`).
- **Block & hybrid architecture:** Linear projections + short conv + SiLU + L2 norm on \(\mathbf{q},\mathbf{k}\) (`:387`, `:395`), output norm + SiLU output gate (`:395`). Hybrids interleave Gated DeltaNet with 2K sliding-window attention: **GDN-H1** (GDN + SWA) and **GDN-H2** (Mamba2 + GDN + SWA) (`:395-405`).
- **Experimental regime:** 1.3B parameters, 100B tokens of FineWeb-Edu, 4K training sequence length, Llama2 tokenizer (`:405`); ablations at 400M/500M on 15B tokens (`:912`, `:941`).
- **S-NIAH case study (1.3B, Table 2, `:275-317`):**
  - S-NIAH-1 (passkey, 1K/2K/4K/8K): DeltaNet 97.4/96.8/99.0/98.8; Mamba2 99.2/98.8/65.4/30.4; GDN 98.4/88.4/91.4/91.8.
  - S-NIAH-2 (number in essay, 1K/2K/4K/8K): DeltaNet 98.4/45.6/18.6/14.4; Mamba2 99.4/98.8/56.2/17.0; GDN **100.0/99.8/92.2/29.6**.
  - S-NIAH-3 (UUID in essay, 1K/2K/4K): DeltaNet 85.2/47.0/22.4; Mamba2 64.4/47.6/4.6; GDN **86.6/84.2/27.6**.
- **LM & zero-shot commonsense reasoning (1.3B/100B, Table 3, `:409-424`):**
  - Pure recurrent: GDN **55.32** avg (Wiki ppl 16.42, LMB ppl 12.17) > Mamba2 54.89 (16.56/12.56) > Mamba 53.12 > DeltaNet 52.14 > RetNet 52.02 > HGRN2 51.79.
  - Attention/hybrid: GDN-H1 **56.40** (16.07/12.12), GDN-H2 56.18 (15.91/12.55) > Samba 54.00 > Transformer++ 52.25 (18.53/18.32).
- **Real-world in-context retrieval (2K truncated, Table 4, `:427-442`):**
  - Pure recurrent trails Transformer++ heavily: GDN **30.6** avg (Mamba2 29.8, DeltaNet 26.2) vs Transformer++ **37.0**.
  - Hybrids surpass Transformer++: GDN-H2 **40.1**, GDN-H1 **39.0**, Samba **37.3**.
- **LongBench (14 tasks, Table 5, `:472-706`):** Pure GDN **16.6** avg > Mamba 14.6 > DeltaNet 13.6 > Mamba2 13.5 > Transformer++ 11.0; hybrids GDN-H2 **18.4**, GDN-H1 **17.8**, Samba 15.9.
- **Training throughput (1.3B, single H100, Fig. 3, `:714-720`):** GDN matches DeltaNet (marginal overhead from scalar gating) and is 2–3K tok/s slower than Mamba2; hybrids with 2K SWA are faster than pure GDN across sequence lengths.
- **Ablations (400M/15B, Table S.1, `:916-932`):** Removing gating (naive Delta Rule) worsens Avg-PPL 27.35→30.87; removing ShortConv → 28.95; removing Output Gate → 29.12; L2 norm on \(\mathbf{q},\mathbf{k}\) is critical (L1 norm → 30.18–30.79 vs L2 → 27.35–27.67); head dim 128 (27.35) beats 64 (28.31) and nearly matches 256 (27.13). Layer order (500M/15B, Table S.2, `:938-946`): Mamba2+GDN+SWA (48.73) beats other orderings (47.54–47.92).

### Implications for Frontier LLM Architecture Design

- **Gating + delta rule are complementary and jointly necessary for linear RNNs:** Pure decay (Mamba2) loses long-term retention (S-NIAH-1) and pattern memorization (S-NIAH-3); pure delta rule (DeltaNet) suffers memory collision in noisy real contexts (S-NIAH-2/3). Combining them makes GDN the strongest pure linear-recurrent building block at this scale.
- **Pure fixed-state recurrence still fails exact retrieval:** Even with the gated delta rule, pure GDN drops from 37.0 (Transformer++) to 30.6 on 2K real-world retrieval and collapses to 29.6% at 8K on S-NIAH-2 and 27.6% at 4K on S-NIAH-3 (`:313`, `:316`, `:435`, `:437`). Hybridization with softmax attention remains mandatory for retrieval-heavy LLMs.

### What the Paper Does NOT Show

- **Small scale and short training context:** Only 1.3B dense parameters on 100B tokens at 4K length (`:405`) — no MoE, no multi-trillion-token scaling, no SFT/RL, and no 128K–1M evaluation.
- **Confounded Transformer++ long-context baseline:** Transformer++'s 11.0 LongBench score (`:651`) reflects 4K RoPE training without long-context extension (YaRN/PI), exaggerating the apparent long-context win of recurrent models.
- **No global-attention hybrid:** GDN-H1/H2 only pair GDN with 2K SWA (`:405`), leaving exact retrieval beyond 2K unaddressed.
- **Suboptimal gating granularity and output gate (subsequently shown by Kimi Linear):** Scalar head-wise decay \(\alpha_t\) and SiLU output gating are later outperformed at 48B/1.4T scale by KDA's channel-wise diagonal decay and Sigmoid output gating (`kimi2025-linear`:449, `:727`, `:769`).

### Leads Worth Fetching

- `kimi2025-linear` (already fetched) — directly extends GDN to channel-wise diagonal decay (KDA) + 3:1 global MLA hybrid at 48B/1.4T–5.7T scale, and directly benchmarks GDN-H vs KDA vs MLA.
- `yang2024-deltanet` (NeurIPS 2024) and `peng2025-rwkv7` (RWKV-7 DPLR) — immediate predecessor and concurrent DPLR generalization (`:728`, `:732`).
- `siems2025-deltaproduct` (arXiv:2502.10297) and `grazzi2024-negative-eigenvalues` — high-rank / negative-eigenvalue extensions for state tracking beyond \(\text{TC}^0\) (`:133`, `:734`).
