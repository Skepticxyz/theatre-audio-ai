#!/usr/bin/env python3
"""Experimental LoRA SFT scaffolding. Uses project-specific serialization, not a validated model chat template. Install optional dependencies from requirements-training.txt."""
from __future__ import annotations
import argparse, hashlib, importlib.metadata, inspect, json, os, platform, random, subprocess, sys, time, traceback
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def utc_now(): return datetime.now(timezone.utc).isoformat()
def sha256_file(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""): h.update(chunk)
    return h.hexdigest()
def git_value(*args):
    try: return subprocess.check_output(["git",*args],cwd=ROOT,text=True,stderr=subprocess.DEVNULL).strip() or None
    except (OSError,subprocess.CalledProcessError): return None
def total_memory_mb():
    try: return int(os.sysconf("SC_PHYS_PAGES")*os.sysconf("SC_PAGE_SIZE")/1048576)
    except (ValueError,OSError,AttributeError): return None
def version(name):
    try: return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError: return None
def split_indices(example_count,seed):
    """Create deterministic, disjoint 80/10/10 train/validation/test row indices."""
    if example_count < 3: raise ValueError("need at least three conversation examples")
    indices=list(range(example_count))
    random.Random(seed).shuffle(indices)
    validation_count=max(1,round(example_count*0.1))
    test_count=max(1,round(example_count*0.1))
    if validation_count+test_count>=example_count: raise ValueError("not enough examples for train/validation/test split")
    test_indices=indices[:test_count]
    validation_indices=indices[test_count:test_count+validation_count]
    train_indices=indices[test_count+validation_count:]
    return train_indices,validation_indices,test_indices
