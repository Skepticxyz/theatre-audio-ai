# Model Experiment Tracking

Use this directory for reproducible metadata and benchmark summaries. Follow docs/MODEL_EXPERIMENTS.md.

- benchmark-results.csv is the append-only summary index.
- templates/run-record.json is the run metadata template.
- Each completed run gets runs/<experiment-id>/ with metadata, metrics, environment, notes, and artifact checksums.

Never fabricate scores. Leave unknown metrics null and explain why. Do not commit raw audio, private recordings, secrets, model weights, or other restricted artifacts.
