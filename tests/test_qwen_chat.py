import unittest

from theatre_ai.qwen_chat import QWEN3_MODEL_ID, QWEN3_REVISION, TOOL_SCHEMAS, prompt_completion


class FakeTokenizer:
    chat_template = "official-qwen3-template"

    def __init__(self):
        self.call = None

    def apply_chat_template(self, messages, **kwargs):
        self.call = (messages, kwargs)
        return "<|im_start|>system\n# Tools\n...<|im_end|>\n<|im_start|>user\n" + messages[0]["content"] + "<|im_end|>\n<|im_start|>assistant\n"


class QwenNativeSerializationTests(unittest.TestCase):
    def test_candidate_revision_is_immutable(self):
        self.assertEqual(QWEN3_MODEL_ID, "Qwen/Qwen3-0.6B")
        self.assertRegex(QWEN3_REVISION, r"^[0-9a-f]{40}$")

    def test_uses_native_template_tools_and_completion_only_target(self):
        example = {
            "messages": [
                {"role": "user", "content": "Set channel 27 fader to 0.04 (normalized)."},
                {"role": "assistant", "tool_call": {
                    "name": "osc_encode",
                    "arguments": {"address": "/ch/27/mix/fader", "args": [0.04]},
                }},
                {"role": "tool", "content": "this result is context, not a target"},
            ]
        }
        tokenizer = FakeTokenizer()
        result = prompt_completion(tokenizer, example)

        self.assertEqual(result["prompt"].count("Set channel 27"), 1)
        self.assertIn('"name": "osc_encode"', result["completion"])
        self.assertIn('"arguments": {"address": "/ch/27/mix/fader", "args": [0.04]}', result["completion"])
        self.assertTrue(result["completion"].startswith("\n{"))
        self.assertTrue(result["completion"].endswith("\n<|im_end|>\n"))
        self.assertNotIn("this result is context", result["completion"])
        messages, kwargs = tokenizer.call
        self.assertEqual(messages, [{"role": "user", "content": example["messages"][0]["content"]}])
        self.assertEqual(kwargs["tools"], TOOL_SCHEMAS)
        self.assertFalse(kwargs["tokenize"])
        self.assertTrue(kwargs["add_generation_prompt"])
        self.assertFalse(kwargs["enable_thinking"])

    def test_rejects_unsupported_tool(self):
        tokenizer = FakeTokenizer()
        example = {"messages": [
            {"role": "user", "content": "do something"},
            {"role": "assistant", "tool_call": {"name": "unknown", "arguments": {}}},
        ]}
        with self.assertRaisesRegex(ValueError, "unsupported tool"):
            prompt_completion(tokenizer, example)

    def test_rejects_missing_chat_template(self):
        tokenizer = FakeTokenizer()
        tokenizer.chat_template = None
        example = {"messages": [
            {"role": "user", "content": "request"},
            {"role": "assistant", "tool_call": {"name": "msc_build", "arguments": {"command": "STOP"}}},
        ]}
        with self.assertRaisesRegex(ValueError, "chat template"):
            prompt_completion(tokenizer, example)


if __name__ == "__main__":
    unittest.main()
