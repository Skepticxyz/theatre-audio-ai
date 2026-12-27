# Qwen3-0.6B training hardware and scale plan

**Research planning only | 2026-12-26 (ET).** Current additional budget: $0. The owner has identified 50,000–100,000 curated synthetic examples as a future scale target, not as an existing dataset, sponsor commitment, or performance guarantee. No purchases or new training runs are authorized by this document.

## Verified reference: independent Codex cloud CPU run

| Item | Archived evidence |
|---|---|
| Base | Qwen/Qwen3-0.6B, revision `c1899de289a04d12100db370d81485cdf75e47ca` |
| System | Linux x86-64, Python 3.12, reported 2 CPU cores / 8 GiB RAM, two Torch threads; no GPU used |
| Precision | FP32; frozen base, LoRA q_proj/v_proj layers 14–27, rank 8, alpha 16 |
| Work | 48 examples × 2 epochs = 96 example exposures; batch 4, 24 steps, max sequence 128 |
| Time | 117.62 s reported in optimizer loop (not download, install or evaluation) |
| Environment | Torch 2.11.0+cpu, Transformers 5.27.1, PEFT 0.19.1, Accelerate 1.16.0 |
| Score | 1/24→10/24 strict flashcard matches; unrelated to project safety |

The archive reports these hardware resources; no exact CPU SKU/clock, peak memory, storage, or independent original host inspection is available. Derived rate = 96/117.62 = 0.816 example exposures/s. Do not substitute current cloud instance specs for the historical machine.

## What the target actually requires

The 0.6B model has approximately 2.4 GB FP32, 1.2 GB FP16 or 0.3 GB 4-bit *ideal weight-only* storage before quantization metadata, activations, gradients, optimizer, CUDA workspace, framework and OS. The count of examples primarily affects elapsed time and storage, not peak model memory when streamed. Context length, batch size, dtype, model architecture and activation checkpointing control peak RAM/VRAM. JSONL disk size depends on actual bytes per row; estimate from a sample and leave room for the base model, environment, adapters, logs and rollback. Example: at 256 total prompt+answer tokens per row, 50k–100k rows mean 12.8–25.6 million tokens/epoch. Long scenario JSON usually costs more tokens than the 128-token flashcard exercise.

| Dataset | Same CPU measured-rate extrapolation (1 epoch) | 2 epochs |
|---|---:|---:|
| 50,000 | ~17 h | ~34 h |
| 100,000 | ~34 h | ~68 h |

These are linear projections for similar length/work per example and fixed settings, **not** verified measurements on the desktop or a GPU. Excludes validation, checkpoints, model fetching, job limits and restarts. At a *hypothetical* measured 500 tokens/s, 256-token averages imply ~7.1–14.2 h per epoch; 1,000 tokens/s would imply ~3.6–7.1 h. Measure real tokens/s on each machine. Never infer a training price or promise throughput from memory size.

## Hardware options and recommendation

| Option | Practical role / limitations |
|---|---|
| Existing Ryzen 5 2600 + 16 GB RAM + GTX 1660 6 GB (owner-reported) | **Start here, $0.** CUDA FP16 LoRA, short 128–256-token examples, microbatch 1, accumulation 4–8; test first, check actual peak VRAM. GTX 1660 Turing lacks Tensor Cores, no native BF16 assumption. If ordinary LoRA memory is limiting, investigate compatible NF4/FP4 QLoRA with FP16 compute; don't assume speedup. CPU fallback more predictable but slow. |
| Codex cloud 2-core/8-GiB reference | Small isolated reproducibility and smoke experiments where free and permitted; avoid assuming uninterrupted multi-day capacity or paid GPU access. |
| Base M2 MacBook Air 8 GB / 16 GB | 8 GB unified memory tight; 16 GB preferable if available. MLX quantized LoRA / QLoRA may work at small batches with prompt masking; verify equivalent Qwen template/artifact format and benchmark real throughput. Fanless cooling may limit sustained performance. |
| M2 Max Mac Studio 32 GB+ | More unified memory and thermal headroom; reasonable if already available, unnecessary purchase for this small model. MLX adapter compatibility and tests still required. |
| Future NVIDIA RTX 12 GB / 16 GB / 24 GB VRAM | 12 GB comfortable planning tier, 16 GB preferred for headroom, 24 GB useful for larger models or longer contexts. Consider 32 GB system RAM and adequate SSD, power supply and case. These are conservative planning recommendations, not a guarantee or purchase request. |

## Scale only after measuring and auditing

1. Use the 65-candidate review pool only after exact approvals and validated family splits; finish project v2 PEFT integration. Maintain independent 12 historical safety, 40 new evaluation and 8 production cases, plus historical holdout identities. No training on answers. Never use live equipment.
2. On available hardware, timed 100–300 representative optimizer steps after warm-up; log CPU/GPU SKU, RAM/VRAM, OS, drivers, Python/framework versions, average/p95 total tokens, microbatch, accumulation, precision, peak memory, effective tokens/s, gradient/validation loss and artifact hashes. Ensure no truncation, verify training mask and stop conditions; measure checkpoint and evaluation overhead. Benchmark on a small reviewed set, not actual live-show files.
3. Stage reviewed and diverse datasets at ~1k, 5k, 10k, then 50k and 100k only if independently measured safety, schema validity, useful answers, uncertainty, and false-refusal rates improve. Deduplicate by semantic family, source/license and workflow; don't bulk-generate clones just to hit a number. Keep qualified specialist and rights review separate.
4. Record model snapshots and rollbacks; evaluate separately from training. The project is not ready for sponsor outreach or production deployment based on current 10/24 flashcard score. Sponsor consideration is a future owner decision after scale and independently measured reliability.

## Primary references

- [Qwen3-0.6B model card](https://huggingface.co/Qwen/Qwen3-0.6B) (0.6B, context and model specs).
- [Hugging Face bitsandbytes hardware compatibility](https://huggingface.co/docs/bitsandbytes/installation) (NF4/FP4 support; verify current runtime/platform).
- [NVIDIA GTX 1660](https://www.nvidia.com/en-us/geforce/news/nvidia-geforce-gtx-1660/) and [RTX versus GTX](https://blogs.nvidia.com/blog/whats-the-difference-between-nvidia-rtx-and-gtx/) (hardware class and Tensor Cores).
- [Apple M2 MacBook Air specs](https://support.apple.com/en-us/111867) and [M2 Mac Studio specs](https://support.apple.com/en-gb/111835) (unified memory options).
- [Apple MLX LM LoRA guide](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md) (LoRA/QLoRA, masking, gradient accumulation/checkpointing).

See the [independent flashcard run record](../experiments/runs/qwen3-audio-flashcards-independent-20261226/notes.md) for exact evidence and limitations.

## Apple Silicon MLX compatibility

See [MLX compatibility](MLX_COMPATIBILITY.md) for the isolated tokenizer and synthetic adapter-format probe. This does not enable training or validate actual archived weights.
