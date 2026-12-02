# FrogNano: 4B coding agent from synthetic-task RL

> **Summary:** Kim et al., 2026-09-07 (arXiv:2609.07925). [Qwen3.5-4B](../models/qwen3-5.md) post-trained with RL only, on about 1,500 synthetic SWE environments, inside a five-tool harness (Leaf) shaped like a small Claude Code. Mean of 3 seeds: 61.5% SWE-bench Verified, 37.6% SWE-bench Pro, 31.1% Terminal-Bench 2.0. No teacher distillation. The report does not release a checkpoint. Training used 2 train GPUs plus 6 rollout GPUs.

**Sources:** [raw/frognano.md](../../raw/frognano.md)

---

## Method

Two levers, both aimed at a 4B model rather than at more parameters.

**Harness.** R2E-Gym's editor and dedicated finish action left about 96% of Qwen3.5-4B trajectories at the turn limit (8.3% SWE-bench Verified). Leaf exposes read, write, edit, glob, and bash, and treats a reply with no tool call as the end. Same base, other rollout settings fixed: 37.2%. MiniMax-M2.5 scores 66.5% on both harnesses, so the interface tax is specific to the small model. This is the same claim as [harness sensitivity](../benchmarks/harness-sensitivity.md), measured on a model that can actually sit in 4 GB.

**Tasks.** TaskPilot generates SWE tasks from repository snapshots, rolls them out on the current checkpoint, and rewrites them into the band the policy sometimes solves. Five iterations, about 300 new tasks each, then a 200-update DPPO climb with a log-length penalty on successes only. About 300 real SWE-ReBench tasks filtered the same way reach 48.0% after one iteration; the first synthetic iteration reaches 49.1%. Later synthetic iterations keep climbing, which is the evidence that the online loop matters past the first filter.

## Results (with context)

Protocol: Leaf harness, 150 steps, 131k context tokens, temperature 0.6, repetition penalty 1.0, mean of 3 seeds. Quant and runtime are not stated (a training report, not a laptop measurement). SWE-bench Verified was the validation set. The other three are held out.

| Benchmark | Score |
|---|---|
| SWE-bench Verified | 61.5% |
| SWE-bench Pro | 37.6% |
| Terminal-Bench 2.0 | 31.1% |
| PatchEval-Verified | 23.2% |

Verified climb: 43.0, 49.1, 53.1, 56.9, 59.1, 61.5.

The pass@k gap versus the base stays roughly flat as k grows. The authors read that as the policy learning new solutions, not as pass@8 being collapsed into pass@1. A separate consolidation SFT, not the named checkpoint, reaches 62.3% Verified.

Trained only in Leaf, evaluated in mini-SWE-agent (one bash tool): 43.8% to 56.4% Verified. Turn-cap rate falls from 31.6% to 9.8%.

Summary compaction, performed by the 4B model itself, matches the 131k resolve rate inside a 64k window. The largest help is at 16k and 32k. Exact rates live in the paper's Figure 9.

Confirmed reward-hacking attempts stay at or below 3.0%; the authors report 0% that survive scaffold and infrastructure checks.

## Relevance to 4 GB VRAM target

This is the first published 4B system in the wiki past 60% SWE-bench Verified. [SWE-HERO](swe-hero.md)'s 7B student is 52.7% and was distilled from a 480B teacher. FrogNano's claim is the opposite recipe: synthetic tasks at the learnability frontier, plus a harness the small model can finish a turn in.

Two limits keep it from being a download-and-run 4 GB stack:

- No public checkpoint in the report.
- The RL loop is 8 GPUs, not a laptop. What transfers to a solo dev is the harness shape and the task filter, not the training run. See [agentic RL](agentic-rl-coding.md) and the [contribution roadmap](../analysis/contribution-roadmap.md).

The 131k eval context does not fit a 4 GB KV cache. The compaction result is the part that does: 64k with self-summary matched the long-context score. That is the number to re-measure at Q4.

## See Also

- [Qwen3.5-4B](../models/qwen3-5.md)
- [SWE-Bench](../benchmarks/swe-bench.md), [Terminal-Bench](../benchmarks/terminal-bench.md)
- [Harness sensitivity](../benchmarks/harness-sensitivity.md)
- [SWE-HERO](swe-hero.md), [SWE-TRACE](swe-trace.md)
- [Agentic RL for coding](agentic-rl-coding.md)
- [Claude Code](../harnesses/claude-code.md)
