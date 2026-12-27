#!/usr/bin/env python3
"""MLX CPU compatibility probe: public tokenizer assets and invented tensors only."""
from __future__ import annotations

import importlib.metadata
import json
import platform
import tempfile
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from huggingface_hub import snapshot_download
from mlx_lm.utils import load_tokenizer
from mlx_lm.tuner.utils import load_adapters
from transformers import AutoTokenizer

from check_qwen3_tokenizer import (
    ALLOWED_FILES, CASES, MODEL_ID, REVISION, completion_example, require, verify_padding,
)

MLX_MODEL = "Qwen/Qwen3-0.6B-MLX-4bit"
MLX_REVISION = "173234aa840d113125e9f2271100ddbaf16c9620"  # pragma: allowlist secret (public model revision)


def public_assets(repo, pin, cache):
    path = Path(snapshot_download(repo_id=repo, revision=pin, repo_type="model",
                                  cache_dir=cache, token=False, max_workers=2,
                                  allow_patterns=sorted(ALLOWED_FILES)))
    require(path.name == pin, "snapshot revision differs")
    names = {p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    require({"config.json", "tokenizer.json", "tokenizer_config.json"} <= names <= ALLOWED_FILES,
            "missing or unexpected assets")
    return path


def test_tokenizers(cache):
    base = public_assets(MODEL_ID, REVISION, cache)
    candidate = public_assets(MLX_MODEL, MLX_REVISION, cache)
    params = {"local_files_only": True, "trust_remote_code": False}
    reference = AutoTokenizer.from_pretrained(base, token=False, **params)
    expected = [completion_example(reference, *case) for case in CASES]
    verify_padding(reference, expected)
    config = json.loads((base / "config.json").read_text())
    alternative = json.loads((candidate / "config.json").read_text())
    for key in ("model_type", "hidden_size", "head_dim", "num_attention_heads",
                "num_key_value_heads", "num_hidden_layers", "vocab_size"):
        require(config[key] == alternative[key], f"architectural metadata differs: {key}")
    # Archived education adapter metadata, not its private tensor contents.
    rank, layers = 8, 14
    hidden, head = config["hidden_size"], config["head_dim"]
    q, v = head * config["num_attention_heads"], head * config["num_key_value_heads"]
    require(config["num_hidden_layers"] == 28 and 4 * layers == 56, "layer count differs")
    require(layers * rank * (2 * hidden + q + v) == 573440, "public shape arithmetic differs")
    for name, path in (("historical base", base), ("official MLX candidate", candidate)):
        tokenizer = load_tokenizer(path, tokenizer_config_extra=params)
        require(tokenizer.get_vocab() == reference.get_vocab(), f"{name}: vocabulary differs")
        require(tokenizer.eos_token_id == reference.eos_token_id and
                tokenizer.pad_token_id == reference.pad_token_id, f"{name}: special IDs differ")
        require(reference.eos_token_id in tokenizer.eos_token_ids, f"{name}: wrapper stop differs")
        actual = [completion_example(tokenizer, *case) for case in CASES]
        require(actual == expected, f"{name}: token IDs, assistant boundary or labels differ")
        print("PASS", name, len(actual), "exact template, IDs, masks and EOS fixtures")
    print("PASS archived educational adapter parameter-count arithmetic (not artifact proof)")


class Attention(nn.Module):
    def __init__(self):
        super().__init__()
        self.q_proj = nn.Linear(12, 16, bias=False)
        self.v_proj = nn.Linear(12, 8, bias=False)


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.self_attn = Attention()


class Inner(nn.Module):
    def __init__(self):
        super().__init__()
        self.layers = [Block(), Block()]


class Tiny(nn.Module):
    def __init__(self):
        super().__init__()
        self.model = Inner()

    @property
    def layers(self):
        return self.model.layers


def test_adapter(folder):
    rng = np.random.default_rng(20261227)
    model = Tiny()
    rank, alpha = 8, 16
    scale = alpha / rank
    x = rng.normal(size=(3, 12)).astype(np.float32) * 0.1
    native_weights, expected = {}, {}
    for i, layer in enumerate(model.layers):
        for name, output_size in (("q_proj", 16), ("v_proj", 8)):
            w = rng.normal(size=(output_size, 12)).astype(np.float32) * 0.1
            a = rng.normal(size=(rank, 12)).astype(np.float32) * 0.1
            b = rng.normal(size=(output_size, rank)).astype(np.float32) * 0.1
            getattr(layer.self_attn, name).weight = mx.array(w)
            prefix = f"model.layers.{i}.self_attn.{name}"
            native_weights[prefix + ".lora_a"] = mx.array(np.ascontiguousarray(a.T))
            native_weights[prefix + ".lora_b"] = mx.array(np.ascontiguousarray(b.T))
            expected[i, name] = x @ w.T + scale * ((x @ a.T) @ b.T)
    (folder / "adapter_config.json").write_text(json.dumps({
        "fine_tune_type": "lora", "num_layers": 2,
        "lora_parameters": {"rank": rank, "scale": scale, "dropout": 0.0,
                            "keys": ["self_attn.q_proj", "self_attn.v_proj"]},
    }))
    mx.save_safetensors(str(folder / "adapters.safetensors"), native_weights)
    model = load_adapters(model, str(folder))
    model.eval()
    for (i, name), target in expected.items():
        module = getattr(model.layers[i].self_attn, name)
        prefix = f"model.layers.{i}.self_attn.{name}"
        for suffix in ("lora_a", "lora_b"):
            np.testing.assert_array_equal(np.array(getattr(module, suffix)),
                                          np.array(native_weights[prefix + "." + suffix]))
        result = module(mx.array(x))
        mx.eval(result)
        np.testing.assert_allclose(np.array(result), target, rtol=2e-5, atol=2e-6)
    print("PASS ordinary PEFT A/B transpose and alpha/r scaling, 4 invented projections")


def main():
    require(platform.system() == "Darwin" and platform.machine() == "arm64",
            "expected Apple Silicon macOS runner")
    mx.set_default_device(mx.cpu)
    for package in ("mlx", "mlx-lm", "transformers", "tokenizers", "huggingface-hub"):
        print(package, importlib.metadata.version(package))
    with tempfile.TemporaryDirectory(prefix="mlx-smoke-") as tmp:
        folder = Path(tmp)
        test_tokenizers(str(folder / "cache"))
        test_adapter(folder)
    print("PASS tokenizer/adapter-format CPU smoke only; no model weights, training or Metal test")


if __name__ == "__main__":
    main()
