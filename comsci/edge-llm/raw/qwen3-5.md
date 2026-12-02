# Qwen3.5 small models (0.8B / 2B / 4B / 9B)
Authors: Qwen Team | Date: 2026-03-02 (small sizes); family opened 2026-02-16
URL: https://huggingface.co/Qwen/Qwen3.5-4B
Blog: https://qwen.ai/blog?id=qwen3.5
Release note: https://github.com/QwenLM/Qwen3.5 (2026-03-02: 9B, 4B, 2B, 0.8B)

This extract is the 4B model card. 2B and 0.8B scores are not on that card.

- Type: causal LM with a vision encoder. 4B parameters (Qwen card). Liquid's later comparison table labels the same checkpoint 4.7B; see raw/lfm2-5-2-6b.md.
- Layout: 32 layers, hidden 2560. Pattern 8 x (3 x (Gated DeltaNet to FFN) then 1 x (Gated Attention to FFN)). So 24 linear-attention blocks and 8 full attention blocks.
- Gated attention: 16 Q heads, 4 KV heads, head dim 256. DeltaNet: 32 V heads, 16 QK heads, head dim 128.
- Context: 262,144 native, extensible to 1,010,000. Card warns that thinking quality wants at least 128K and that a shorter window is an OOM workaround.
- MTP: "trained with multi-steps." SGLang example uses NEXTN speculative decoding (3 steps, 4 draft tokens).
- Open weights at Qwen/Qwen3.5-4B. License text is not in the README body extracted here.

Language scores on the 4B card (rightmost column). Protocol details are not on the card.

- LiveCodeBench v6: 55.8 (9B sibling 65.6)
- BFCL-V4: 50.3 (9B 66.1)
- TAU2-Bench: 79.9 (9B 79.1). Airline domain uses the Claude Opus 4.5 system-card fixes.
- GPQA Diamond: 76.2
- MMLU-Pro: 79.1
- IFEval: 89.8

No SWE-bench number on the card. The later FrogNano report measures the same base under a coding harness; see raw/frognano.md.
