# Same model, different harness

> **Summary:** Lewis, 2026-08-26 (arXiv:2608.26218). One harness, two configs, frozen weights. Under a 20,480-token window, mechanically shortening old tool results and nudging stalled loops raises Qwen3.6-35B-A3B from 43 to 72 complete solutions on a 169-task SWE-bench Verified cohort (mean fail-to-pass fraction 28% to 49%). At 262k tokens the solve-rate gap disappears. The tested models are not 4 GB residents. The window size is the 4 GB operating point.

**Sources:** [raw/harness-sensitivity-2026.md](../../raw/harness-sensitivity-2026.md)

---

## Setup

Yuj keeps a full run record in both arms. Control pastes that record in time order and stops when it no longer fits. Treatment rebuilds the model's view: new tool results stay intact, older tool bodies shrink by fixed character caps, and a detector with no model call flags repeated failures or rereads without edits, then inserts a fixed "try something else" turn. No learned summary.

Primary serving: Qwen3.6-35B-A3B, llama-server, Q4_K_XL, greedy. Cohort for the tight comparison: 169 SWE-bench Verified tasks, 20,480-token window, 480-second cap. Pro uses 316 tasks at 49,152 tokens. FeatureBench uses 183 tasks. Wide-window rows are earlier campaigns, so they do not isolate window size from code changes.

Fail-to-pass fraction (F2PF) is the share of tests that failed before the patch and pass after it. Resolution is the evaluator accepting the whole task.

## Results (with context)

Qwen3.6 pressure comparisons:

| Cohort | Mean F2PF | Complete solutions |
|---|---|---|
| Verified, 20,480 tok, n=169 | 28% to 49% | 43 to 72 |
| Pro, 49,152 tok, n=316 | 15% to 33% | 31 to 72 |
| FeatureBench, n=183 | 10.5% to 19.6% | 2 to 3 |

Paired tests on the pressured cohorts are p<0.0001. After Holm correction across six repository-level tests, Verified resolution is no longer significant. The F2PF gains and the Pro resolution gain remain.

Same 169 Verified tasks at 262,144 tokens: F2PF difference -0.3 points, interval [-4.5, +3.9]. Fewer than 1% of tasks hit the cap. Treatment still spends fewer prompt tokens per turn.

Same frozen treatment, no per-model retune, same 169 tasks and 20,480-token window:

| Model | Design | F2PF | Solutions |
|---|---|---|---|
| Qwen3.6-35B-A3B | DeltaNet/attention MoE | 28% to 49% | 43 to 72 |
| Devstral 2 | dense transformer | 17% to 37% | 22 to 53 |
| Nemotron-Cascade 2 | Mamba-2/attention MoE | 12% to 18% | 16 to 25 |
| Qwen3.8-27B | dense DeltaNet/attention | 20% to 35% | 32 to 54 |

Nemotron's resolution change is not significant (McNemar p=0.0636). Its F2PF change is (p=0.0169).

## Relevance to 4 GB VRAM target

None of these weights fit in 4 GB. The 20k window does: it is what a 4B model has left after weights on a 4 GB GPU ([budget math](../analysis/four-gb-budget-math.md)). The paper's own wide-window arm says the trick is not a free lunch once context is unconstrained. On a laptop it is constrained, so the harness is part of the solver.

[FrogNano](../training/frognano.md) shows the same split on an actual 4B: swapping R2E-Gym for a five-tool harness moves Qwen3.5-4B from 8.3% to 37.2% SWE-bench Verified before any RL. Lewis's treatment is narrower (view policy, not tool schema) and does not use a summary model, which keeps it inside the VRAM budget. [Paritok](../techniques/paritok.md) is the learned-compressor alternative and was not tested here.

## See Also

- [Harness comparison](../analysis/harness-comparison.md)
- [FrogNano](../training/frognano.md)
- [SWE-Bench](swe-bench.md)
- [Long context via filesystem](../analysis/long-context-via-filesystem.md)
- [llama.cpp](../runtimes/llama-cpp.md)
