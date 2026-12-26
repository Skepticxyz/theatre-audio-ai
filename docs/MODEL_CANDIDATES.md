# Provisional Model Candidate Matrix

**Research shortlist only. No model is selected or approved.** The earlier Acer run was reported as Qwen3-0.6B; its exact checkpoint/revision and run details remain unverified. These candidates are not claims about that run.

| Candidate | Approx. parameters | Intended role | Low-budget hardware hypothesis | License gate |
|---|---:|---|---|---|
| Qwen3-0.6B (`Qwen/Qwen3-0.6B`) | 0.6B | Previously reported Acer model; candidate for a reproducible native tool-call SFT experiment, not confirmation of the recovered run | CPU inference is a possible smoke-test target; LoRA feasibility depends on actual RAM/VRAM and runtime | Apache-2.0 verified for this exact public checkpoint; pin revision `c1899de289a04d12100db370d81485cdf75e47ca` |
| Qwen2.5-0.5B-Instruct | 0.5B | Small text assistant and structured tool routing | CPU quantized inference is a plausible first test; LoRA depends on actual RAM/VRAM | Verify exact checkpoint license and model-card restrictions |
| SmolLM2-360M-Instruct | 360M | Very small text baseline | CPU-first inference candidate; expect capability limits | Verify exact checkpoint license and model-card restrictions |
| TinyLlama-1.1B-Chat-v1.0 | 1.1B | Small chat comparison | Quantized CPU inference may be possible; training likely more constrained | Verify exact checkpoint license and model-card restrictions |
| Llama-3.2-1B-Instruct | 1B | Compact instruction-following comparison | Quantized local inference candidate; training depends on hardware | Review Meta Llama license and acceptable-use terms explicitly |

## Required registry fields

Record exact upstream ID and immutable revision, retrieval date, parameter count, architecture, tokenizer, context window, chat/tool format, license text and model-card restrictions, runtime/version, quantization, OS, CPU/GPU, RAM/VRAM, load time, tokens/sec, peak memory, intended task, safety/rejection results, benchmark artifacts, and decision status.

License status for Qwen3-0.6B is verified from the official Hugging Face model metadata, which declares Apache-2.0; the other rows remain **unverified** until their exact checkpoints and revisions are reviewed. The pinned Qwen3 revision is a current upstream candidate reference, not evidence of the exact Acer run revision. Parameter counts are approximate family identifiers, not a substitute for inspecting the selected model config.

## Experiment order

1. Recover the Acer run before trying to identify or reproduce it by guesswork.
2. Verify candidate license and model-card restrictions.
3. Run a CPU-only inference smoke test before considering accelerator use.
4. Compare held-out tool-call correctness and refusal/clarification behavior.
5. Only then consider a small LoRA run. Preserve every checkpoint and log; never overwrite prior outputs.
