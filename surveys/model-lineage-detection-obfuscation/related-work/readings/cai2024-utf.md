**Source:** *UTF:Undertrained Tokens as Fingerprints A Novel Approach to LLM Identification* — [PDF](https://arxiv.org/pdf/2410.12318) · [arXiv](https://arxiv.org/abs/2410.12318)

## 2026-11-29 — Gemini 4 Neon

- **Purpose:** Surveying base-model and behavioral lineage detection and obfuscation feasibility (injected black-box backdoor fingerprinting via under-trained tokens).
- **Read scope:** Full paper including Appendices A–C (`extract/cai2024-utf/html/2410.12318.md:1-322`).

### What the paper claims

UTF is an **injected (proactive, owner-embedded), black-box-verifiable** fingerprinting method. Before releasing a model, the owner uses full-parameter SFT to plant a secret input-output mapping $\mathcal{M}(x) = y$ composed exclusively of **under-trained tokens** (`extract/cai2024-utf/html/2410.12318.md:9,183-187`).

- **Under-trained token detection:** Adopts Land & Bartolo (2024) ("Fishing for Magikarp"): projects out the first principal component $c_1$ of the unembedding matrix $U$, computes the mean vector $u'_{oov}$ of known unused/OOV placeholder tokens, and selects tokens in the **top 2%** cosine proximity to $u'_{oov}$ (`extract/cai2024-utf/html/2410.12318.md:49,201`).
- **Embedding procedure:** Constructs a single trigger-target pair $(x, y)$ where $x$ concatenates **11–15** randomly chosen under-trained tokens and $y$ concatenates **5** randomly chosen under-trained tokens (no chat dialogue wrapper), and runs full-parameter SFT for **30 epochs** at $\text{lr} = 2 \times 10^{-5}$ with no auxiliary regularization dataset (`extract/cai2024-utf/html/2410.12318.md:31,201`).
- **Models tested:** Four ~7B open-source models: Llama2-7B-Chat, Vicuna-7B-v1.5, AmberChat (LLM360 Amber-7B), and Gemma-7B-Instruct (`extract/cai2024-utf/html/2410.12318.md:197`).
- **Effectiveness (FSR on single pair):** **100%** across all four models under greedy decoding and under sampling (`top_k=50`, `top_p=0.95`, `temperature=0.7`). By contrast, `UTF_random` (uniformly random vocab tokens) fails (0%) on Vicuna-7B and Gemma-7B (`extract/cai2024-utf/html/2410.12318.md:69-179,241,304`).
- **Reliability (non-trigger rate on 500 random 11–15-token inputs):** **94.4%** on Llama2-7B-Chat, **97.20%** on Vicuna-7B, **100.0%** on AmberChat, and **100%** on Gemma-7B. Baseline `IF_SFT` (Xu et al., 2024) drops to 34.4% (Llama2) and 16.6% (Vicuna), and `UTF_IF` drops to 0.0% on Llama2 and Gemma (`extract/cai2024-utf/html/2410.12318.md:69-179,245,308`).
- **Efficiency:** **6 min** (Llama2-7B, Vicuna-7B), **15 min** (AmberChat), **26 min** (Gemma-7B) — up to **76% faster** than `IF_SFT` (25–50 min) because no external utility-preservation dataset is needed (`extract/cai2024-utf/html/2410.12318.md:31,73-173,249`).
- **Harmlessness:** Minimal accuracy change on zero-shot LAMBADA OpenAI and SciQ (shown in Figure 3, no exact table numbers) (`extract/cai2024-utf/html/2410.12318.md:231,253`).
- **Persistence under downstream SFT:** On Llama2-7B-Chat (Table 2; text also claims persistence for Vicuna-7B and AmberChat), FSR remains **100%** after fine-tuning on GSM8K (3 epochs), Dolly 15k (3 epochs), ShareGPT 100k (1 epoch), and Aya 200k (1 epoch), all at $\text{lr} = 2 \times 10^{-5}$ (`extract/cai2024-utf/html/2410.12318.md:257,312-322`).

### Implications for detection and obfuscation/evasion

- **For detection:** UTF solves two practical pain points of earlier injected fingerprints (like `IF_SFT` / `IF_adapter` in Xu et al., 2024): it verifies via pure black-box text queries (no adapter weights needed) and naturally survives *untargeted* downstream fine-tuning because under-trained tokens rarely appear in standard SFT corpora, so their embeddings receive near-zero gradient updates.
- **Crucial scope boundary:** UTF is **proactive watermarking**, not retroactive forensic lineage detection. It cannot detect whether an unwatermarked model (e.g., an existing open release of Qwen or Llama) was laundered unless the model owner already embedded a UTF backdoor prior to release.
- **For obfuscation/evasion — UTF is fragile against an aware adversary:**
  1. **White-box targeted erasure (high feasibility, near-zero utility cost):** Because UTF only modifies the behavior of tokens in the **top 2% under-trained set**, an adversary with the weights can (a) run Land & Bartolo's exact unembedding-matrix detector on the model (or compare against the base/peer token distribution) to locate the top 2% under-trained tokens—or even spot the exact 16–20 tokens whose embeddings/unembeddings moved away from $u'_{oov}$ during UTF SFT—and (b) **re-initialize, zero out, or add noise to the embedding and unembedding rows of all under-trained tokens**, or fine-tune specifically on random pairs of under-trained tokens to overwrite any hidden mapping, with negligible effect on normal benchmark performance.
  2. **API-level input/output sanitization (zero weight changes):** A serving proxy that rejects/strips non-printable, rare, or under-trained tokens from user inputs (or suppresses their logits at decode time) prevents trigger $x$ from ever reaching the model and prevents $y$ from ever being emitted. Even standard chat-template wrapping / system prompts were not tested with UTF (the paper explicitly drops chat dialogue wrappers, `extract/cai2024-utf/html/2410.12318.md:35`).
  3. **Tokenizer modification / vocabulary pruning:** Replacing the tokenizer or pruning unused/under-trained tokens destroys UTF immediately.
  4. **Brute-force / adaptive search:** The authors themselves acknowledge that once an adversary knows UTF is used, the search space for trigger $x$ shrinks dramatically to the under-trained token subset (`extract/cai2024-utf/html/2410.12318.md:265`).
- **Connection to tokenizer/API-level lineage (e.g., Jev/Qwen):** UTF highlights the dual role of under-trained / "glitch" tokens. Intrinsically (Land & Bartolo 2024), a model's exact set of under-trained tokens and their anomalous decode behaviors act as a **passive/active tokenizer+pretraining fingerprint** (which can tie an API like Jev to a Qwen tokenizer/pretraining run even without any injected watermark). UTF builds an *active backdoor* on top of that exact same vulnerability surface—and both share the same obfuscation countermeasure (filtering or re-initializing under-trained tokens).

### What the paper does not show & caveats

- **No adaptive removal/evasion tests:** Never tests embedding re-initialization of under-trained tokens, quantization, pruning, model merging, LoRA vs. full FT with higher learning rates / larger corpora, or chat-template/system-prompt interference at verification time.
- **Tiny evaluation scale:** Only a **single** $(x, y)$ fingerprint pair per model (so FSR is binary 0% or 100%, `extract/cai2024-utf/html/2410.12318.md:304`), only 4 models at ~7B scale, only 2 harmlessness benchmarks (LAMBADA, SciQ — no MMLU, GSM8K, or instruction-following eval), and Table 2 only shows persistence numbers for Llama2-7B-Chat (omitting Gemma-7B completely and giving no table rows for Vicuna/AmberChat).
- **5.6% false-positive rate on Llama2-7B-Chat:** 94.4% reliability on 500 random token sequences means the model emitted the exact 5-token target $y$ on ~28/500 random inputs (`extract/cai2024-utf/html/2410.12318.md:104,245`) — surprisingly high for a 5-token sequence, indicating over-triggering from 30 epochs of single-pair SFT.
- **Leads worth fetching:**
  - `land2024-magikarp` (Land & Bartolo 2024, "Fishing for Magikarp: Automatically Detecting Under-Trained Tokens in Large Language Models" — `arXiv:2405.05417`)
  - `xu2024-instructional-fingerprinting` (Xu et al. 2024, IF_SFT / IF_adapter — NAACL 2024)
  - `russinovich2024-chain-hash` (Russinovich & Salem 2024, "Hey, That's My Model! Introducing Chain & Hash" — `arXiv:2407.10887`)
