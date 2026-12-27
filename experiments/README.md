# Model Experiment Tracking

Use this directory for reproducible metadata and benchmark summaries. Follow docs/MODEL_EXPERIMENTS.md.

- benchmark-results.csv is the append-only summary index.
- templates/run-record.json is the run metadata template.
- Each completed run gets runs/<experiment-id>/ with metadata, metrics, environment, notes, and artifact checksums.

Never fabricate scores. Leave unknown metrics null and explain why. Do not commit raw audio, private recordings, secrets, model weights, or other restricted artifacts.

- [educational-text-qa-results.csv](educational-text-qa-results.csv) tracks separate educational text-only comparisons; not theatre-domain benchmark scores. The first [independent audio flashcard record](runs/qwen3-audio-flashcards-independent-20261226/notes.md) has artifact-verified aggregate results with incomplete source/time provenance. The theatre benchmark index is unchanged.
