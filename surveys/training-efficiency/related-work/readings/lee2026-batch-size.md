**Source:** *Beware of the Batch Size: Hyperparameter Bias in Evaluating LoRA* — [PDF](https://arxiv.org/pdf/2602.09492v2) · [arXiv](https://arxiv.org/abs/2602.09492v2)

## 2026-12-10 — opus (medium)

**Purpose:** decide when DoRA is actually better than plain LoRA for fine-tuning, how, and at what tuning cost; here, judge whether batch size, tuned jointly with learning rate, is a hidden confounder in comparisons between LoRA and its variants.

**Read:** extract/lee2026-batch-size/html/2602.09492v2.md:1-150 (whole main text), :151-183 (references, for leads), :184-434 (appendices A–I). The file is 454 lines; I skipped only the licence appendix J (:435-454).

### Claims and evidence

- **DoRA is not evaluated.** "DoRA" appears only as a citation in the introduction's list of variants that claim gains (:13, :164). The experiments compare vanilla LoRA, PiSSA and MiLoRA (:61).
- **Batch size alone moves accuracy by over 10 points.** On LLaMA-2-7B, MetaMathQA-100K → GSM8K, at r=128, the "selection of batch size alone can induce a substantial performance gap of over 10% in final accuracy" (:67, :71).
- **PiSSA vs MiLoRA crossover.** PiSSA wins at large batch and MiLoRA at small batch, matching the batch sizes each original paper used. The authors' conclusion: the reported gains are "confounding bias induced by batch size selection" (:71).
- **Vanilla LoRA.** At its optimal batch, LoRA "achieves the best overall result" and beats both variants (:67, :73). The exact accuracies are only in Figure 1; the extract gives no numeric table.
- **Not "smaller is better".** Accuracy is non-monotonic in batch size, and an intermediate optimum exists (:77-79). This contradicts the "smaller is better" heuristic of Schulman / Thinking Machines (:19, :190).
- **Learning-rate protocol.**
  - The learning rate is re-tuned per batch over \(\{1,2,5\}\times10^n\) from 1e-5 to 3e-3, plus 3e-4 and 3e-3 (:47, :311).
  - Seed 1 uses 7 learning rates per batch; later seeds use the top 4. There are 9 batch sizes and 3 seeds (:419).
  - One curve costs ≈1,058 GPU-hours on RTX 6000 Ada (:415).
- **Optimal learning rate vs batch size.** The optimal learning rate first rises with batch and then falls (:309, :313). The authors cite Li et al. 2024 that linear scaling rules fail for Adam.
- **What moves the optimal batch.**
  - It is roughly invariant to rank (32–256) and to model size (7B vs 13B) (:103-115).
  - It is sensitive to dataset size (25K–200K): more data tolerates larger batches (:111).
  - A toy gradient-noise-scale lemma gives \(\mathbb{E}[B_{\text{simple}}] = rN/(r-2)\) (:129-139).
  - Proxy recipe: tune batch on a smaller model at low rank, keeping the full target dataset (:119).
- **Fixed settings (:214-301).** r=128, α=r, dropout 0, cosine schedule, warmup 0, 1 epoch, all linear projections. Removing warmup is harmless; the cosine schedule matters by about 5% (:212).
- **Generality.** The same non-monotonic shape appears on Qwen3-0.6B, Gemma3-1B and HumanEval/CodeFeedback (:409). Numbers are only in figures.

### What it means for DoRA vs LoRA

- **No direct DoRA evidence.** Indirectly, any comparison that ran DoRA and LoRA at one inherited batch size can mislead by more than the claimed DoRA gains of 1–4 points. DoRA's own commonsense runs used batch 16 (liu2024-dora :865-866). Whether the inherited LoRA baseline matched that batch is not stated in that extract.
- **Q3 (tuning cost).** A fair DoRA vs LoRA comparison should tune batch and learning rate jointly per method, or at least use the same proxy-tuned batch for both. The paper gives no evidence that DoRA's optimal batch differs from LoRA's.
- **Q4 (small data).** The optimal batch shrinks with less data (:111). For small domain-adaptation sets that argues for small batches when comparing methods. Machine translation is not covered.

### What the paper does not show

- No DoRA, no DoRA-specific claim, and no published numeric tables; every accuracy is in a figure.
- One main task (GSM8K math), plus code in an appendix figure.
- One epoch with a fixed-sample protocol, so larger batches also take fewer steps. A fixed-step control is given (:192-200), and the authors concede "the confounding effect of steps cannot be entirely discounted" (:53).
- Independent authors.

### Disagreement with lee2026-lr-matters

- **Which matters more.** lr-matters says learning rate matters more than batch and that the optimal learning rate scales up proportionally with batch. This paper says that conclusion is "fundamentally incomplete", that batch cannot be compensated by learning rate alone, and that the optimal learning rate is non-monotonic in batch (:423-433).
- **The two are compatible on the main point.** Under fair joint tuning, vanilla LoRA matches the variants.

### Leads

- Lee et al. 2026, *Learning Rate Matters: Vanilla LoRA May Suffice*, arXiv:2602.04998 (:421-433).
- Meng et al. 2024, PiSSA; Wang et al. 2025, MiLoRA: the variants re-evaluated here.
- Schulman & Thinking Machines Lab 2025, *LoRA Without Regret* (:169).
- Biderman et al. 2025, *LoRA Learns Less and Forgets Less*, ICLR (:153).
- Shuttleworth et al. 2025, *LoRA vs Full Fine-tuning: An Illusion of Equivalence* (:171).
- Pareja et al. 2025, *Unveiling the Secret Recipe: A Guide for SFT of Small LLMs*: batch size and learning rate for full fine-tuning (:168).
- Li et al. 2024, *Surge Phenomenon in Optimal Learning Rate and Batch Size Scaling*, NeurIPS (:163).
- Kalajdzievski 2023, rsLoRA (:13).
