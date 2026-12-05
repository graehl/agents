**Source:** *Results of the WMT16 Tuning Shared Task* — [PDF](https://aclanthology.org/W16-2303.pdf)

## 2026-12-05 — 4-neon

**Purpose:** Identify the externally human-evaluated surviving winners among MERT, KBMIRA, Drem, PRO, and PSO in a controlled tuning shootout.
**Read:** Full text (`extract/jawaid2016-wmt16-tuning/jawaid2016-wmt16-tuning.md:1-255`).

### Claims and evidence
- Controlled WMT16 Tuning Shared Task (`cs-en` and `en-cs`, fixed Moses phrase-based system + 2 LMs, `newstest2015` dev → blind `newstest2016` test, manual TrueSkill ranking; `jawaid2016-wmt16-tuning.md:41-69, 152-191`).
- **Clear winner on BOTH directions (`jawaid2016-wmt16-tuning.md:166-218`):** **`BLEU-MIRA` (`kb-mira`, Cherry & Foster 2012)** placed **#1 on both `cs-en` (`0.114`) and `en-cs` (`0.160`)**, beating `BLEU-MERT` (dead last on `cs-en` at `0.000`, 3rd on `en-cs` at `0.151`) even with only small dense features! Confirms WMT15 Tuning Task findings.
- **`AFRL` (`Drem`, Erdmann & Gwinnup 2015):** Strong #2 on `cs-en` (`0.095`, highest BLEU `22.90` among top two), competitive middle cluster on `en-cs` (`0.139` with chrF3, `0.136` with METEOR); confirms Boltzmann-smoothed expected metric + trust-region n-best interpolation holds up under blind human eval.
- **Negative results:** `FJFI-PSO` (particle swarm) trailed both `kb-mira` and `MERT`; `USAAR-HMM` (harmonic-mean weight combining of MERT + MIRA) collapsed catastrophically (`0.20` BLEU, `−1.327` TrueSkill); `NRC-MEANT` suffered length runaway in iteration 2 when a larger LM was added (`jawaid2016-wmt16-tuning.md:115, 185-188`).
- **Metric caveat (`jawaid2016-wmt16-tuning.md:206`):** Highest automatic BLEU (`NRC-NNBLEU`, `23.10`) did not win human ranking (`3rd`) — echoing our repo's multi-metric rule (report a metric the tuner never saw).
