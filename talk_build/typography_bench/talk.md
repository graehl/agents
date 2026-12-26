---
title: Selective transcript repair cuts rare-word errors by half
subtitle: Typography benchmark fixture — all typographic roles on one slide
minutes: 1
---

# Gated repair fixes 93% of hard slices at 1.1× latency {#bench ahead=dim}

::: {.columns #kpis}
::: {.card .focus}
[93%]{.big}
[hard-slice recall]{.sub}
:::

::: {.card .good}
[−48%]{.big}
[rare-word WER]{.sub}
:::

::: {.card .focus}
Gate fires when \( p_{\text{ctc}}(\mathbf{y}) < \tau \) (`tau=0.72`), routing **14%** of utterances at **1.1×** median latency.
:::
:::

``` {.chart #recall}
form: dots
alt: "Recall across two hard speech slices comparing baseline ASR and gated repair"
unit: "%"
scale: {min: 0, max: 100}
series:
  - {id: base, name: Baseline ASR, role: rival}
  - {id: ours, name: Gated repair, role: focus}
rows:
  - {id: accent, name: Accented, values: {base: 59, ours: 100}}
  - {id: oov, name: OOV names, values: {base: 0, ours: 18}}
```

::: {#table-wrap}
| Decoder | [WER]{.bars better=lower} | p95 ms |
|---|---:|---:|
| **Baseline** | 14.2% | 42 |
| **Gated repair** | [7.4%]{.focus} | 48 |
:::

- [Headline takeaway: gating a small repair head reaches **93% hard-slice recall** and cuts rare-word WER by **48%** at **1.1×** median latency.]{at="kpis"}
- [Across hard evaluation slices, gated repair lifts accented speech from **59% to 100%** and OOV names from **0% to 18%**.]{at="recall"}
- [On the latency-accuracy frontier, gated repair halves baseline WER (**7.4%** vs **14.2%**) while keeping p95 latency at **48 ms** vs **42 ms**.]{at="table-wrap"}
- [Mechanistically, the scalar threshold \( \tau = 0.72 \) checks the CTC sequence probability \( p_{\text{ctc}}(\mathbf{y}) \) for token vector \( \mathbf{y} \), triggering `beam=4` repair on just **14%** of traffic.]{at="kpis recall table-wrap"}

<!-- ref: invented for typography benchmark -->

## Gate threshold ablation {#ablation .down label="Ablation"}

::: {.card #ab-note}
Sweeping \( \tau \in \{0.60, 0.72, 0.85\} \) trades routed traffic (**8%** → **14%** → **29%**) against diminishing WER gains beyond `tau=0.72`.
:::

- [Raising the threshold past `0.72` doubles routed utterances from 14% to 29% with negligible extra WER gain.]{at="ab-note"}

<!-- ref: invented for typography benchmark -->

## Tail latency breakdown {#latency .down label="Latency"}

::: {.card #lat-note}
The CTC confidence check costs **0.4 ms** on CPU; p95 latency stays at **48 ms** because **86%** of utterances exit early.
:::

- [Early exit keeps p95 latency at 48 ms because 86% of utterances bypass the repair head.]{at="lat-note"}

<!-- ref: invented for typography benchmark -->
