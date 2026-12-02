# DSpark: Confidence-Scheduled Speculative Decoding with Semi-Autoregressive Generation
Authors: Xin Cheng et al. (Peking University and DeepSeek-AI) | Date: July 2026
URL: https://arxiv.org/abs/2607.05147

- Drafter: a parallel DFlash-style backbone (5 layers in the main comparison) plus a lightweight sequential head (Markov by default; RNN variant is marginal). Block size aligned to 7 with the Eagle3 and DFlash baselines. Eagle3 uses 1 layer. Same training data and the same target feature layers for all three drafters. Checkpoints for Eagle3, DFlash, and DSpark are released by the authors.
- Offline metric is accepted length per round, including the bonus token, temperature 1.0, confidence scheduler off (fixed block).
- Macro-average accepted length vs Eagle3: +30.9% on Qwen3-4B, +26.7% on Qwen3-8B, +30.0% on Qwen3-14B. Vs DFlash: +16.3%, +18.4%, +18.3%. Also gains on Gemma 4 12B.
- Qwen3-4B domain split for DSpark: about 5.57 math, 5.12 code, 3.49 chat.
- A 2-layer DSpark beats a 5-layer DFlash on math, code, and chat. Widening the block from 7 to 15 increases DSpark's lead over DFlash (suffix decay hurts pure parallel drafts).
- Sequential-head overhead at batch 128: 0.2% to 1.3% of full-round latency when draft length goes from 4 to 16, because the target verification dominates.
- Online (DeepSeek-V4-Flash serving, not a 4 GB box): at a matched throughput, per-user speed +60% to +85% vs MTP-1. A 120 tok/s/user SLA point is called out as an interactivity-frontier result, not a typical multiplier.
- llama.cpp exposure as of 2026-09-21 is in raw/llama-cpp-aug-2026.md (`draft-dspark`), separate from this paper's vLLM-style eval.
