# Paritok-4B: Intent-Conditioned Context Compression for Coding Agents
Authors: Jiayu Shi, Luzhuo Chen (Paritok) | Date: 2026-08-25
URL: https://arxiv.org/abs/2608.24188
License: Apache-2.0 (abstract: weights, data, and eval scripts)

- LoRA on Qwen/Qwen3-4B-Instruct-2507. Rank 32, alpha 64, dropout 0, seven attention and MLP projections. Adapter 264 MB. Training is bf16 SFT, not QLoRA, via Unsloth.
- Job: compress coding-agent context. Extractive (select spans, do not paraphrase). Intent-conditioned (told the current task). Closed marker vocabulary for deletions.
- Data: 67,074 OpenHands trajectories from SWE-Gym and SWE-rebench, distilled from a gpt-4.1-mini teacher into 40,606 validated examples. SWE-bench Lite held out of training.
- Copy audit on all 300 SWE-bench Lite outputs: 96.2% of emitted identifiers, paths, and numbers already appear in the input (212,506 identifier-like tokens). 92.2% of lines are byte-identical to an input span.
- End-to-end harness is single-shot, not an agent loop. Oracle file context, compressed per segment, one user message, claude-sonnet-4-5 at temperature 0 with no tools, official SWE-bench Docker scorer. Quality retained is resolved/300 divided by the uncompressed arm's resolved/300.
- SWE-bench Lite, all 300: raw-source compression rate 25.7% of tokens, quality retained 86.5%. Line-numbered (cat -n) input: 27.8% and 89.3%. gpt-4.1-mini compressor 50.2% / 85.6%. gpt-5 compressor 61.9% / 93.6%.
- Line-numbered paired test: 30 instances solved only uncompressed, 17 only compressed, exact McNemar p=0.079. Authors say a 95% interval on the quality-retained ratio spans roughly +/-20-30% of the reported value.
- Apply failures are 3x more common on the compressed arm. Authors refuse the "successful evals only" denominator (that would print 92.8% instead of 89.3%).
- Deployment target stated in the paper: one 24 GB GPU at 16k context. A 7B backbone was rejected because it does not fit that envelope with KV cache. This is not a 4 GB measurement.
- Authors: the result is a floor on single-shot comprehension, not a multi-turn agent saving.
