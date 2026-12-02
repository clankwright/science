# Qwen3.5 small (4B, with 0.8B / 2B / 9B siblings)

> **Summary:** Qwen Team, 2026-03-02. Dense-hybrid multimodal agents at 0.8B, 2B, 4B, and 9B. The 4B is the one that fits a 4 GB laptop: 24 Gated DeltaNet blocks and only 8 full-attention blocks, 262K native context, MTP trained in. Official card: LiveCodeBench v6 55.8, BFCL-V4 50.3. It is the base [FrogNano](../training/frognano.md) RL-tunes to 61.5% SWE-bench Verified.

**Sources:** [raw/qwen3-5.md](../../raw/qwen3-5.md), [raw/lfm2-5-2-6b.md](../../raw/lfm2-5-2-6b.md), [raw/frognano.md](../../raw/frognano.md)

---

## Architecture

Qwen's 4B card: 4B parameters, hidden 2560, 32 layers arranged as 8 repeats of (3 Gated DeltaNet blocks, then 1 gated-attention block). Full attention is 16 query heads and 4 KV heads. Context is 262,144 tokens natively and the card says it extends to about 1,010,000. MTP is trained; the SGLang example runs NEXTN speculation (3 steps, 4 draft tokens) with no second model.

Liquid AI's August 2026 table labels this checkpoint 4.7B. The Qwen card says 4B. Use the card's count unless a weight dump says otherwise.

The KV-cache implication is the same structural one as [hybrid SSM models](../architectures/mamba-ssm-hybrids.md): most layers do not store a KV cache. A measured (quant, context) VRAM tuple is not in the sources. Weights-only community figures are not recorded here.

## Benchmarks (with context)

From the Qwen3.5-4B card, protocol not fully specified:

| Benchmark | 4B | 9B sibling |
|---|---|---|
| LiveCodeBench v6 | 55.8 | 65.6 |
| BFCL-V4 | 50.3 | 66.1 |
| TAU2-Bench | 79.9 | 79.1 |
| GPQA Diamond | 76.2 | 81.7 |

[Liquid's re-eval](lfm2-5.md) (vLLM, temperature 0.6, max 32,768 output tokens for "other" evals) reports LiveCodeBench v6 60.85 and BFCL-V4 50.56 for this 4B. BFCL agrees with the card. LiveCodeBench does not. Both numbers stay, with the protocol attached. No SWE-bench number on the card. Under the Leaf harness, the untouched base scores 37.2% SWE-bench Verified; see [FrogNano](../training/frognano.md).

0.8B and 2B shipped the same day. Their scores are not on the 4B card, so this page does not quote them.

## Relevance to 4 GB VRAM target

The 4B is the new dense-hybrid default to set next to [Nemotron-3-Nano-4B](nemotron-3-nano.md) (LiveCodeBench 51.8, BFCL v3 61.1, Q4_K_M 2.9 GB). The two BFCL numbers are different leaderboard versions and are not a ranking. The 9B sibling is the quality step up and is the one that stops fitting once KV cache is real.

MTP on the checkpoint itself is the practical speculative-decoding path: no extra draft weights. A separate [DSpark](../techniques/dspark.md) head is the higher-acceptance option when a few hundred MB remain.

## See Also

- [FrogNano](../training/frognano.md)
- [LFM2.5-2.6B](lfm2-5.md)
- [Gemma 4](gemma-4.md)
- [Nemotron-3-Nano-4B](nemotron-3-nano.md)
- [DSpark](../techniques/dspark.md)
- [LiveCodeBench](../benchmarks/livecodebench.md), [BFCL](../benchmarks/bfcl.md)
