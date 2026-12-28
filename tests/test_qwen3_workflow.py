"""Check the v2 workflow from the general CI job, even when GitHub cannot start it."""
from pathlib import Path
import unittest

import yaml


WORKFLOW = ".github/workflows/qwen3-v2-pipeline.yml"


class QwenWorkflowTests(unittest.TestCase):
    def test_dry_run_workflow(self):
        # BaseLoader keeps the GitHub Actions key "on" as text (YAML 1.1
        # implicit booleans would turn it into True).
        source = (Path(__file__).resolve().parents[1] / WORKFLOW).read_text(encoding="utf-8")
        workflow = yaml.load(source, Loader=yaml.BaseLoader)
        self.assertEqual(set(workflow["on"]), {"pull_request"})
        trigger = workflow["on"]["pull_request"]
        self.assertEqual(trigger["branches"], ["main"])
        for path in (WORKFLOW, "requirements-trainer-dry-run.lock", "scripts/qwen3-tokenizer.sha256"):
            self.assertIn(path, trigger["paths"])
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        job = workflow["jobs"]["cpu-loader"]
        self.assertEqual(job["if"], "github.event.repository.private == false")
        self.assertEqual(job["env"]["CUDA_VISIBLE_DEVICES"], "")
        self.assertEqual(job["env"]["HF_HUB_DISABLE_IMPLICIT_TOKEN"], "1")
        self.assertNotIn("permissions", job)
        self.assertLessEqual(int(job["timeout-minutes"]), 15)
        for step in job["steps"]:
            if "uses" in step:
                self.assertRegex(step["uses"], r"@[a-f0-9]{40}$")
            self.assertNotIn("continue-on-error", step)
        checkout = next(step for step in job["steps"] if step.get("uses", "").startswith("actions/checkout@"))
        self.assertEqual(checkout["with"]["persist-credentials"], "false")

        commands = "\n".join(step["run"] for step in job["steps"] if "run" in step)
        for check in ("--require-hashes", "test_training_v2_pipeline.py", "scripts/validate_training_v2.py --self-test",
                      "test_trainer_v2_integration.py", "scripts/train_lora_v2.py --self-test"):
            with self.subTest(check=check):
                self.assertIn(check, commands)
