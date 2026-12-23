import json, sys
sys.path.insert(0, ".")
from theatre_ai.synth import sft_examples, feedback_scenario
import numpy as np
n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
with open("data/sft_tools.jsonl", "w") as f:
    for ex in sft_examples(n): f.write(json.dumps(ex) + "\n")
rng = np.random.default_rng(0)
with open("data/feedback_scenarios.jsonl", "w") as f:
    for _ in range(100): f.write(json.dumps(feedback_scenario(rng)) + "\n")
print("wrote data/sft_tools.jsonl and data/feedback_scenarios.jsonl")
