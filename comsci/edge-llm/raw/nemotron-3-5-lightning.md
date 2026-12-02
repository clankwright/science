# NVIDIA Nemotron 3.5 Lightning 30B-A3B
Authors: NVIDIA | Date: 2026-08-11
URL: https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-NVFP4
Card mirror: https://build.nvidia.com/nvidia/nemotron-3.5-lightning-30b-a3b/modelcard
License: OpenMDW-1.1

- Hybrid MoE: interleaved Mamba-2, MoE, and a few attention layers. 30B total, 3B active. Context up to 1M. Pretrain >20T tokens on an NVFP4 recipe, plus MTP layers.
- Checkpoints: BF16 and NVFP4. NVFP4 PTQ is "Four Over Six" W4A16 on routed and shared experts, FP8 per-tensor on Mamba in/out projections and on the KV cache. Calibration: 1000 samples, 32k tokens.
- Published single-GPU targets: 1x DGX Spark (GB10) or 1x H100. Blackwell and Hopper native; Ampere via W4A16. No 4 GB deployment recipe on the card.
- Speculative decoding shipped with the release: DSpark (recommended for low-concurrency DGX Spark), plus MTP and DFlash draft checkpoints.

Scores on the card. Most tasks use NeMo Gym; SWE-bench and Terminal-Bench use NeMo Evaluator. The card says the numbers apply to the official NVFP4 checkpoint; both columns are printed.

| Task | BF16 | NVFP4 |
|---|---|---|
| SWE-bench Verified | 51.56 | 52.80 |
| SWE-bench Multilingual | 39.33 | 36.47 |
| Terminal-Bench 2.1 | 24.58 | 23.46 |
| GPQA Diamond (no tools) | 75.44 | 75.57 |
| MMLU Pro | 81.94 | 81.62 |
| AA-LCR | 52.00 | 49.19 |
| PinchBench | 85.37 | 83.43 |

No LiveCodeBench or BFCL number on the official card. Harness, quant-for-the-BF16-column, and context length used at eval are not fully specified beyond the notes above.
