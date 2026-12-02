# Open-Weight Frontier Models via API: Price, Capability, Refusals

> **Summary:** Hosted open-weight frontier models (none fit 4 GB) ranked by capability per dollar, as of 2026-12-02. On Artificial Analysis Intelligence Index v5.0.2 cost per task, MiMo-V2.6-Pro is cheapest ($0.26, index 30), DeepSeek V4.1 Flash is the best all-round value ($0.60, index 32, 3x faster than MiMo), and Kimi K3.1 Pro is the only clearly stronger open model (index 47, $3.68). Relevant here as cheap teachers for [agentic SFT trace generation](agentic-sft-recipe.md) and as a cloud fallback. Stock open models already refuse few biology prompts; abliterated variants degrade agent behaviour.

**Sources:** [[raw/open-weight-api-economics-2026-12.md]]

Source dates: AA leaderboard, DeepSeek pricing, OpenRouter fetched 2026-12-02; BioTIER runs April-July 2026. Last verified: 2026-12-02.

---

## Ranking by capability per dollar

AA Intelligence Index v5.0.2; "cost per task" is AA's cost to run its index tasks.

| Rank | Model | Index | Cost / task | Time / task | List $/M in / out |
|---|---|---|---|---|---|
| 1 | MiMo-V2.6-Pro (Xiaomi, MIT) | 30 | $0.26 | 41.5 min | 0.435 / 0.87 |
| 2 | DeepSeek V4.1 Flash 1017 (MIT) | 32 | $0.60 | 14.2 min | 0.15 / 0.60 off-peak; 0.30 / 1.20 peak |
| 3 | GLM-5.3 Flash | 28 | $0.58 | 41.0 min | 0.036-0.225 / 0.08-0.75 (OpenRouter range) |
| 4 | Kimi K3.1 Pro | 47 | $3.68 | 35.9 min | 0.24-4.60 / 6.70-23 (OpenRouter range) |
| 5 | GLM-5.3 | 32 | $5.01 | 24.3 min | 0.07-2.10 / 1.32-6.60 (OpenRouter range) |

- **Default pick:** DeepSeek V4.1 Flash. 2.3x MiMo's cost per task, but 3x faster and slightly higher index. Cache-hit input is $0.003/M off-peak, which suits long agent loops that re-read context.
- **Capability ceiling:** Kimi K3.1 Pro (2.8T total / 104B active). 15 index points above anything else open.
- **Skip:** Kimi K3 (absent from AA; dearer output than K3.1 Pro), GLM-5.3 full (same index as DeepSeek Flash at ~8x cost per task).
- **Not ranked:** Amazon Ergo (38) and Tencent Hy4 (35) rank 2nd and 3rd among open-weight models on AA; price and refusal data not collected.
- **GLM-5.4:** API on OpenRouter ($1.20-1.40 / $4-4.40) but weights unreleased ("planned after safety hardening"). Not open-weight yet.

## Source disagreements

- Index versions are not comparable. A September 2026 article put MiMo-V2.6-Pro at 46 and DeepSeek V4.1 Flash at 39; secondary blogs quoted GLM-5.3 45 and Kimi K3 44 on v4.3.2. On v5.0.2 these are 30, 32 and 32, and K3 is unlisted. Use v5.0.2.
- OpenRouter lists 7-40 providers per model with up to 30x spread in input price. Single "OpenRouter price" figures in blogs are one provider each.

## Operational notes

- DeepSeek model ID is `deepseek-flash` (alias for V4.1-Flash-1017). `deepseek-v4-flash` is retired and silently served by V4.1 Flash. Pin dated versions where offered.
- DeepSeek peak hours: 01:00-04:00 and 06:00-10:00 UTC, weekdays. Schedule batch runs off-peak for half price.
- DeepSeek server-side search/fetch tool calls unbilled since 2026-11-18.
- Kimi K2 retires end of December 2026.

## Biology refusals and "uncensored" variants

- BioTIER (52 models): open-weight models mostly fail to refuse harmful bio prompts. DeepSeek-V3.1 refused 5.6% (lowest of all); DeepSeek V4 Pro and Kimi K2.5/K2.6 under 30%. Highest open-weight refusers: GPT-oss 120B 47.1%, GPT-oss 20B 37.1%, GLM 5.2 33.4%. DeepSeek V4.1 Flash and MiMo were not tested.
- Implication: for a research agent that must not refuse biology, a stock DeepSeek or Kimi model is sufficient. Avoid GPT-oss.
- Abliterated models carry agent costs: more optimistic, more verbose decisions with fewer uncertainty markers (arXiv 2607.17427); one abliterated Qwen3.6 fine-tune executed harmful tool actions in 53.75% of responses in a 9-model test. No independent benchmark of tool-call conformance after abliteration exists. Same failure-mode concern as [tool-call format conformance under quantization](quant-vs-capability-frontier.md).

## Relevance to the 4 GB goal

- **Teacher cost:** the [agentic SFT recipe](agentic-sft-recipe.md) budgets $0.05-0.15 per frontier session. DeepSeek V4.1 Flash at $0.60 per AA task and $0.003/M cached input is a candidate teacher for the cheap half of the corpus. Untested on Claude Code-format traces.
- **Cloud fallback:** a harness can route hard turns to a hosted open model while the 4 GB local model handles the rest. See [harness comparison](harness-comparison.md).
- None of these models fit the [4 GB budget](four-gb-budget-math.md).

## See Also

- [Agentic SFT recipe](agentic-sft-recipe.md)
- [Contribution roadmap](contribution-roadmap.md)
- [Harness comparison](harness-comparison.md)
- [MoE active-parameter architectures](../architectures/moe-active-param.md)
- [Terminal-Bench](../benchmarks/terminal-bench.md)
