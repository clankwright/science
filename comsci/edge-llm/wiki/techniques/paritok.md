# Paritok-4B: extractive context compression for coding agents

> **Summary:** Shi and Chen, 2026-08-25 (arXiv:2608.24188). A 264 MB LoRA on Qwen3-4B that deletes spans from coding-agent context instead of paraphrasing them. On all 300 SWE-bench Lite instances, single-shot, it keeps 25.7% of the tokens and 86.5% of claude-sonnet-4-5's uncompressed solve rate. The paper's own host target is a 24 GB GPU. The paired test at this sample size is not significant.

**Sources:** [raw/paritok-4b.md](../../raw/paritok-4b.md)

---

## Method

General prompt compressors rewrite prose and damage identifiers. Paritok is extractive: it copies spans and marks deletions with a closed vocabulary. It is also told the agent's current task, and the authors measure that this changes which lines survive inside a retained segment, not how much is retained overall.

Training: LoRA rank 32 on Qwen3-4B-Instruct-2507, bf16 SFT (not QLoRA), Unsloth. Data is 40,606 teacher-validated examples distilled from 67,074 OpenHands trajectories (SWE-Gym and SWE-rebench). SWE-bench Lite is held out. Apache-2.0 weights, data, and scripts.

Held-out copy audit: 96.2% of emitted identifiers, paths, and numbers already occur in the input.

## Results (with context)

The eval is not an agent loop. Oracle files, one compressed prompt, claude-sonnet-4-5 at temperature 0 with no tools, official Docker scorer. "Quality retained" is the compressed resolve rate divided by the uncompressed one, both over all 300 instances. A patch that fails to apply counts as unresolved.

| Compressor | Tokens kept | Quality retained |
|---|---|---|
| Paritok-4B, raw source | 25.7% | 86.5% |
| Paritok-4B, cat -n input | 27.8% | 89.3% |
| gpt-4.1-mini | 50.2% | 85.6% |
| gpt-5 | 61.9% | 93.6% |

Line-numbered arm: 30 instances solved only uncompressed, 17 only compressed, McNemar p=0.079. The authors estimate the 95% interval on the quality ratio at roughly +/-20-30% of the printed value. Apply failures are 3x more common after compression; they reject a denominator that would hide those and print 92.8%.

## Relevance to 4 GB VRAM target

The compressor was sized for a 24 GB GPU at 16k context. A 7B backbone was dropped because it does not fit that box with KV cache. Stacking a second 4B next to a coding model is not a 4 GB plan. The 264 MB adapter is small; the base model is not, once context is real.

What carries over is the design constraint: at 4 GB the context window is the scarce resource ([budget math](../analysis/four-gb-budget-math.md)), and a compressor that rewrites code is the wrong tool. [FrogNano](../training/frognano.md)'s self-summary compaction and the mechanical shortening in [harness sensitivity](../benchmarks/harness-sensitivity.md) are the two 2026 alternatives that do not add a second model. Paritok has not been measured inside either of those loops. The authors say so: this is a floor on single-shot reading, not a multi-turn token saving.

## See Also

- [Long context via filesystem](../analysis/long-context-via-filesystem.md)
- [Harness sensitivity](../benchmarks/harness-sensitivity.md)
- [FrogNano](../training/frognano.md)
- [4 GB budget math](../analysis/four-gb-budget-math.md)
