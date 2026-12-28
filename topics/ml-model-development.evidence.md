# Evidence: ML Model Development Rules

Companion evidence ledger for [ml-model-development.md](ml-model-development.md).

## Architecture changes & optimizer-compromise shock (2026-12-28)

- **Case (`biattn` Gemma 4 E2B & 31B MT CPT, `~/draft`):**
  - Converting causal source attention to bidirectional (`+biattn`) on Gemma 4
    E2B (`text-and-ple`, 2.35B sparse `PLE` + 20/35 KV-shared layers) under
    imbalanced `65/27/8` sampling and uniform-LR `Adafactor` (`lr = 1e-5`, plus
    an aggressive 24k→60k restart that discarded optimizer state and FP32
    residuals) severely damaged lower-share `en→X` tail languages (`new22`
    `4.900` MX24-Large at `60k`, worse than stock `4.717`; `en→{lv,lt,et}`
    collapsed to `13.9–14.4`).
  - A matched `6k` `causal` vs. `biattn` control on `MetricX-24 XL v2.6`
    isolated **both** the initial `biattn` mask shock (`+0.903` MX24-XL penalty
    on `new22`, `42/44` dirs worse) **and** the imbalanced `Adafactor`/uniform-LR
    damage on sparse `PLE` rows (even pure `causal` still regressed past stock
    to `5.609` vs. `5.295` XL).
  - Switching from `Adafactor` to fused `AdamW` at low LR (`2e-6`, 100 warmup,
    balanced single-sentence pass, zero concat) immediately recovered **43 of
    44** tail directions in just `1,600` steps (`4.900 → 4.547` Large, beating
    stock `4.717` while holding `18-lang` core at `2.310`).
  - Similarly, brute-forcing `biattn` Gemma 4 31B-IT past its transition shock
    by simply continuing longer yielded only a modest `−0.05` net MX24 average
    gain on the 48-lang / 32-dir panels.
- **Takeaway:** Do not compromise on a recommended optimizer merely to fit a
  partial/shared GPU share, and always design an explicit transition regime
  (balanced mix, decoupled param-group LRs, frozen/anchored sparse embeddings
  during shock absorption) for architecture or additional-input model surgery.
