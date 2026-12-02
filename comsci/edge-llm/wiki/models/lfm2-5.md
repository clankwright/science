# LFM2.5 (Liquid Foundation Models v2.5)

> **Summary:** Liquid AI's 2026 successor to [LFM2](lfm2.md). Three edge releases: LFM2.5-8B-A1B (2026-05-28), an 8B-total / ~1.5B-active on-device MoE with 128K context and BFCL v3 64.79; LFM2.5-230M (2026-06-25), a 230M CPU agent base under 400 MB at 4-bit; and LFM2.5-2.6B (2026-08-04), a dense 2.69B hybrid trained inside real agent harnesses, vendor LiveCodeBench v6 59.41 and BFCL v4 56.88, under 2.5 GB on laptop CPUs.

**Sources:** [raw/lfm2-5.md](../../raw/lfm2-5.md), [raw/lfm2.md](../../raw/lfm2.md), [raw/lfm2-5-2-6b.md](../../raw/lfm2-5-2-6b.md)

---

## LFM2.5-8B-A1B (2026-05-28)

Architecture continues the LFM2 hybrid lineage (gated short convolutions + GQA) with MoE routing: 8B total, ~1B-1.5B active per token. Versus LFM2-8B-A1B: context 32K to 128K, vocabulary 65,536 to 128,000, pretraining 12T to 38T tokens. Post-training adds targeted preference optimization against reasoning "doom loops" and RL with knowledge-aware (avg@k) hallucination rewards. Emits explicit chain-of-thought before answers.

Agentic numbers (Liquid-published, 2026-05-28, unquantized, harness unknown):

| Benchmark | Score | Context |
|---|---|---|
| BFCL v3 | 64.79 | above [Nemotron-3-Nano-4B](nemotron-3-nano.md)'s 61.1, below [Mellum2](mellum2.md)'s 66.3 |
| BFCL v4 | 49.73 | |
| Tau^2 Telecom | 88.07 | up from 13.60 for LFM2-8B-A1B |
| IFEval | 91.84 | |
| MATH500 | 88.76 | |

No SWE-bench or LiveCodeBench numbers published; the family is tuned for tool use and structured output, not repository-scale coding.

## LFM2.5-230M (2026-06-25)

230M parameters, 32K context, 19T tokens. 4-bit footprint: 293 MB on Raspberry Pi 5 (42 tok/s decode), 375 MB on Galaxy S25 Ultra (213 tok/s decode). BFCL v3 43.26 at 230M supports the [350M-SFT thesis](../training/slm-agentic-tool-calling.md): narrow agentic competence is trainable at sub-1B scale. Ships base + post-trained checkpoints for fine-tuning.

## LFM2.5-2.6B (2026-08-04)

Dense, not MoE. 2.69B parameters, 30 layers (22 double-gated short convolutions + 8 GQA), 131,072 context, vocab 128,000, ~34T pretrain tokens. License is LFM Open License v1.0.

Post-training is the part that matters for agents: a large SFT mix, per-domain specialist teachers, on-policy distillation from those teachers, then GRPO inside unmodified harnesses (Hermes Agent, OpenClaw, and others). Liquid's own summary: it leads the comparison set on instruction following and most tool use, and coding is where [Gemma 4](gemma-4.md) E4B and [Qwen3.5](qwen3-5.md) stay ahead.

Vendor table (vLLM; LiveCodeBench and most "other" evals at temperature 0.6, max 32,768 output tokens; BFCL v4 at temperature 0.001):

| Benchmark | LFM2.5-2.6B | Gemma 4 E4B | Qwen3.5-4B | Qwen3.5-9B |
|---|---|---|---|---|
| LiveCodeBench v6 | 59.41 | 63.77 | 60.85 | 69.86 |
| BFCL v4 | 56.88 | 46.39 | 50.56 | 60.13 |
| IFBench | 59.17 | 39.24 | 48.40 | 56.47 |
| ToolSandbox | 77.83 | 65.00 | 75.55 | 76.44 |

Two disagreements with the Qwen card, same checkpoint: Liquid labels Qwen3.5-4B as 4.7B (Qwen says 4B) and scores its LiveCodeBench v6 at 60.85 (Qwen card: 55.8). BFCL v4 is close (50.56 vs 50.3). Keep both LiveCodeBench numbers with the protocol attached. The 2.6B's BFCL v4 56.88 is above this family's own 8B-A1B BFCL v4 of 49.73; those are the same benchmark version.

CPU decode, vendor, precision not stated: 220 tok/s on an Apple M5 Max and 113 tok/s on a Ryzen AI Max+ 395, under 2.5 GB. Phone class: 30 tok/s. The H100 throughput number in the blog is BF16 and is not a laptop figure. No SWE-bench number.

## Relevance to 4 GB VRAM target

- 8B-A1B: under 6 GB quantized on laptops per Liquid; borderline for pure-VRAM residence at 4 GB but the conv+GQA hybrid keeps KV cache small and the 1.5B active path runs well split across CPU/GPU ([llama.cpp -ngl](../runtimes/llama-cpp.md), [KTransformers](../runtimes/ktransformers.md)). CPU-only decode at 146-253 tok/s on high-end laptop silicon makes it the first MoE where skipping the GPU entirely is plausible.
- 2.6B: the dense model that fits with room left. Vendor memory is under 2.5 GB on CPU (precision unstated), so a Q4 GPU resident copy is inside 4 GB on weights alone. Coding is the published weak side; tool use is the published strong side. Pair with [FrogNano](../training/frognano.md) if the job is repository repair, and with this checkpoint if the job is tool-calling on a CPU.
- 230M: irrelevant as a primary coder; strong candidate as a draft model for [speculative decoding](../analysis/spec-decoding-at-4gb.md) or as a fine-tuned tool-call formatter in front of a larger coder.
- Caveat per [SLMQuant](../techniques/slmquant.md): all numbers above are unquantized; verify tool-call conformance at Q4 before adopting.

## See Also

- [LFM2](lfm2.md)
- [Nemotron-3-Nano-4B](nemotron-3-nano.md)
- [Mellum2](mellum2.md)
- [Gemma 4](gemma-4.md)
- [Qwen3.5-4B](qwen3-5.md)
- [MoE active-parameter architectures](../architectures/moe-active-param.md)
- [BFCL](../benchmarks/bfcl.md)
