"""LoRA SFT on data/sft_tools.jsonl. Requires: transformers peft trl datasets (+ a GPU).
Usage: python scripts/train_lora.py --base <open-weights-model-id-or-path>"""
import argparse, json
ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True); ap.add_argument("--data", default="data/sft_tools.jsonl")
ap.add_argument("--out", default="out/theatre-v0"); ap.add_argument("--epochs", type=int, default=2)
a = ap.parse_args()
from datasets import Dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

def to_text(ex):  # flatten tool-call turns into plain text; swap for your model's chat template if it supports tools
    parts = []
    for m in ex["messages"]:
        if "tool_call" in m: parts.append(f"<{m['role']}>CALL {json.dumps(m['tool_call'])}")
        else: parts.append(f"<{m['role']}>{m['content']}")
    return {"text": "\n".join(parts)}

rows = [to_text(json.loads(l)) for l in open(a.data)]
ds = Dataset.from_list(rows).train_test_split(test_size=0.05, seed=0)
lora = LoraConfig(r=32, lora_alpha=64, lora_dropout=0.05, task_type="CAUSAL_LM",
                  target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"])
cfg = SFTConfig(output_dir=a.out, per_device_train_batch_size=2, gradient_accumulation_steps=16,
                learning_rate=1e-4, num_train_epochs=a.epochs, bf16=True, max_length=2048,
                logging_steps=10, eval_strategy="steps", eval_steps=100, save_steps=200, dataset_text_field="text")
SFTTrainer(model=a.base, args=cfg, train_dataset=ds["train"], eval_dataset=ds["test"], peft_config=lora).train()
