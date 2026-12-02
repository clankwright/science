# FrogNano: Training a 4B Coding Agent via Online Task Synthesis
Authors: Minseon Kim, Zhengyan Shi, Emiliano Penaloza, Christopher Cui, Roger Creus Castanyer, Maryam Hashemzadeh, Isadora White, Jonathan Light, Jeonghye Kim, Matheus Pereira, Darya Moldavskaya, Chinmay Singh, Fabio Vera, Baolin Peng, Xingdi Yuan, Marc-Alexandre Côté, Alessandro Sordoni
Date: submitted 2026-09-07 (arXiv:2609.07925)
URL: https://arxiv.org/abs/2609.07925

- Base: Qwen3.5-4B. Post-training is RL only, on about 1,500 synthetic SWE environments. No teacher-trajectory distillation. The report does not announce a public checkpoint.
- Harness (Leaf): five typed tools (read, write, edit, glob, bash), Claude Code-like schemas, short system prompt. A response with no tool call ends the episode. Training and eval use the same harness. Loss covers reasoning, answer text, and tool calls; prompts and tool outputs are masked.
- Harness ablation, same base, other settings fixed: R2E-Gym / SWE-Agent 8.3% SWE-bench Verified, and about 96% of trajectories hit the turn limit. Leaf: 37.2%. MiniMax-M2.5 is 66.5% on both harnesses.
- TaskPilot: online synthesis. Candidate tasks are rolled out on the current 4B policy and rewritten toward the learnability frontier (not always-fail, not already-saturated). Five iterations, about 300 new synthetic tasks each, then a 200-update DPPO climb. Async rollouts, log-length penalty on successful trajectories only, zero-variance groups dropped on raw reward.
- Eval protocol for the headline numbers: Leaf, 150 steps, 131k context, temperature 0.6, repetition penalty 1.0, mean of 3 seeds. SWE-bench Verified is the validation set (Python, same language as training). Pro, Terminal-Bench 2.0, and PatchEval-Verified are held out.
- Scores: SWE-bench Verified 61.5%, SWE-bench Pro 37.6%, Terminal-Bench 2.0 31.1%, PatchEval-Verified 23.2%.
- Climb on Verified: 43.0% then 49.1, 53.1, 56.9, 59.1, 61.5. About 300 real SWE-ReBench tasks filtered by the same learnability rule reach 48.0% (one iteration).
- Pass@k gap vs the base stays roughly flat as k grows, which the authors read as a capability shift rather than pass@k collapsed into pass@1. A separate consolidation SFT (not the named FrogNano checkpoint) reaches 62.3% Verified.
- Transfer to mini-SWE-agent (one bash tool, unseen at training): base 43.8% to FrogNano 56.4% Verified, same 131k / 150-turn budget. Turn-cap rate 31.6% to 9.8%.
- Compaction: the 4B model summarizes its own history. A 64k window with compaction matches the 131k no-compaction resolve rate. Gains are largest at 16k and 32k. The paper's Figure 9 is the source; exact per-budget rates are in the figure, not the prose.
- Reward-hacking audit: confirmed attempts at or below 3.0% across the climb; authors report 0% effective hacks after scaffold and infrastructure filters.
- Compute (Appendix B table): 2 training GPUs (context parallel 2), 6 rollout GPUs, up to 256 concurrent trajectories. Not a laptop run.
- Limits stated by the authors: no vision post-training despite the base being multimodal; no general-assistant or formal-verification eval; how far iteration 6+ goes is open.
