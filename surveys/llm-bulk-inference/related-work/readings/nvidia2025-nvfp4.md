**Source:** *Pretraining Large Language Models with NVFP4* — [PDF](https://arxiv.org/pdf/2509.25149v2) · [arXiv](https://arxiv.org/abs/2509.25149v2)

## 2026-12-08 — 4-neon-high (purpose: Blackwell SM120 native 4-bit Tensor Core format mechanics; read: abstract, Sec 2–3)

- **Claims & mechanism:** Defines NVIDIA's Blackwell microscaling NVFP4 format: 16 contiguous E2M1 FP4 elements sharing one E4M3 FP8 block scale plus a global FP32 tensor scale (`extract/nvidia2025-nvfp4/html/2509.25149v2.md:L43, L95`). Demonstrates stable 12B training over 10T tokens matching FP8 validation loss by retaining sensitive layers in higher precision (`L99-L121, L166`), using Random Hadamard Transforms to suppress outliers, and stochastic rounding.
- **Meaning for our MT teacher:** Explains why `nvidia/Gemma-4-31B-IT-NVFP4` keeps `self_attn` and `lm_head` in BF16 while quantizing the 60 MLPs (67.8% of linear FLOPs) to NVFP4 W4A4, and why our RTX PRO 6000 Blackwell (SM120) can execute those MLPs on native 5th-gen FP4 Tensor Cores while L40S (SM89) cannot.
- **Not shown:** Multilingual MT MetricX-24 accuracy on low-resource non-Latin scripts (`si`, `sq`, `zh`) — being measured directly in Wave 1.
