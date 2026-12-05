**Source:** *Lightweight Audio Segmentation for Long-form Speech Translation* — [PDF](https://arxiv.org/pdf/2406.10549v1) · [arXiv](https://arxiv.org/abs/2406.10549v1)

# lee2024-lightweight

2026-12-05, 4-neon-high. Purpose: evaluate lightweight supervised audio segmentation and, critically, how downstream ASR/ST accuracy depends on matching `maxlen` to the specific recognizer. Read: lines 1–300 (full architecture, `maxlen` sweeps, Tables 1–2).

**Claims.** Replaces SHAS's 208.5M-param XLS-R backbone with a 27.3M-param Conformer-M pre-trained on ASR-with-punctuation CTC, run in 20 s windows with 2 s overlap (averaging overlap probabilities), thresholding `p > 0.5` and recursively splitting segments `> maxlen` at `argmin(p)` ([extract](../extract/lee2024-lightweight/html/2406.10549v1.md):42-80,113-124,273). Demonstrates that optimal `maxlen` is strictly model-dependent: Fairseq-ST peaks at `maxlen = 20 s`, whereas SeamlessM4T-v2 peaks at `maxlen = 10 s` (and mistuning SHAS from `maxlen = 10` to `maxlen = 20` spikes SeamlessM4T-v2 En-De ASR WER from 14.70% to 23.61%) ([extract](../extract/lee2024-lightweight/html/2406.10549v1.md):172-179). At tuned `maxlen = 10`, SeamlessM4T-v2 ASR WER *beats oracle manual segmentation* (12.85% vs. 14.58% on En-De; 12.45% vs. 12.91% on En-Ja; `maxlen = 8` reaches 12.35% / 11.70%) because oracle boundaries still contain long utterances that trigger AED deletions ([extract](../extract/lee2024-lightweight/html/2406.10549v1.md):165,200,279).

**Means for us.** Strongest direct external validation of our thesis that **per-model split-length regime discovery is itself a primary lever**: even oracle human sentence boundaries degrade AED models like SeamlessM4T-v2 if they exceed the model's safe length regime (~8–10 s), and blindly applying a 20 s heuristic costs ~9 WER points. Also provides a clean 27M supervised baseline to compare against zero-parameter acoustic pause heuristics.

**Not shown.** Zero-parameter acoustic/RMS pause heuristics with tuned per-model `maxlen` (only compared against SHAS and oracle); multilingual coverage beyond English source speech (MuST-C En-{De,Ja}).

**Leads worth fetching.** SeamlessM4T-v2 long-form deletion analyses if probing AED-specific length cliffs further.
