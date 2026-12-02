# Mamba / SSM and Hybrid Architectures

> **Summary:** State-space models (Mamba, Mamba-2, Mamba-3) and SSM-Transformer hybrids (Jamba, Zamba2, Hymba). Linear-time sequence modeling with selective state spaces. The structural insight: SSMs and Transformers are connected via state-space duality (Mamba-2). Hybrids interleave Mamba layers with shared attention layers, getting the throughput of SSM/RNN with the quality of Transformer attention. **For 4 GB VRAM, the hybrid family's small KV cache is the structural advantage.**

**Sources:** [raw/lfm2.md](../../raw/lfm2.md), [raw/mamba-3.md](../../raw/mamba-3.md). External: arXiv:2312.00752 (Mamba), arXiv:2405.21060 (Mamba-2), arXiv:2603.15569 (Mamba-3, ICLR 2026), Zyphra Zamba2 model cards.

---

## Mamba family

- **Mamba (2023):** Linear-time sequence modeling with selective state spaces. Replaces attention with a state-space mechanism that admits a linear recurrence.
- **Mamba-2 (ICML 2024, arXiv:2405.21060, Dao & Gu):** State-space duality (SSD) framework formally connecting SSMs and attention. Mamba-2's core layer is 2-8x faster than Mamba's selective SSM at competitive quality.
- **Mamba-3 (arXiv:2603.15569, March 2026, ICLR 2026):** Three deltas over Mamba-2: (1) exponential-trapezoidal SSM discretization subsuming the short conv used by current linear models, (2) complex-valued state update enabling state tracking that S6 cannot do, (3) MIMO formulation raising arithmetic intensity without increasing decode latency. **At 1.5B: +1.8 average downstream accuracy over Gated DeltaNet** (+0.6 from core, +1.2 from MIMO). **Achieves Mamba-2 perplexity at half the state size**; direct VRAM win for 4 GB. No coder-tuned Mamba-3 checkpoint exists yet; this is the obvious base for one.

### DUET: Disaggregated Hybrid Mamba-Transformer Serving (March 2026)

arXiv:2603.15530. Splits Mamba-Transformer hybrid serving into prefill-specialized and decode-specialized model packages, exploiting that Mamba dominates decode latency while attention dominates prefill quality. Targets multi-GPU serving; the decode-specialized-weights idea is portable to single-GPU offload schemes.

## Hybrid models

Pure Mamba/SSM models underperform attention on retrieval-heavy and copy-heavy tasks. Hybrids fix this by interleaving SSM layers (cheap, fast, no KV cache) with a few attention layers (where retrieval matters).

Notable members:
- **Jamba 1.5 (AI21):** Mamba + attention + MoE.
- **Zamba2 (Zyphra, Nov 2024):** Mamba2 backbone + 2 shared attention layers. 1.2B and 7B variants. ~4x throughput of an equal-parameter transformer. Among small models (≤8B), claims to lead in quality and performance per parameter.
- **Hymba (NVIDIA, 2024):** Mamba + attention with parallel processing.
- **[LFM2](../models/lfm2.md) (Liquid AI, Nov 2025):** Gated short convolutions + GQA; different building blocks but same hybrid spirit. [LFM2.5-2.6B](../models/lfm2-5.md) (Aug 2026) keeps that layout at 2.69B.
- **[Qwen3.5-4B](../models/qwen3-5.md) (Mar 2026):** Gated DeltaNet, not Mamba. 24 linear blocks and 8 attention blocks. Same KV-cache reason to care.
- **[Nemotron-3-Nano-4B](../models/nemotron-3-nano.md):** Mamba-2 with 4 attention layers. The 30B-A3B [Lightning](../models/nemotron-3-5-lightning.md) follow-on does not fit 4 GB.

## Why hybrids matter for 4 GB VRAM

KV cache is the dominant VRAM cost beyond 32k context. Mamba-style layers need *no* KV cache (they carry a fixed-size state instead). A hybrid with 2-4 attention layers stores KV for those layers only, reducing cache footprint roughly proportionally.

For the 4 GB target this means: a 7B hybrid at long context can fit where a 7B pure-attention model cannot.

Concrete: Zamba2-7B at Q4 (~4 GB weights) fits the budget; KV cache for its 2 shared attention layers at 32k context is small enough to leave headroom. A pure-attention 7B in the same budget caps out around 8-16k effective context.

## Caveats

- Hybrids trail pure-attention SOTA on rapidly-moving benchmarks; ecosystem (kernels, harness compatibility, quant support) lags.
- Tool-call format conformance not as well measured for hybrids; possible (untested) failure mode.
- As of September 2026 the coder-shaped hybrids that exist are [Qwen3.5-4B](../models/qwen3-5.md) (Gated DeltaNet) and [Nemotron-3-Nano-4B](../models/nemotron-3-nano.md) (Mamba-2). A Mamba-3 coder checkpoint still does not.

## Half-state-size at parity (Mamba-3): what it changes for 4 GB

Mamba-3's claim is achieving Mamba-2 perplexity at half the recurrent state size. For a 1.5B-class hybrid this halves the state-memory contribution to the VRAM budget. Combined with [Long Context via Filesystem](../analysis/long-context-via-filesystem.md), the case for SSM hybrids on 4 GB sharpens: less critical for raw context length (filesystem tools handle that) but still relevant for sustained decode throughput on long agent traces.

## See Also

- [LFM2](../models/lfm2.md)
- [Nemotron-3-Nano-4B](../models/nemotron-3-nano.md) (hybrid Mamba-2 + Transformer, 4 GB-class)
- [DASH-KV](../techniques/dash-kv.md) (compute-side; complements SSM-style state compression)
- [StructKV](../techniques/structkv.md)
- [MoE active-param efficiency](moe-active-param.md)
