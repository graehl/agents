# Distillation through labels, selection, and structure

**Mode: grounded, bounded first edition. Coverage cutoff: 2026-09-08.**
This map concentrates on learning compact classifiers and span taggers from
stronger teachers: selecting useful examples, distinguishing learnable errors
from noise, and separating data, architecture, and optimization limitations.
Seven primary texts were fetched and their relevant methods and results read.
Four background sources reuse the sibling span-tagging survey. This is not a
comprehensive survey of generative language-model distillation. Search scope,
snowballing, exclusions, and unfinished coverage are in
[search notes](related-work/search-notes.md).

**Generative extension: 2026-09-27.** Two further primary texts were fetched
and read for [generative and context distillation](#generative-and-context-distillation),
supporting the creativity proposals. This selective extension leaves the
original classifier/tagger coverage cutoff unchanged. It reuses the creativity
survey's subliminal-transfer sources rather than duplicating their extracts.

The motivating question is whether inexpensive student diagnostics can predict
which teacher errors will become recoverable after a specific intervention.
That is a stronger experimental target than explaining a score gap afterward.
It does not presume that a small student can cheaply reach its teacher.

## Teacher access determines the available methods

Distillation includes training on a teacher's hard predictions. Access to the
teacher's internal states is not a prerequisite for that form. The distinction
matters when importing recipes that obtain substantially richer supervision.

| Available signal | What can be trained | Additional requirement or limitation |
|---|---|---|
| Emitted spans and types | Ordinary span/tag loss; selective acquisition; reviewed disagreements | Label omissions can become incorrect negative supervision |
| Repeated emitted annotations | Empirical agreement or alternative hypotheses | Repeated errors are correlated; frequencies are not calibrated tag probabilities |
| Teacher probabilities over tags or complete structures | Soft-label or structured distribution matching | Needs a defined, aligned distribution, not JSON-token likelihoods |
| Teacher hidden states or attention | Intermediate feature matching | Requires accessible internals and an alignment across architectures |
| Teacher explanations | Auxiliary textual supervision or separate judgments | Explanations are generated outputs, not hidden states or evidence of causality |

**Current motivating deployment: Luna supplies emitted annotations only.**
Its internal representations and BIOES tag marginals are unavailable. Student
logits and representations remain available for diagnostics. Asking Luna for
confidence does not manufacture the missing distributions. A locally trained
intermediate teacher could expose them, but introduces another model, error
source, and cost; its value would require a separate comparison.

The foundational soft-target and multilingual representation/structure recipes
are mapped in the [existing small-tagger digest][small-tagger]. Their presence
here is background, not a claim that all are runnable against a closed teacher.

## Selecting examples as the student changes

[Dynamic KD](concepts/dynamic-selection.md) ranks examples using the student's
uncertainty and queries the teacher for a subset. This separates **acquisition**
of new labels from **resampling** labels already purchased. Uncertainty needs
no teacher internals; the paper's distillation losses do.

**Effectiveness: single-source.** In Li et al.'s augmented text-classification
setting, uncertainty selection retained most performance while reducing teacher
queries. On the original datasets, random selection was competitive. The
20-fold augmented pool is a consequential condition, not an incidental detail.

[Active curation](concepts/learnable-selection.md) asks a different question:
is an example difficult for the student but easy for a reference model? Its
loss-difference score attempts to avoid spending the budget on examples that
neither can explain. This is related to, but not identical to, disagreement.

**Effectiveness: single-source.** The ACID/ACED work reports benefits against
several tuned distillation objectives in large image-text pretraining, with
27 evaluations. Selection alone loses to ordinary distillation on four of those
evaluations. Its actual score requires reference losses; replacing those with
reviewed label reliability is an untested adaptation for closed teachers.

For span labeling, whole-segment uncertainty can be dominated by length and
abundant outside-entity tokens. Candidate selection should account for those
effects, preserve language/domain coverage and random sampling, and avoid
equating a confidently missed entity with an easy example. Select whole
documents when annotation context and split membership are document-level.

## Training dynamics as diagnostics

[Error Decay on Groups](concepts/error-decay.md) is the closest predecessor
to predicting annotation value: it fits error-versus-support curves on
feature-defined groups and chooses batches for expected improvement. It was
tested on NER, including noisy pseudo-labels and selection transferred between
CNN and BiLSTM-CRF taggers. **Effectiveness: single-source.** It improves over
diversification in several regimes but does not uniformly beat uncertainty
sampling on clean data. Its within-group independence approximation loses
contextual interactions. Thus the general proposal to predict recoverability
already has direct prior art; a new study needs a narrower empirical question.

[Dataset cartography](concepts/training-dynamics.md) uses the mean and variation
of the student's probability assigned to an observed label across training.
It distinguishes consistently easy, variable, and consistently hard examples.
It requires labels and student checkpoints; it does not require teacher states.

**Effectiveness: single-source.** RoBERTa experiments on inference, commonsense,
and question-answering datasets find useful generalization from variable
examples. Very small all-ambiguous subsets can fail to optimize, and some
consistently hard examples are mislabeled. Thus neither maximum loss nor maximum
variability is an unconditional acquisition policy.

For structured prediction, record boundary, type, and missed-span behavior
separately. A sentence-level loss can hide different mechanisms. Repeated
predictions from different training recipes are a useful stability diagnostic,
but are not the same as cartography along one controlled trajectory.

## Learning from an annotation-only language model

[Clinical instructors](concepts/annotation-only-teachers.md) directly studies
an LLM emitting clinical entities, aligned back to text and used to train
encoders. It is closer to a Luna annotation pipeline than hidden-state matching.

**Effectiveness: single-source.** On five-language E3C clinical extraction,
encoder students exceed the teacher in some languages and fall behind in
others. Mixing dictionary and LLM labels helps some conditions. Small evaluation
sets, prompt selection using the reported test set, and ontology-specific span
conventions limit what the scores establish. This is evidence of feasibility
in a narrow task, not a reliable estimate of a multilingual PII gap.

The practical lesson is to separate teacher reliability from student
learnability. An annotation disagreement can be a student error, teacher error,
boundary convention, missing context, or genuine ambiguity. Unioning emitted
spans can improve recall while introducing false positives; agreement alone
cannot certify correctness. Preserve raw hypotheses and make a reviewed,
explicit projection for the student's output space.

## Structure and representation supervision

The sibling survey's [small-tagger digest][small-tagger] covers XtremeDistil,
Structure-Level KD, and encoder-decoder-to-sequence-labeler distillation. Their
shared source extracts are listed in the [manifest](related-work/papers.yaml).
These are **shared-background readings**, not new independent replications.

Token probability matching, a conditional random field's structured marginals,
and intermediate feature matching convey different information. A better
structured loss does not by itself give a flat decoder the ability to emit
overlapping spans. Conversely, a flat head can in principle express flat
contiguous spans without guaranteeing that its encoder learns the required
features. Neither observation proves that an affine head is the current
bottleneck.

A useful controlled contrast fixes training labels, text/context, tokenizer,
encoder initialization, and evaluation, then compares the token head with a
span scorer. A pretrained span-labeling system with a different encoder,
pretraining corpus, or label-description interface answers a broader system
comparison; it cannot isolate the head's causal contribution.

## Capacity and optimization are separate hypotheses

[Teacher assistants](concepts/teacher-assistants.md) insert an intermediate
student between a large teacher and a small student. **Effectiveness:
single-source.** Vision experiments report improvement over direct
soft-target distillation. They do not establish that hard Luna annotations
need an intermediate teacher, nor that replacing them with a weaker teacher
helps. Additional supervision and compute must be charged to that arm.

[Patient, consistent teaching](concepts/patient-consistent.md) demonstrates
that short optimization and inconsistent teacher/student views can mimic a
capacity limit. **Effectiveness: single-source.** Image experiments obtain
substantial improvements with matched views, freshly evaluated soft targets,
and very long training. Those results do not transfer mechanically to replaying
fixed hard spans for more epochs.

The corresponding text question is whether teacher and student receive the
same information. A teacher using neighboring sentences may resolve a label
that an isolated student input cannot. More parameters and more copies of the
same isolated sentence cannot restore missing evidence. This possibility must
be measured; the current Ont3 gap does not quantify its contribution.

## Contested results

No independent replication dispute was established in this bounded pass.
There are meaningful regime differences: larger teachers sometimes hurt
small-student distillation, while carefully optimized function matching can
remove gaps that shorter runs suggest are structural. These are not mutually
exclusive claims. Teacher access, augmentation, student family, and compute
differ. Treating them as a universal verdict about small models would erase
the conditions that explain the disagreement.

## Negative / quiet results

- Dynamic KD's original-data comparison leaves little advantage over random
  selection; the favorable redundant-pool result needs its own matched control.
- EDG's interpretable group curves can sacrifice sampling efficiency compared
  with uncertainty methods when contextual interactions matter on clean data.
- Cartography's very small all-ambiguous subsets can fail to learn. Hardness
  also attracts some labeling errors.
- ACID selection underperforms ordinary distillation on four evaluations;
  aggressive filtering can lose useful coverage.
- In clinical extraction, multilingual mixing and LLM labels do not improve
  every language. The source documents boundary conventions that differ from
  its prompt's generic clinical interpretation.
- Patient teaching's fixed-target arm overfits despite more optimization.
  “Train longer” is not sufficient without its other conditions.

These are reported negative arms, not claims of independent failed replication.

## Baseline sensitivity

Compare active acquisition with a random arm matched for annotation tokens,
language/domain mix, duplicate policy, and student training compute. Separately
compare resampling on an unchanged labeled pool: otherwise better selection
and simply more labels become inseparable. Charge scoring, review, auxiliary
teachers, and hyperparameter search. Preserve the ordinary training stream
while emphasizing a diagnosed weakness; difficult-only training changes the
objective and can destroy coverage.

Before declaring an architecture limit, require a controlled optimization
continuation and checked training fit. Before declaring a data limit, require
a learning curve with additional independent documents. Before declaring a
representation limit, compare heads on the same encoder, then allow controlled
encoder adaptation. Memorizing a tiny set demonstrates fit, not generalization.

## Architecture and input changes with an annotation-only teacher

The same hard labels can supervise several substantially different students.
Teacher access constrains the distillation signal; it does not constrain the
student to a token-affine head. The following connections reuse read-backed
regions of the existing surveys rather than claim new primary readings here.

| Intervention | Additional available input | Distinction a fair comparison must retain |
|---|---|---|
| Fixed-label span scoring | Endpoint states, optionally interior-span states | Change the head on one encoder before attributing a released system's gain to span scoring |
| Label conditioning | Type names, descriptions, or examples at inference | Compare with a fixed-label span head; label semantics, score factorization, and pretraining are different factors |
| Representation combination | Two locally accessible encoder channels | Compare both single channels and their combination at disclosed training/inference cost |
| Surface sidecar | Characters, n-grams, lexical counts, locale evidence | Measure complementary information after the strong semantic baseline; a small extra network is also extra capacity |
| Document context | Neighboring source sentences while predicting one target sentence | Hold the target and annotations fixed; additional information and longer computation arrive together |
| Local intermediate distillation | States or distributions of a locally trained student/ensemble | Those are a new teacher's signals, not recovered internals of the original closed teacher |

The [GLiNER digest][span-head] distinguishes span scoring, type conditioning,
interior compression, and decoding. Its original architecture jointly encodes
type markers and text, so a label-conditioned span system is not necessarily a
separate text/type bi-encoder. Its paper reports useful results under its own
pretraining and label-sampling regime (**single-source**); it does not isolate
an advantage over a mature matched multilingual BIOES tagger.

The [ACE digest][combination] supplies a direct representation-combination
precedent (**single-source**). Its shared task model continues training while
embedding subsets change. The cost, trajectory, and best-of-many selection
therefore matter when interpreting its advantage over one all-channel run.
An initial two-channel comparison can test complementarity without importing
the whole search procedure. Distillation or removal becomes useful to study
after the extra channel has demonstrated a gain.

The [surface-sidecar map][surface] contains positive and negative evidence:
character likelihood features and local branches sometimes help, while gains
can shrink sharply with a stronger token encoder. Spelling features and
surface-generation augmentation are distinct interventions. Neither a sample
that looks realistic nor an auxiliary model's lower loss proves better span
tagging.

These connections suggest testing input sufficiency and head accessibility
alongside acquisition. They do not justify simultaneously changing the
encoder, context, head, and labels and then assigning the result to one cause.
No teacher hidden-state or probability access is needed for these comparisons.

## Generative and context distillation

[On-policy GKD](concepts/on-policy-generative.md) (Agarwal et al., ICLR 2024)
queries the teacher on prefixes generated by the student, reducing training/
deployment mismatch. It separates the prefix distribution from the divergence
being minimized. **Effectiveness: single-source.** T5 experiments on XSum,
WMT14 English–German, and GSM8K favor on-policy variants over fixed-data
distillation, with task- and decoding-dependent choices of divergence.
The XSum analysis also reports less diversity with more mode-seeking losses.
That is a direct reason to measure panel variety when distilling creativity.
Two direct neighbors (added 2026-11-26, `grounded: false`): **MiniLLM**
(`gu2024minillm`, ICLR 2024, arXiv:2306.08543) motivates reverse KL for
generative LLM distillation to avoid forward-KL mode-covering hallucination,
and **DistiLLM** (`ko2024distillm`, ICML 2024, arXiv:2402.03898) introduces
skew KL plus an adaptive off-policy/on-policy replay buffer that cuts GKD's
student-generation overhead up to 4.3× while matching or improving quality.

[On-policy context distillation](concepts/on-policy-context.md) (Ye et al.,
2026) uses a teacher with extra context and a student without it. The student
generates its own continuations and learns from the teacher's token
distributions. This explicitly bridges fixed-weight in-context behavior and
persistent parameter adaptation. Equal-size transfer is allowed; compression
is not the defining property. **Effectiveness: single-source.** Math, text-game,
and system-prompt results mostly improve over off-policy context distillation.
Raw traces, direct context transfer to smaller models, and moving self-teachers
provide negative arms; one safety configuration slightly favors the baseline.

The [subliminal-transfer digest](../generative-creativity/concepts/subliminal-transfer.md)
adds a different lesson: teacher outputs may transfer behavioral traits
through training even when the literal content does not name them. Its failed
in-context arm prevents treating training transfer and prompt-only use as
interchangeable. It does not demonstrate a transferable creative disposition.

For the [creative distillation proposal](../../research/generative-creativity/proposal.md#masked-internal-traces-as-candidates-for-creative-distillation),
keep three independent design choices explicit:

| Choice | Alternatives | What the initial sources establish |
|---|---|---|
| Teacher information | Output sequences, token distributions, internal traces | GKD/OPCD use distributions; a closed output-only teacher cannot supply that exact objective |
| Training trajectories | Teacher outputs, fixed data, student rollouts | On-policy feedback addresses the student's encountered prefixes |
| Trainable parameters | Full model, attention subset, adapters, control representations | These papers do not establish which subset preserves creative style best |

The existing [representation-supervision section](#structure-and-representation-supervision)
links background methods. This update does not yet provide a recent dedicated
survey of selective attention/representation distillation. A style probe can
nominate a target, but neither decodability nor a lower matching loss establishes
causal influence or successful creative transfer. Compare added trace targets
against output-only and unrelated-target controls on new briefs, retaining
competence and creative diversity as separate outcomes.

## In-training compression vs. post-hoc distillation

- **Model Carving** (Zheng & Sharma, Nov 2026, [arXiv:2611.27962](https://arxiv.org/abs/2611.27962); under review at ICLR 2027): learns weights and sublayer topology in a single pretraining run by gating each **whole attention or MLP sublayer** (per loop in looped Transformers) with a scalar $g_u \ge 0$ plus DenseFormer-style learned cross-layer residual connections $c_{kj}$ ($\|\mathbf{c}_k\|_1 \le 1$). An online compute-value pressure $\pi_u(t)$ (from a power-law forecast of the run's own learning rate $v(T)$) drives low-value sublayers to $g_u=0$ via a $\ln g_u$ penalty, after which the static graph is recompiled without them and freed FLOPs buy extra tokens. At equal training FLOPs (140M–2.7B standard, 140M–1.3B 4× looped), carved models beat size-matched post-hoc pruning (Sheared-LLaMA, Minitron, ShortGPT) and forward-KL distillation from the full-depth teacher, cut inference FLOPs 8–34% (KV cache 5–31%), and decode up to 1.45× faster at equal batch / 1.61× at max batch on H100. Caveat: standard-Transformer compute multiplier is modest (~1.07× at fixed 50 tok/param vs. 1.33–1.71× for looped); most pruning happens in the first 20% of training under a scaling-law prior, and it is not yet tested on pretrained-model carving or finer-than-sublayer granularity. **Empirical note (2026-12-02, `~/draft` MADLAD-400 3B-MT specialization):** on pretrained encoder–decoder compression, lossless per-family vocabulary pruning (`2.94B -> 2.51B`, `+0.002` MetricX-24) followed by simple activation-weighted **intra-layer FFN width narrowing** (`d_ff=8192 -> 6144`, `2.11B`, `2.04` MetricX-24 after 1k recovery steps) beats whole-sublayer Model Carving at matched `~2.1B` size — both unprotected (`2.10B`, `3.30` MetricX-24, 6k steps) and with early-layer protection (`--protect-early-layers 6` on vocab-pruned `cjk-vpruned`, `~2.08B`, `2.26` MetricX-24 / `43.26` chrF++, 6k steps; protecting `L0..L5` rescued carving by `−1.04` MetricX-24). **Provisos:** (1) `MADLAD-400`'s wide (`d_ff=8192 = 8x d_model`) GeGLU FFNs favor width narrowing via multiplicative cross-language sparsity, a privileged neuron basis, and 3-matrix leverage per neuron; (2) per author correspondence, Model Carving is designed for from-scratch pretraining (where freed FLOPs buy extra tokens and depth is allocated from scratch), not post-hoc CPT on an already-converged stack; and (3) if `MADLAD-400`'s 32+32 stack already has "just enough" effective depth without depth slack, evaluating carving fairly would require pretraining or first adding extra layers (a longer skip-connected chain) before carving. Treat Model Carving on pretrained models as a **"try after"** vocab pruning and FFN width narrowing (and with early-layer protection), not instead of them.

## Research questions worth testing

The [frontier note](frontier.md) gives a bounded proposal: use existing outcomes
to discover error-recoverability diagnostics, freeze their predictions, then
test them on an unseen data increment or head intervention. No novel-method or
empty-literature claim is made. A useful outcome could be a validated decision
rule about when to buy labels, supply context, or change the decoder—even if
the final student remains substantially behind the teacher.

[small-tagger]: ../tokenizer-free-span-tagging/concepts/distilled-small-tagger.md
[span-head]: ../tokenizer-free-span-tagging/concepts/label-conditioned-span-classification.md
[combination]: ../tokenizer-free-span-tagging/concepts/train-then-mask.md
[surface]: ../shallow-surface-encoders/survey.md

<!-- reviewed 2026-11-26 (Neon) -->
