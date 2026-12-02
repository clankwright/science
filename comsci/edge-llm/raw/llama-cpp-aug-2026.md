# llama.cpp, August 2026 speculative-decoding surface
Date checked: 2026-09-21
Release: https://github.com/ggml-org/llama.cpp/releases/tag/v0.3.0 (2026-08-25)
Spec docs: https://github.com/ggml-org/llama.cpp/blob/master/docs/speculative.md

v0.3.0 (2026-08-25), items that touch this wiki:

- GLM-4.5-Air MTP support (PR #26534).
- DeepSeek 4 tensor-split via `-sm tensor` (PR #26490) and a multi-sequence rollback fix (PR #26756).
- draft-mtp fix when embeddings are involved (PR #27400).
- mamba2: flatten in/out projections so decode dispatches GEMM instead of GEMV (PR #27513).

`docs/speculative.md` on master, read 2026-09-21, lists model-backed types: `draft-simple`, `draft-eagle3`, `draft-dflash`, `draft-dspark`, `draft-mtp`. N-gram types sit beside them and can be combined. `draft-mtp` is the current name; older `--spec-type mtp` is not in this doc.

No laptop tok/s numbers in the release notes. DSpark's accepted-length results are in raw/dspark.md, measured outside llama.cpp.
