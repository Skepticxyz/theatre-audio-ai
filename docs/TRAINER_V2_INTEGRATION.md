# Qwen3 v2 CPU dry run and training readiness

**Ready for reproducible checks on synthetic fixtures. Training remains blocked.** The baseline is [Qwen/Qwen3-0.6B at c1899de](https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca). This path tests the [offline decision contract](OFFLINE_DECISION_CONTRACT_V2.md). It never downloads pretrained weights, runs inference, updates a model or connects to equipment.

## Reproduce the check

Start in the repository root with **CPython 3.12**. Choose a new, empty environment separate from the development setup. The wheel lock targets Linux x86-64 with glibc 2.28+, Windows x64 and macOS 14+ on Apple Silicon. The scripts need network access to download the five public tokenizer files to a temporary directory. No Hugging Face login is required.

```bash
python -m venv ../theatre-v2-cpu
# Bash or zsh
source ../theatre-v2-cpu/bin/activate
# In Windows PowerShell use ..\theatre-v2-cpu\Scripts\Activate.ps1 instead.
python -m unittest discover -s tests -p 'test_training_v2_pipeline.py' -v
python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r requirements-trainer-dry-run.txt
python -m pip check
python -m pip freeze
python scripts/check_qwen3_tokenizer.py
python scripts/validate_training_v2.py --self-test
python -m unittest discover -s tests -p 'test_trainer_v2_integration.py' -v
python scripts/train_lora_v2.py --self-test
```

Run only the data tests before installing the optional machine learning packages. The Trainer and parameter-efficient fine-tuning (PEFT) checks should all run without skips after installation. For local files follow the [reviewed bundle instructions](TRAINING_V2_PIPELINE.md). Keep review material and logs containing private identifiers outside Git. Never pass the legacy trainer a v2 bundle.

## What to expect

| Check | Evidence to look for |
|---|---|
| [Tokenizer](QWEN3_TOKENIZER_SMOKE.md) | 11 invented fixtures cover nine decisions. The prompt is an exact token prefix. The supervised suffix decodes to the original JSON and one `<\|im_end\|>`. Prompt and padding labels are `-100`. The trailing newline is excluded and truncation fails. |
| Bundle and loader | Four examples each for train and validation, two batches per split per padding side. The loader checks byte hashes, exact fields, dry-run status, provenance, IDs, normalized prompts, family assignments and an independent index with no answers. |
| Transformers Trainer | Four train and three validation examples, two batches each per side. The self-test omits one fixture on purpose to test a partial batch. Trainer can reorder rows. The test compares multisets of token IDs and labels after Accelerate, so dropping or duplicating rows fails. |
| PEFT compatibility | A separate unit test inserts rank-2 LoRA matrices into `q_proj` and `v_proj` on a tiny one-layer Qwen3 probe. Only the four adapter matrices can receive gradients. The test checks frozen base parameters and absent gradients. These settings are for testing interfaces only. |
| No optimization | The probe blocks forward passes. The Trainer blocks training, evaluation, prediction, optimizer creation and saving. Its summary must show `global_steps=0` and false values for training, optimizer creation and pretrained weight download. |

Both CLIs report SHA-256 for the dataset, manifest and holdout index. Compare all three when running on the **same** bundle. The different self-test sizes explain the different dataset and manifest hashes. The Trainer logs seed `20261225`. Preserve the Git commit, Python version, machine details and resolved dependencies alongside local reports.

## CI repair and dependency maintenance

The [failure on ffda987](https://github.com/Skepticxyz/theatre-audio-ai/actions/runs/52046434318) had zero jobs. Two commands added in [#25](https://github.com/Skepticxyz/theatre-audio-ai/pull/25) ended their YAML string immediately after the executable. Lines 49 and 51 left arguments outside that string. Both commands now use literal blocks. The general test workflow parses the file independently with `python -m unittest tests.test_qwen3_workflow` so a broken workflow cannot hide this error. Run `actionlint` from the repository root for additional Actions-specific checks.

The [pipeline](../.github/workflows/qwen3-v2-pipeline.yml) runs on matching pull requests to main, only for public repositories. It uses [standard public runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) with a 15-minute limit per job, read-only contents, pinned actions and no retained checkout credentials, ML caches or uploaded artifacts. No manually dispatched training or deployment step is involved.

- Install through [the requirements file](../requirements-trainer-dry-run.txt). It constrains versions to match the separate tokenizer smoke and requires the [wheel hashes](../requirements-trainer-dry-run.lock). Linux and Windows select official PyTorch CPU builds. Apple Silicon uses the macOS wheel with Trainer forced to CPU.
- PyTorch 2.11.0 constrained setuptools below 82. The original CPU installation selected 78.1.0, below the fixes for PYSEC-2025-49, PYSEC-2026-3447 and GHSA-xmj3-9gf7-h52w. The upstream Torch release was also flagged for PYSEC-2025-194. The dry run now pins Torch 2.16.0 and setuptools 84.2.1 with Transformers 5.27.1, Accelerate 1.16.0 and PEFT 0.22.0.
- For updates, resolve in fresh environments for each target. Use `python -m pip download --only-binary=:all:` with the selected pins, restricting Torch on Linux and Windows to the [CPU index](https://download.pytorch.org/whl/cpu/torch/). Verify each wheel with `python -m pip hash` against its publisher. Keep only reviewed target wheels and include transitive requirements. Update the tokenizer constraints together with the lock.
- Run `pip-audit --require-hashes --disable-pip -r requirements-trainer-dry-run.lock` from a separate audit environment. This checks published release advisories for the current platform, including the upstream Torch version. Hash enforcement separately checks wheel bytes. Rerun all target jobs before accepting a change. An unexpected digest warrants investigation.

The lock covers the dry-run wheels. Python patch versions, hosted runner images and pip can still change. The separate tokenizer-only smoke logs its transitive versions. The legacy training requirements are independent and unpinned. Keep real training dependencies and checkpoint digests under separate review.

## Five priorities before a training decision

1. **Freeze evaluation first.** Preserve historical safety and validation identities, define a v1-to-v2 behavior crosswalk, and reserve independently authored unseen v2 cases. Audit semantic overlap and family assignments with a qualified reviewer.
2. **Verify the exact rows and approvals.** Record provenance, intended-use rights, qualified review and exclusions against exact row and split hashes. Dry-run manifests cannot prove reviewer identity, complete holdout coverage or training permission.
3. **Specify the real run.** Review the exact checkpoint license and weight digests, platform-specific training dependencies, adapter targets, dtype and memory limits. Validate the no-training path on the intended [desktop hardware](TRAINING_HARDWARE_AND_SCALE.md). CPU CI says nothing about MPS or CUDA performance.
4. **Build a separately gated PEFT path.** Reuse the verified collator and splits. Require explicit authorization for an immutable run manifest. Test refusal by default, versioned output, adapter reload, lineage and rollback. Keep the current dry-run command incapable of optimization.
5. **Approve a pilot only after those gates pass.** Predefine stopping criteria, fixed decoding, safety, schema, false-refusal and utility metrics, denominators and uncertainty. Require a separate owner decision before any optimization, then independently compare against frozen baselines before considering promotion.

The [Acer proposals](CODING_AGENT_WORKFLOW.md#current-repository-review-items) and [educational flashcards](../experiments/runs/qwen3-audio-flashcards-independent-20261226/notes.md) use other tasks. No v2 model-quality or live-safety result follows from these software checks.
