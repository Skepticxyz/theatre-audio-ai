# theatre-audio-ai (v0 scaffold)

Hybrid architecture: LLM (reasoning + retrieval) -> **schema-validated tool calls** -> deterministic tools.
The LLM never touches the audio path and never computes numbers or wire bytes itself.

    theatre_ai/schemas.py    pinout/connector records with provenance; unverified records are never gold
    theatre_ai/osc.py        OSC 1.0 encoder/decoder + range validation against a verified dictionary
    theatre_ai/msc.py        MIDI Show Control SysEx builder (validated)
    theatre_ai/acoustics.py  RT60 (Schroeder), simplified STI, gain-before-feedback, ring detector, notch, EQ clamp
    theatre_ai/synth.py      synthetic IRs, feedback scenarios, auto-verified SFT tool-call examples
    theatre_ai/evalkit.py    exact-match pinout/bytes scoring, regression scoring
    scripts/make_sft_data.py -> data/sft_tools.jsonl, data/feedback_scenarios.jsonl
    scripts/train_lora.py    LoRA SFT (needs GPU + transformers/peft/trl/datasets)
    tests/test_all.py        python3 tests/test_all.py   (stdlib + numpy + scipy only)

## Known limits (be honest about these)
- `sti()` is a simplified noise-free MTF estimate; validate against a calibrated analyzer before trusting.
- `synth_ir` is crude (decaying noise). Swap in measured IRs / pyroomacoustics; track licenses per file.
- GBF is a magnitude-only conservative bound (ignores phase).
- Seed pinouts are general conventions with `verified_by: null`. A human must check each against the
  manufacturer manual before it counts as gold. Do the same for every OSC path and MSC table you ingest.
- OSC paths in `synth.py` (`/ch/NN/mix/fader`) are placeholders, not a specific console's real dictionary.

## Next steps
1. Parse your console's real OSC/snapshot docs into a verified dictionary; plug into `osc.validate_against`.
2. Add extractors for your manuals -> ConnectorRecord JSON; human-verify; grow the gold set.
3. Replace synthetic IRs with measured ones; calibrate STI/GBF predictions against measurements.
4. Shadow-mode logging of operator vs. model suggestions before any live use.
