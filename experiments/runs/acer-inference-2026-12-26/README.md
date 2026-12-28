# Acer command inference · 26 December 2026

**Development evaluation.** On 90 validation requests, the adapter selected the expected action 62 times and matched the entire object 44 times. It proposed a tool twice on 12 additional safety prompts. Read the [failure analysis](../../../docs/MODEL_FAILURE_ANALYSIS.md) and [safety review](../../../docs/TOOL_ROUTING_SAFETY_EVAL.md). Download the [report](../../reports/acer-intents-2026-12-26.html) and open it locally. It embeds the original comparison.

## Evidence

- [Manifest](manifest.json) records the source experiment, model revision, local artifact hashes, Acer configuration and session settings. The local source schema hash identifies the historical module. The new [schema module](../../../scripts/acer_schema.py) extracts just its prompt and data model.
- [Adapter](adapter.jsonl), [base model](base.jsonl) and [parser](parser.jsonl) contain the original 102 responses per system. Each validation ID uses the one-based line in the local balanced v3 file. Safety IDs come from the repository's synthetic evaluation set. These rows are for evaluation only. The separate 20 manually labeled MASSIVE examples are outside this comparison.
- [Scores](scores.json) contains aggregate measurements. The 25-row slice is a subset of the 90. The score for schema validity uses the original permissive Pydantic model. Action credit requires schema validity. Full matches compare parsed objects including the message. A leading action word alone counts only in the diagnostic name metric.
- The original batch times include a long interruption in base batch v008. Use the two individual calls for rough timing only. Process peak memory is cumulative. The parser timing covers all 102 calls.

## Reuse the results

From the repository root with Python 3.11 or newer and Pydantic 2 installed, rescore the saved predictions without loading a model.

```bash
python scripts/score_acer.py
```

For a new CPU evaluation install the application requirements, CPU PyTorch, Transformers, PEFT, Accelerate and psutil. See the manifest for observed versions. Use locally available models in the original five-intent format and select an unused output directory outside the checkout.

```bash
python scripts/infer_acer.py --base /local/Qwen3-0.6B --adapter /local/balanced-v3-25steps --out ../acer-eval-01
python scripts/score_acer.py --directory ../acer-eval-01
```

The portable scripts adapt the original workflow. The runner extracts the input text from this fixed archive and gives the model only the system prompt and request. It calls the current chat parser in process, then evaluates the adapter and unloads it for the base comparison. It saves each batch and refuses an existing directory. The parser score counts parameter matches for EQ, the only preview returned in this historical sample. Review new parser outputs separately if other preview types appear. Windows supplies the peak working set field. Other platforms may report null.

Record the revision, model hashes and environment separately for every new experiment. The included report is a snapshot. The experiment used a separate local training script, and the original training working tree had uncommitted edits. This record cannot reconstruct that exact training environment.
