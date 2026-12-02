# DSpark

> **Summary:** Cheng et al. (DeepSeek-AI and Peking University), July 2026 (arXiv:2607.05147). Speculative decoding that drafts a block in one parallel pass, then repairs intra-block dependence with a cheap sequential head. On Qwen3-4B, macro-average accepted length is 30.9% above a matched Eagle3 and 16.3% above a matched DFlash. A 2-layer DSpark beats a 5-layer DFlash. llama.cpp exposes it as `draft-dspark`.

**Sources:** [raw/dspark.md](../../raw/dspark.md), [raw/llama-cpp-aug-2026.md](../../raw/llama-cpp-aug-2026.md)

---

## Method

Parallel drafters (DFlash, and the block-diffusion line in [DDTree](ddtree.md)) propose a whole block at once and then lose acceptance down the block, because each position ignores the tokens just sampled. Autoregressive heads ([EAGLE-3](eagle-3.md)) condition correctly and pay a forward pass per draft token, so they stay shallow.

DSpark keeps a 5-layer parallel backbone and adds a Markov head (default) that adjusts the next-token logits from the previous draft token only. An RNN head stores a short state inside the block; the paper finds it barely beats the Markov head and is harder to implement. A confidence head can cut the verification length; the offline table turns that scheduler off so the comparison is draft quality, not serving policy.

Training alignment: Eagle3 (1 layer), DFlash (5 layers), and DSpark (5 layers) share data, block size 7, and the target's feature layers. The authors release all three checkpoints.

## Results (with context)

Accepted length per round, including the bonus token, temperature 1.0, fixed block, no confidence scheduling.

| Target | vs matched Eagle3 | vs matched DFlash |
|---|---|---|
| Qwen3-4B | +30.9% | +16.3% |
| Qwen3-8B | +26.7% | +18.4% |
| Qwen3-14B | +30.0% | +18.3% |

Qwen3-4B, DSpark, by domain: about 5.57 (math), 5.12 (code), 3.49 (chat). Code is the relevant one for this wiki, and it is well below the math number. A 2-layer DSpark already exceeds 5-layer DFlash on all three domains, which is the memory-relevant ablation: draft depth is cheap to cut. Sequential-head latency at batch 128 is 0.2-1.3% of the round, because verification is the target forward.

The online speedups in the paper (+60% to +85% per user vs MTP-1 at matched throughput) are on a DeepSeek-V4-Flash serving stack, not a 4 GB GPU.

## Relevance to 4 GB VRAM target

The 4B target result is the one that matches the laptop. Draft cost is a few transformer layers plus a low-rank head, which is the same budget class as an EAGLE head in [speculative decoding at 4 GB](../analysis/spec-decoding-at-4gb.md). MTP heads already inside [Qwen3.5-4B](../models/qwen3-5.md) cost zero extra weights and are the default when VRAM is gone. DSpark is the step up when a small draft checkpoint still fits.

As of 2026-09-21, llama.cpp's speculative docs list `draft-dspark` next to `draft-dflash`, `draft-eagle3`, and `draft-mtp`. [Nemotron 3.5 Lightning](../models/nemotron-3-5-lightning.md) ships an official DSpark drafter, but that target does not fit 4 GB.

No laptop tok/s for DSpark is in these sources. Acceptance length is not speedup.

## See Also

- [EAGLE-3](eagle-3.md), [DDTree](ddtree.md), [MoE-Spec](moe-spec.md)
- [Speculative decoding at 4 GB](../analysis/spec-decoding-at-4gb.md)
- [llama.cpp](../runtimes/llama-cpp.md)
- [Qwen3.5-4B](../models/qwen3-5.md)
