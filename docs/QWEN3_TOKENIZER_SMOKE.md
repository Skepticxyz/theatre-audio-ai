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

All three v2 checks download the same five public tokenizer and configuration
files to a temporary cache at an immutable revision. They check the allowlist
and [SHA-256 manifest](../scripts/qwen3-tokenizer.sha256) before loading the
local snapshot with `trust_remote_code=False`. This excludes weights and
custom code. The smoke test prints asset sizes, digests and package versions.
The digests match the [earlier tokenizer job](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52015696655)
and a separate download at the pinned revision.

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

The [v2 loader](TRAINING_V2_PIPELINE.md) checks the dry-run review fields,
grouped splits and holdout identities. The [Trainer dry run](TRAINER_V2_INTEGRATION.md)
uses a separate hash-locked CPU environment and checks the actual collator.
These checks do not verify legacy tool-call serialization, authorize training,
establish data rights or measure model generalization.

Official source: [pinned Qwen tokenizer configuration](https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/tokenizer_config.json).
