# Nemotron 3.5 Lightning (30B-A3B)

> **Summary:** NVIDIA, 2026-08-11. Hybrid Mamba-2 + MoE + a few attention layers, 30B total / 3B active, 1M context, OpenMDW-1.1. Official NVFP4 checkpoint: SWE-bench Verified 52.80, Terminal-Bench 2.1 23.46. Published single-GPU targets are a DGX Spark or an H100. It does not fit a 4 GB laptop.

**Sources:** [raw/nemotron-3-5-lightning.md](../../raw/nemotron-3-5-lightning.md)

---

## What it is

Successor, in the 30B-A3B slot, to the Nemotron 3 Nano 30B line. Not a successor to the 4B [Nemotron-3-Nano](nemotron-3-nano.md), which remains the 4 GB-resident NVIDIA model. Pretrained past 20T tokens on an NVFP4 recipe, with MTP layers in the checkpoint. The NVFP4 release quantizes routed and shared experts to W4A16 ("Four Over Six") and keeps Mamba projections plus the KV cache in FP8.

The card also ships DSpark, MTP, and DFlash draft checkpoints. DSpark is the one NVIDIA points at for low-concurrency DGX Spark serving. See [DSpark](../techniques/dspark.md).

## Benchmarks (with context)

Card numbers. SWE-bench and Terminal-Bench ran under NeMo Evaluator; most other tasks under NeMo Gym. Quant for the BF16 column is the BF16 checkpoint. Context length at eval is not stated beyond the training notes.

| Task | BF16 | NVFP4 |
|---|---|---|
| SWE-bench Verified | 51.56 | 52.80 |
| SWE-bench Multilingual | 39.33 | 36.47 |
| Terminal-Bench 2.1 | 24.58 | 23.46 |
| GPQA Diamond, no tools | 75.44 | 75.57 |
| AA-LCR (long context) | 52.00 | 49.19 |

No LiveCodeBench or BFCL number on the card. The 52.8% Verified score is below [FrogNano](../training/frognano.md)'s 61.5% at 4B, on a different harness (NeMo Evaluator vs Leaf) and a different quant. Do not read that gap as a pure size ranking.

## Relevance to 4 GB VRAM target

The card's single-GPU list is DGX Spark (GB10) or H100, with Ampere only through W4A16 kernels. There is no 4 GB recipe. 30B of experts do not reside in 4 GB; the 3B active count is the decode-compute figure, not the weight footprint. Offload stacks ([KTransformers](../runtimes/ktransformers.md), [DALI](../runtimes/dali-moe.md)) are the only theoretical path, and this card does not document them.

Use it as a quality reference for "what 3B-active hybrid MoE scores when memory is not the constraint," and keep [Nemotron-3-Nano-4B](nemotron-3-nano.md) as the NVIDIA model that actually loads.

## See Also

- [Nemotron-3-Nano-4B](nemotron-3-nano.md)
- [Mamba / SSM hybrids](../architectures/mamba-ssm-hybrids.md)
- [MoE active-parameter architectures](../architectures/moe-active-param.md)
- [DSpark](../techniques/dspark.md)
- [SWE-Bench](../benchmarks/swe-bench.md)
- [4 GB budget math](../analysis/four-gb-budget-math.md)
