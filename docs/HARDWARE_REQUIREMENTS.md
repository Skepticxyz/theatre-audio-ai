# Hardware requirements and recommended configurations

These are **planning targets, not certified minimum specifications**. The current deterministic toolkit does not need a dedicated GPU or a downloaded LLM. The AI model and optimizer are still experimental; verify performance on the exact machine and runtime before relying on these estimates.

| Workload | Entry-level planning target | Recommended for sustained work |
|---|---|---|
| Local toolkit, API, and small WAV analysis | 64-bit CPU, 2–4 cores, 8 GB RAM/unified memory, 10 GB free SSD; CPU only | 4–8 cores, 16 GB memory, 20 GB free SSD; more for large audio inputs and Docker |
| Development, automated tests, local reference library | 4-core CPU, 8 GB memory, 20 GB free SSD | 6–8 cores, 16 GB memory, 50 GB free SSD |
| Experimental Qwen3-0.6B quantized inference | 8 GB system/unified memory, CPU or supported accelerator | 16 GB memory; 4–6 GB discrete VRAM if GPU-equipped |
| Experimental 1.7B–4B quantized model comparison | 16 GB system/unified memory; CPU or supported GPU with 6–8 GB VRAM | 24–32 GB system/unified memory or 12 GB discrete VRAM; measure context and peak memory |
| Small Qwen3-0.6B LoRA experiments | 8 GB CPU RAM for tiny reference runs; 16 GB system/unified memory or 6 GB supported VRAM for practical trials | 32 GB system RAM + 12–16 GB GPU VRAM, or 24–32 GB Apple unified memory; 50 GB free SSD |
| Future larger-model or 50k–100k-example training | No certified minimum; validate a smaller run first | 32–64 GB system RAM, 16–24 GB supported VRAM or 32 GB+ Apple unified memory, 100 GB+ free SSD |

System RAM and discrete GPU VRAM are separate pools; on Apple Silicon the CPU and GPU share unified memory with the OS. Free SSD figures are working-space suggestions, not measured installation sizes. Dataset count mainly drives elapsed time and storage; batch size, total sequence length, model size, precision and activations drive peak memory. Two independent machines do not automatically pool RAM/VRAM for training.

## Platform compatibility and examples

| Platform | CPU / GPU configuration | Practical fit |
|---|---|---|
| **Apple Silicon (ARM64)** | M1/M2/M3/M4 or newer; 8 GB base, 16 GB preferred for development; 24–32 GB+ for sustained experimental fine-tuning | Native macOS Python. CPU toolkit; MLX/MLX-LM or PyTorch Metal (MPS) for research. An M2 Air is portable and fanless; an M2 mini is better suited to sustained work. Verify adapter and tokenizer compatibility before using MLX. |
| **Intel x86-64** | Intel Core i5/i7 or Core Ultra class, 4–8+ cores, 16–32 GB RAM | Windows/Linux CPU toolkit; older Intel Macs only where supported macOS and Python dependencies remain available. Intel integrated graphics are not assumed to accelerate training. A supported Intel Arc GPU can use PyTorch XPU after runtime validation. |
| **AMD x86-64** | Ryzen 5/7 or comparable processor, 6–8+ cores, 16–32 GB RAM | Windows/Linux CPU toolkit. Can pair with NVIDIA CUDA GPUs or supported Radeon/ROCm GPUs. CPU vendor does not determine the GPU backend. |
| **NVIDIA discrete GPUs** | Existing GTX 1660 6 GB for small trials; RTX 3060 **12 GB** or RTX 5060 Ti **16 GB** variants for headroom; 24 GB for larger experiments | CUDA is the preferred first discrete-GPU research path on Windows/Linux. Verify driver, exact PyTorch wheel and quantization support. GTX 1660 lacks Tensor Cores; do not assume native BF16. |
| **AMD Radeon GPUs** | Supported 12–16 GB+ discrete GPU or supported Ryzen APU | ROCm/PyTorch compatibility depends on exact GPU, OS, ROCm and framework version. Windows support is not equivalent to the complete Linux stack; treat it as experimental until tested. |
| **Intel Arc GPUs** | Supported discrete Arc with 8–16 GB VRAM | PyTorch XPU is a research alternative, not a validated project backend; check exact device, OS, drivers, framework and quantizer. |

**Measured reference:** An independent Qwen3-0.6B CPU LoRA experiment used Linux x86-64 with two CPU cores, 8 GiB RAM and no GPU (96 example exposures in 117.62 seconds, 128-token maximum). This is not a throughput guarantee for theatre data or a verified minimum for this app. The v2 project training path still requires approved data, optimizer validation, and independent evaluation.

Start with hardware already available. For any prospective training machine, measure peak RAM/VRAM, tokens per second, thermals and storage using representative approved synthetic examples before scaling. Record the exact CPU/GPU, operating system, drivers, runtime versions, model revision and precision. See the [hardware and scale plan](TRAINING_HARDWARE_AND_SCALE.md) for the full experiment design.

Platform references (vendor documentation): [Apple M2 mini](https://support.apple.com/en-us/111837), [M2 Air](https://support.apple.com/en-us/111867), [MLX LoRA](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md), [PyTorch CPU/CUDA](https://pytorch.org/get-started/locally/), [Metal MPS](https://docs.pytorch.org/docs/stable/notes/mps.html), [Intel XPU](https://docs.pytorch.org/docs/stable/notes/get_start_xpu.html), [AMD ROCm compatibility](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/), [NVIDIA RTX 3060](https://www.nvidia.com/en-us/geforce/graphics-cards/30-series/rtx-3060-3060ti/), [RTX 5060 Ti](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5060-family/), and [bitsandbytes compatibility](https://huggingface.co/docs/bitsandbytes/installation).
