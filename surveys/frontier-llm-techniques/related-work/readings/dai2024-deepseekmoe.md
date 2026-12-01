**Source:** *DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models* — [PDF](https://arxiv.org/pdf/2401.06066) · [arXiv](https://arxiv.org/abs/2401.06066)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Grounded reading for `concepts/fine-grained-moe.md` in the frontier LLM techniques survey.
- **Coverage read:** Full paper including Abstract, Sections 1–9, and Appendices A–C (`extract/dai2024-deepseekmoe/html/2401.06066.md:1-782`).

### Claims and Verified Numbers

- **Two architectural mechanisms** (`extract/dai2024-deepseekmoe/html/2401.06066.md:89-132`):
  1. **Fine-grained expert segmentation:** Splits each standard expert FFN intermediate dimension by factor \(m\), creating \(mN\) smaller experts and activating \(mK\) of them at constant total parameters and FLOPs. Example: splitting \(N=16\), \(K=2\) (\(\binom{16}{2}=120\) combinations) by \(m=4\) yields \(64\) experts, top-\(8\) (\(\binom{64}{8}=4{,}426{,}165{,}368\) combinations) (`extract/dai2024-deepseekmoe/html/2401.06066.md:95-110`).
  2. **Shared expert isolation:** Isolates \(K_s\) always-active experts to capture common knowledge, leaving \(mN - K_s\) routed experts with \(mK - K_s\) activated via softmax top-\(K\) (`extract/dai2024-deepseekmoe/html/2401.06066.md:112-130`).
- **Load balancing:** Uses expert-level auxiliary loss (\(\alpha_1 = 0.01\) at 2B, \(0.001\) at 16B, \(0.003\) at 145B) plus a device-level balance loss (\(\alpha_2 = 0.05\) at 145B with 4-way EP) (`extract/dai2024-deepseekmoe/html/2401.06066.md:133-167,191,364,553`). Keeps layer 1 dense in 16B and 145B because layer-1 load balance converges slowly (`extract/dai2024-deepseekmoe/html/2401.06066.md:360,549`).
- **2B validation experiments (100B tokens, 9 layers, \(d=1280\), 0.3B active, Table 1 & Table 2):**
  - DeepSeekMoE 2B (1 shared + 63 routed, 7 activated, \(0.25\times\) FFN) vs. iso-param/iso-FLOP GShard 2B (16 routed, top-2): Pile loss \(1.808\) vs. \(1.867\); HellaSwag \(54.8\) vs. \(50.5\); ARC-e \(49.4\) vs. \(43.9\); ARC-c \(34.3\) vs. \(31.6\); TriviaQA \(16.6\) vs. \(10.2\); HumanEval \(4.9\) vs. \(3.7\) (`extract/dai2024-deepseekmoe/html/2401.06066.md:221-239,245`).
  - Matches GShard\(\times 1.5\) (2.83B expert params, 5.8T FLOPs/2K tokens vs. 4.3T): Pile loss \(1.808\) vs. \(1.808\), HellaSwag \(54.8\) vs. \(54.4\), TriviaQA \(16.6\) vs. \(15.7\) (`extract/dai2024-deepseekmoe/html/2401.06066.md:253-274`).
  - Approaches Dense\(\times 16\) (1.89B expert params all active, 24.6T FLOPs/2K tokens): Pile loss \(1.808\) vs. \(1.806\), HellaSwag \(54.8\) vs. \(55.1\), TriviaQA \(16.6\) vs. \(16.5\) (`extract/dai2024-deepseekmoe/html/2401.06066.md:253-274,286-288`).
  - At 13.3B scale (100B tokens, Appendix Table 10), DeepSeekMoE (2.05B active expert params) outperforms GShard\(\times 1.5\) (19.8B total / 2.82B active expert params) on HellaSwag (\(69.1\) vs. \(67.7\)), ARC-e (\(58.8\) vs. \(56.8\)), HumanEval (\(9.8\) vs. \(6.1\)), and TriviaQA (\(38.2\) vs. \(36.7\)) (`extract/dai2024-deepseekmoe/html/2401.06066.md:749-772`).
- **Ablations (Section 4.4, Figure 3, 2B / 100B tokens):**
  - Isolating 1 shared expert on top of coarse GShard (16 experts, top-2 \(\to\) 1 shared + 15 routed, top-1) improves most benchmarks (`extract/dai2024-deepseekmoe/html/2401.06066.md:300-302`).
  - Segmenting further from 16 (1+15) \(\to\) 32 (1+31) \(\to\) 64 (1+63) yields monotonic gains (`extract/dai2024-deepseekmoe/html/2401.06066.md:304-306`).
  - Varying shared expert count at 64 total experts: 1, 2, and 4 shared experts give Pile loss \(1.808\), \(1.806\), and \(1.811\) respectively—authors conclude the ratio has little effect and pick 1:3 (shared : active routed) (`extract/dai2024-deepseekmoe/html/2401.06066.md:308-310`).
- **Specialization probes (Section 4.5):**
  - Disabling top routed experts degrades Pile loss more sharply for DeepSeekMoE than for GShard\(\times 1.5\), indicating lower parameter redundancy (`extract/dai2024-deepseekmoe/html/2401.06066.md:322-324`).
  - Disabling the shared expert at inference and activating 1 extra routed expert jumps Pile loss from \(1.808\) to \(2.414\) (`extract/dai2024-deepseekmoe/html/2401.06066.md:326-328`).
  - Training from scratch with half the activated routed experts (1 shared + 3/63 routed) still outperforms GShard (top-2/16) (`extract/dai2024-deepseekmoe/html/2401.06066.md:344`).
- **16B scale (2T tokens, 28 layers, \(d=2048\), 2 shared + 6/64 routed at \(0.25\times\) FFN, 16.4B total / 2.8B active, Tables 3–5):**
  - Uses \(74.4\text{T}\) FLOPs/4K tokens—\(40.5\%\) of DeepSeek 7B Dense (\(183.5\text{T}\)) and \(39.6\%\) of LLaMA2 7B (\(187.9\text{T}\)) (`extract/dai2024-deepseekmoe/html/2401.06066.md:402-407,441-446`).
  - Matches or beats DeepSeek 7B (same 2T corpus) on Pile BPB (\(0.74\) vs. \(0.75\)), HellaSwag (\(77.1\) vs. \(75.4\)), TriviaQA (\(64.8\) vs. \(59.7\)), GSM8K (\(18.8\) vs. \(17.4\)), HumanEval (\(26.8\) vs. \(26.2\)), but **lags on multiple-choice benchmarks**: MMLU \(45.0\) vs. \(48.2\), C-Eval \(40.6\) vs. \(45.0\), CMMLU \(42.5\) vs. \(47.2\)—attributed to having only \(0.5\text{B}\) attention params vs. \(2.5\text{B}\) in DeepSeek 7B (`extract/dai2024-deepseekmoe/html/2401.06066.md:408-435`).
  - SFT on 1.4M examples (Table 5): narrows the MMLU gap (DeepSeekMoE Chat 16B \(47.2\) vs. DeepSeek Chat 7B \(49.7\)) and beats both DeepSeek Chat 7B and LLaMA2 SFT 7B on HumanEval (\(45.7\) vs. \(45.1 / 35.4\)) and MBPP (\(46.2\) vs. \(39.0 / 27.8\)) (`extract/dai2024-deepseekmoe/html/2401.06066.md:500-535`).
- **145B preliminary scale (245B tokens, 62 layers, \(d=4096\), 4 shared + 12/128 routed at \(0.125\times\) FFN, 144.6B total / 22.2B active, Table 6):**
  - Strongly outperforms GShard 137B (Pile \(1.876\) vs. \(1.961\), MMLU \(39.4\) vs. \(26.3\), TriviaQA \(61.1\) vs. \(52.5\)) and matches DeepSeek 67B Dense (\(28.5\%\) of FLOPs: \(585.6\text{T}\) vs. \(2057.5\text{T}\)) on most tasks except multiple-choice (MMLU \(39.4\) vs. \(45.1\)) (`extract/dai2024-deepseekmoe/html/2401.06066.md:561-601`).
  - Half-activated 142B variant (2 shared + 6/128 routed, 12.2B active, \(18.2\%\) of 67B FLOPs) still beats GShard 137B (`extract/dai2024-deepseekmoe/html/2401.06066.md:561-601`).

### Implications for Frontier LLM Architecture Design

- Established the modern fine-grained MoE design template (small experts \(0.125\times\)–\(0.25\times\) standard FFN, high top-\(K\), dense first layer) later scaled in DeepSeek-V2/V3 and Qwen-MoE.
- Highlights an important architectural bottleneck of aggressive FFN sparsity: shrinking active FFN FLOPs without scaling attention capacity can bottleneck attention-heavy multiple-choice/in-context tasks (MMLU/C-Eval/CMMLU lag at 16B and 145B).

### What the Paper Does NOT Show

- **No 0-shared-expert ablation at fine granularity:** The paper's 0-shared vs. 1-shared ablation (Figure 3) is conducted *only* at coarse GShard granularity (16 experts, top-2 \(\to\) 1+15, top-1) (`extract/dai2024-deepseekmoe/html/2401.06066.md:300-306`). At 64 experts, it tests 1, 2, and 4 shared experts—never 0 shared experts (`extract/dai2024-deepseekmoe/html/2401.06066.md:308-310`). Thus, it does not show that shared experts help once experts are already fine-grained (directly contested by `muennighoff2024-olmoe`).
- **Irreplaceability probe is post-hoc:** Disabling a trained shared expert at inference (`1.808` \(\to\) `2.414` Pile loss) proves the trained model relied on it, not that training without a shared expert would perform worse (`extract/dai2024-deepseekmoe/html/2401.06066.md:326-328`).
- **Systems / wall-clock training overhead:** FLOPs comparisons ignore all-to-all communication and grouped-GEMM kernel efficiency; 2B and 16B runs kept all experts of a layer on one device without EP (`extract/dai2024-deepseekmoe/html/2401.06066.md:191,364`).
- **145B is undertrained:** Only 245B tokens with a constant LR schedule (`extract/dai2024-deepseekmoe/html/2401.06066.md:553`).

### Leads Worth Fetching

- `muennighoff2024-olmoe` (`arxiv.org/abs/2409.02060`) — directly contests shared-expert isolation at fine granularity (32 experts).
- `krajewski2024-fgmoe-scaling` (`arxiv.org/abs/2402.07871`) — parametric scaling laws for granularity \(G\).
- Rajbhandari et al. (2022), *DeepSpeed-MoE* — original engineering proposal for residual/shared experts (`extract/dai2024-deepseekmoe/html/2401.06066.md:131`).
