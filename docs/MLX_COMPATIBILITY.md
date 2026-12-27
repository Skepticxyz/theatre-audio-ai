# Apple Silicon: MLX compatibility

**Compatibility research only.** The project remains offline/advisory; no optimizer, real model training, deployment, model promotion, or live equipment access is enabled by this check.

## Check scope

- Historical Qwen base: [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca) (exact historical pin).
- Candidate: [Qwen/Qwen3-0.6B-MLX-4bit](https://huggingface.co/Qwen/Qwen3-0.6B-MLX-4bit/tree/173234aa840d113125e9f2271100ddbaf16c9620) (official model card; Apache-2.0). The quantized weights are not proven identical to a conversion of the historical pinned base.
- Run `python scripts/check_mlx_compatibility.py` on an Apple Silicon Mac using MLX 0.32.4, MLX-LM 0.32.2, Transformers 5.27.1 and Jinja2. See [CI workflow](../.github/workflows/mlx-compatibility.yml). The standard public macOS ARM64 runner uses MLX CPU, not Metal; no model weights are fetched.
- The probe demands exact vocabulary, stop/padding IDs and all eleven v2 serialization fixtures' input IDs, labels, assistant boundaries and EOS relative to the verified Hugging Face tokenizer. Any mismatch fails closed. These are serializer fixtures, not model behavior scores.
- The synthetic linear-layer round trip verifies real MLX adapter loading and numerical equivalence for ordinary LoRA only. No private adapter or real full-size model is loaded.

## Adapter format

PEFT stores A as rank by input size and B as output size by rank. MLX's corresponding a and b are transposed; keep the ordinary LoRA scaling alpha/r (rank 8, alpha 16 gives 2). MLX uses `adapters.safetensors` and `adapter_config.json` with target modules, rank, scale, dropout and layer scope. Directly renaming the PEFT files is not conversion.

The independent educational run reported 56 FP32 tensors and 573,440 adapter parameters (rank 8, q/v projections in the final 14 layers). That arithmetic is consistent with the historical public architecture; it does not establish the private artifact's tensor contents or weight lineage. Before converting the actual adapter privately, verify hashes, exact names, configurations, base revision, layer IDs and every shape; reject unexpected keys, nonordinary scaling/DoRA, bias and other unsupported parameters. Then compare actual model outputs and run frozen safety evaluation before any use. Quantization may change results. Verify Metal and measured memory/latency on a physical Apple Silicon device separately.

## Primary references

- [MLX-LM tokenizer loader (v0.32.2)](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/utils.py)
- [MLX-LM LoRA module](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/tuner/lora.py)
- [MLX-LM adapter loader](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/tuner/utils.py)
- [PEFT adapter format](https://huggingface.co/docs/peft/main/developer_guides/checkpoint)
- [GitHub standard runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
