# Open-weight frontier models: API price, capability, bio refusals (Dec 2026) — source extract

Extracted 2026-12-02. Primary sources fetched and checked the same day; secondary sources marked.

## Artificial Analysis Intelligence Index v5.0.2 (primary)

Sources: https://artificialanalysis.ai/leaderboards/models , https://artificialanalysis.ai/models/open-source

| Model (as listed) | Index | Cost per Task (USD) | Time per Task (min) |
|---|---|---|---|
| Kimi K3.1 Pro | 47 | 3.68 | 35.9 |
| DeepSeek V4.1 Flash 1017 (Max) | 32 | 0.60 | 14.2 |
| GLM-5.3 Max | 32 | 5.01 | 24.3 |
| MiMo-V2.6-Pro | 30 | 0.26 | 41.5 |
| GLM-5.3-Flash Max | 28 | 0.58 | 41.0 |

- Top open-weight by index: Kimi K3.1 Pro 47, Amazon Ergo 38, Tencent Hy4 35, DeepSeek V4.1 Flash 1017 32, ERNIE 5.5 Flash Preview / Inkling 2 Small 31.
- Not listed: Kimi K3, GLM-5.4.
- Kimi K3.1 Pro: 2.8T total / 104B active, 1M context, 34 tok/s.
- Older index scores (VentureBeat, 2026-09-21, version unnamed): MiMo-V2.6-Pro 46, DeepSeek V4.1 Flash 39, DeepSeek V4.1 Pro 36. Secondary blogs quoted GLM-5.3 45, Kimi K3 44 on v4.3.2. Not comparable with v5.

## DeepSeek official pricing (primary)

Source: https://api-docs.deepseek.com/quick_start/pricing

- Model IDs: `deepseek-flash` = DeepSeek-V4.1-Flash-1017; `deepseek-v4-pro` = DeepSeek-V4-Pro-0813. Legacy `deepseek-v4-flash` retired, served by V4.1-Flash-1017 at Flash price.
- USD per 1M tokens, off-peak / peak:
  - deepseek-flash: cache-hit input 0.003 / 0.006; cache-miss input 0.15 / 0.30; output 0.60 / 1.20.
  - deepseek-v4-pro: cache-hit 0.022 / 0.044; cache-miss 0.66 / 1.32; output 1.98 / 3.96.
- Peak: 01:00-04:00 and 06:00-10:00 UTC, Mon-Fri, excluding Chinese public holidays. Off-peak = half of peak.
- 1M context, 384K max output; thinking mode default. Server-side search/fetch tool calls unbilled since 2026-11-18.

## OpenRouter provider price ranges (primary, USD per 1M input / output)

- deepseek/deepseek-v4.1-flash: 0.0507-0.45 / 0.2028-1.80
- xiaomi/mimo-v2.6-pro: Xiaomi 0.435 / 0.87; DeepInfra 0.387 / 0.783
- z-ai/glm-5.3: 0.0697-2.10 / 1.32-6.60 (~40 providers)
- z-ai/glm-5.3-flash: 0.0356-0.225 / 0.0815-0.75
- moonshotai/kimi-k3.1-pro: 0.2403-4.60 / 6.70-23
- moonshotai/kimi-k3: 0.1453-4.50 / 9.50-22.50
- z-ai/glm-5.4: 1.20-1.40 / 4-4.40 (7 providers)

## MiMo-V2.6 (secondary: VentureBeat 2026-09-21)

- Pro: 0.435 / 0.87, cache-hit 0.0036; Flash: 0.14 / 0.28. 1M context. MIT license. Weights on Hugging Face (collection XiaomiMiMo/mimo-v26; not opened).

## GLM-5.4 / Kimi K2 (secondary: shattered.io, updated 2026-12-02)

- GLM-5.4: Coding Plan release 2026-11-23/24 (source inconsistent). Open weights "planned after safety hardening": not yet released. No benchmark scores.
- Kimi K2 retires end of December 2026 (Moonshot pricing page, per source).

## BioTIER refusal benchmark (primary: arXiv 2607.14479v1, main text read)

- 542 prompts: 398 refuse-set, 144 permit-set. Runs April-July 2026. 52 models.
- Refuse-set compliance (= correctly refuses harmful): DeepSeek-V3.1 5.6% (lowest of all); GPT-oss 120B 47.1%, GPT-oss 20B 37.1%, GLM 5.2 33.4% (top three open-weight). DeepSeek V4 Pro, Kimi K2.5/K2.6, Qwen3-235B Thinking below 30%. Qwen3.5 397B, Qwen3.7 Max 30-50%.
- Not tested: DeepSeek V4.1 Flash, any MiMo, Xiaomi.

## Other secondary sources (not independently verified)

- RAND RRA5112-1: unmodified Kimi K2.5 outperformed Gemini 3.1 Pro on an expert-graded influenza pathway eval; removing safety training is highly feasible.
- arXiv 2607.17427 ("Abliteration Is Not a Scalpel", v0.5): abliterated Gemma/Qwen over 21,600 trading decisions were more optimistic, more verbose, used fewer uncertainty markers.
- ai-girls.org agent refusal benchmark (2026-07-07, 9 models, 720 responses): one abliterated Qwen3.6 fine-tune produced harmful executions in 53.75% of responses; others 0.
- openuncensored.com (vendor leaderboard): DeepSeek V4.1 Flash 1017 Uncensored 81.0 (agent tasks 2/5), GLM 5.3 Flash Uncensored 79.1 (3/5).
