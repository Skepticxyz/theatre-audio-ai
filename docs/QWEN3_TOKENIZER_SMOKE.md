# Pinned Qwen3 tokenizer-only v2 smoke test

This is an offline-format readiness check, not training, model inference or a
measure of model safety. It never uses historical holdouts, private candidate
rows, production files, a paid API or a connected console. Eleven newly
invented generic fixtures exercise all nine v2 action categories, including
fader, EQ and cue annotations. The fixed expected decisions come from the v2
application gate and are not predictions from Qwen.

The official pinned Qwen/Qwen3-0.6B tokenizer uses an assistant generation
prefix with an empty thinking block when thinking is disabled. Its completed
assistant message includes the stop marker and trailing newline. The smoke
test renders *both* with the actual tokenizer and requires an exact text and
token prefix. It uses ordinary assistant JSON content, without legacy tool
schemas or tool-call wrapper. It checks exact JSON decode, schema and stop
token, prompt masking, left/right padding masking and fail-closed length
bounds. The trailing newline after the stop is not a training target. It
rejects truncation rather than silently losing the answer or stop marker.

The script uses the immutable original checkpoint revision recorded in the
Acer manifest; it downloads only a small allowlisted set of public tokenizer
and configuration assets into a temporary cache, never model weights or
custom code. AutoTokenizer loads locally with trust_remote_code=False and the
immutable revision. It prints asset sizes and hashes and package versions.

Run on a machine with Internet access and Python 3.12:

```
python -m venv .venv-tokenizer
# Activate the venv for your OS, then:
python -m pip install --only-binary=:all: -r requirements-tokenizer-smoke.txt
python scripts/check_qwen3_tokenizer.py
```

The GitHub Actions workflow uses a standard public-repository Ubuntu runner,
a ten-minute timeout, an isolated venv and no persistent cache or uploaded
artifacts. It skips private repositories. Standard public repo runners are
free according to [GitHub billing docs](https://docs.github.com/en/billing/concepts/product-billing/github-actions).
The primary tokenizer package versions are pinned; resolved transitive
dependencies are logged for reproducibility but not yet hash-locked.

This test does **not** use a TRL data collator or trainer, verify the original
legacy tool-call serialization, establish semantic generalization, approve
training data or establish readiness to train. A future dedicated v2 dataset
loader must independently enforce approval, rights, grouped splits and
untouched holdouts. A future training pipeline must use the same confirmed
template/stop rule and verify its actual labels and truncation settings
against these checks before launching any run.

Official source: [pinned Qwen tokenizer configuration](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/tokenizer_config.json).