def choose_device(torch,requested):
    if requested=="auto":
        if torch.cuda.is_available(): return "cuda"
        if getattr(torch.backends,"mps",None) and torch.backends.mps.is_available(): return "mps"
        return "cpu"
    if requested=="cuda" and not torch.cuda.is_available(): raise RuntimeError("CUDA requested but unavailable")
    if requested=="mps" and not (getattr(torch.backends,"mps",None) and torch.backends.mps.is_available()): raise RuntimeError("MPS requested but unavailable")
    return requested
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",required=True); p.add_argument("--data",default="data/sft_tools.jsonl")
    p.add_argument("--out",default="out/theatre-v0"); p.add_argument("--epochs",type=int,default=2)
    p.add_argument("--device",choices=("auto","cpu","cuda","mps"),default="auto")
    p.add_argument("--precision",choices=("auto","fp32","fp16","bf16"),default="auto")
    p.add_argument("--batch-size",type=int,default=1); p.add_argument("--gradient-accumulation-steps",type=int,default=16)
    p.add_argument("--max-length",type=int,default=1024); p.add_argument("--seed",type=int,default=20261225)
    a=p.parse_args()
    if min(a.epochs,a.batch_size,a.gradient_accumulation_steps,a.max_length)<1: p.error("numeric training settings must be >= 1")
    data=(ROOT/a.data).resolve(); out=(ROOT/a.out).resolve()
    if not data.is_file(): p.error(f"dataset not found: {data}")
    try:
        import torch
        from datasets import Dataset
        from peft import LoraConfig
        from trl import SFTConfig,SFTTrainer
    except ImportError as exc:
        print(f"Install requirements-training.txt first: {exc}",file=sys.stderr); return 2
    try:
        device=choose_device(torch,a.device)
        precision=a.precision
        if precision=="auto": precision="bf16" if device=="cuda" and getattr(torch.cuda,"is_bf16_supported",lambda:False)() else ("fp16" if device=="cuda" else "fp32")
        if precision in ("fp16","bf16") and device!="cuda": raise RuntimeError(f"{precision} is only enabled for CUDA; use auto or fp32 on {device}")
        if out.exists(): raise FileExistsError(f"refusing to overwrite existing output directory: {out}")
        out.mkdir(parents=True,exist_ok=False)
        rows=[]
        for n,line in enumerate(data.read_text(encoding="utf-8").splitlines(),1):
            if not line.strip(): continue
            ex=json.loads(line)
            if not isinstance(ex.get("messages"),list): raise ValueError(f"dataset line {n} must contain messages")
            parts=[]
            for m in ex["messages"]:
                role=m.get("role","unknown")
                parts.append(f"<{role}>CALL "+json.dumps(m["tool_call"],sort_keys=True) if "tool_call" in m else f"<{role}>{m.get('content','')}")
            rows.append({"text":"\n".join(parts)})
        if len(rows)<3: raise ValueError("need at least three conversation examples")
        train_idx,validation_idx,test_idx=split_indices(len(rows),a.seed)
        train_data=Dataset.from_list([rows[i] for i in train_idx])
        validation_data=Dataset.from_list([rows[i] for i in validation_idx])
        # Held-out test rows are deliberately never passed to the trainer.
        test_count=len(test_idx)
        lora=LoraConfig(r=16,lora_alpha=32,lora_dropout=0.05,task_type="CAUSAL_LM",target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"])
        cfg={"output_dir":str(out),"per_device_train_batch_size":a.batch_size,"per_device_eval_batch_size":1,
             "gradient_accumulation_steps":a.gradient_accumulation_steps,"learning_rate":1e-4,"num_train_epochs":a.epochs,
             "bf16":precision=="bf16","fp16":precision=="fp16","max_length":a.max_length,"logging_steps":10,
             "eval_strategy":"epoch","save_strategy":"epoch",
             "dataset_text_field":"text","report_to":[],"seed":a.seed}
        cfg_sig=inspect.signature(SFTConfig.__init__).parameters
        if "use_cpu" in cfg_sig: cfg["use_cpu"]=device=="cpu"
        if "max_length" not in cfg_sig and "max_seq_length" in cfg_sig: cfg["max_seq_length"]=cfg.pop("max_length")
        config=SFTConfig(**{k:v for k,v in cfg.items() if k in cfg_sig})
        trainer_sig=inspect.signature(SFTTrainer.__init__).parameters
        kwargs={"model":a.base,"args":config,"train_dataset":train_data,"eval_dataset":validation_data,"peft_config":lora}
        if "dataset_text_field" in trainer_sig: kwargs["dataset_text_field"]="text"
        elif "dataset_text_field" not in cfg_sig: raise RuntimeError("Installed TRL exposes no dataset_text_field setting")
        if "max_length" not in cfg_sig and "max_seq_length" in trainer_sig: kwargs["max_seq_length"]=a.max_length
        hardware={"cpu":platform.processor() or platform.machine(),"cpu_logical_cores":os.cpu_count(),
                  "system_ram_total_mb":total_memory_mb(),"gpu":None,"gpu_memory_total_mb":None,"device":device,"os":platform.platform()}
        if device=="cuda":
            prop=torch.cuda.get_device_properties(0); hardware.update(gpu=prop.name,gpu_memory_total_mb=int(prop.total_memory/1048576),cuda=torch.version.cuda)
        elif device=="mps": hardware["gpu"]="Apple Metal Performance Shaders (MPS)"
        meta={"status":"running","started_at_utc":utc_now(),"ended_at_utc":None,"model_id_or_path":a.base,
              "dataset_path":str(data),"dataset_sha256":sha256_file(data),"dataset_examples":len(rows),
              "train_examples":len(train_data),"validation_examples":len(validation_data),"test_examples":test_count,
              "split_method":"deterministic 80/10/10 row split; held-out test excluded from training and validation",\n              "train_indices":train_idx,"validation_indices":validation_idx,"test_indices":test_idx,\n              "serialization":"project-specific role markers and JSON tool-call payloads; model-specific tokenizer chat template and native tool-call format not validated",
              "git_commit":git_value("rev-parse","HEAD"),"git_branch":git_value("branch","--show-current"),
              "hardware":hardware,"precision":precision,"configuration":{"epochs":a.epochs,"batch_size":a.batch_size,
              "gradient_accumulation_steps":a.gradient_accumulation_steps,"max_length":a.max_length,"seed":a.seed,
              "lora_rank":16,"lora_alpha":32},
              "software":{"python":platform.python_version(),"torch":torch.__version__,"transformers":version("transformers"),
              "trl":version("trl"),"peft":version("peft"),"datasets":version("datasets")},
              "checkpoint_policy":"preserve checkpoints and logs; never overwrite existing outputs"}
        runfile=out/"run.json"; runfile.write_text(json.dumps(meta,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        started=time.perf_counter()
        trainer=None
        try:
            trainer=SFTTrainer(**kwargs)
            trainer.train(); trainer.save_model(str(out/"final-adapter"))
            meta["status"]="completed"; meta["trainer_log_history"]=trainer.state.log_history
        except Exception as exc:
            meta["status"]="failed"; meta["failure"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
            if trainer is not None: meta["trainer_log_history"]=trainer.state.log_history
            raise
        finally:
            meta["ended_at_utc"]=utc_now(); meta["elapsed_seconds"]=round(time.perf_counter()-started,3)
            runfile.write_text(json.dumps(meta,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        print(json.dumps({"status":meta["status"],"output_dir":str(out),"device":device,"precision":precision,"elapsed_seconds":meta["elapsed_seconds"]},indent=2))
        return 0
    except Exception as exc:
        print(f"training error: {type(exc).__name__}: {exc}",file=sys.stderr); return 2
if __name__=="__main__": raise SystemExit(main())
