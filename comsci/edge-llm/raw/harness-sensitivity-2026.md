# Same Model, Different Harness: Different Coding-Agent Results
Author: Sydney Lewis | Date: submitted 2026-08-26 (arXiv:2608.26218)
URL: https://arxiv.org/abs/2608.26218

- Harness: Yuj. Control shows the full chronological conversation and stops when it no longer fits. Treatment keeps the same record but (1) shortens older tool-result bodies by fixed rules as the window fills, with no model summary, and (2) applies a frozen detector that flags repeated failures or rereads-without-edits and injects a fixed intervention. The model still writes the patch.
- Primary model: Qwen3.6-35B-A3B, llama-server, Q4_K_XL, greedy. Not a 4 GB resident model. Transfer models, same frozen treatment, no retune: Devstral 2 (dense; Mistral, Dec 2025), Nemotron-Cascade 2 (Mamba-2/attention MoE; arXiv:2603.19220), Qwen3.8-27B (dense DeltaNet/attention; card 2026-08).
- Tight Verified cohort: 169 tasks, 20,480-token window, 480-second attempt cap. Qwen3.6 mean per-task fail-to-pass fraction 28% to 49%; complete solutions 43 to 72. Exact paired tests p<0.0001. Holm correction across six repository-level tests keeps the three F2PF increases and the Pro resolution increase; Verified resolution does not stay significant after Holm.
- Same model, Pro pressure cohort (316 tasks, 49,152 tokens): F2PF 15% to 33%, solutions 31 to 72.
- FeatureBench pressure (183 tasks): F2PF 10.5% to 19.6%; complete solutions stay sparse (2 to 3).
- Wide window (262,144) on the same 169 Verified tasks: treatment-minus-control F2PF is -0.3 points, 95% interval [-4.5, +3.9]. Under 1% of tasks hit the context cap. Treatment still sends fewer prompt tokens per turn. Cross-window comparison is successive campaigns, so window size is not isolated from run-era changes.
- Transfer, same 169 tasks, 20,480 tokens, 480 seconds:

| Model | F2PF control to treatment | Solutions |
|---|---|---|
| Qwen3.6-35B-A3B | 28% to 49% | 43 to 72 |
| Devstral | 17% to 37% | 22 to 53 |
| Nemotron-Cascade 2 | 12% to 18% | 16 to 25 |
| Qwen3.8-27B | 20% to 35% | 32 to 54 |

- Nemotron resolution McNemar p=0.0636 (not significant). F2PF sign test p=0.0169.
- Untreated Yuj vs mini-SWE-agent v2.2.8 on all 500 Verified tasks with GPT-5.5: 87.6% outcome agreement, Cohen's kappa 0.66.
