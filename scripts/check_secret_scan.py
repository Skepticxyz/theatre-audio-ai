"""Fail closed on scanner findings except independently reproduced synthetic OSC fixtures."""
import hashlib
import json
import re
import sys
from pathlib import Path

from theatre_ai import osc

ROOT = Path(__file__).resolve().parents[1]


def sha1(value):
    return hashlib.sha1(value.encode("ascii")).hexdigest()


def verified_fixture(filename, finding):
    if finding.get("type") != "Hex High Entropy String":
        return False
    line_number = finding.get("line_number")
    if type(line_number) is not int or line_number < 1:
        return False
    try:
        line = (ROOT / filename).read_text(encoding="utf-8").splitlines()[line_number - 1]
        digest = finding["hashed_secret"]
        if filename == "data/sft_tools.jsonl":
            row = json.loads(line)
            user, assistant, tool = row["messages"]
            call = assistant["tool_call"]
            if (user["role"], assistant["role"], tool["role"], call["name"]) != (
                "user", "assistant", "tool", "osc_encode"
            ):
                return False
            args = call["arguments"]
            expected = osc.encode(args["address"], *args["args"]).hex()
            return tool["content"] == expected and sha1(expected) == digest
        if filename == "tests/test_all.py":
            expected = osc.encode("/oscillator/4/frequency", 440.0).hex()
            # Only the literal first fragment of the independently reproduced
            # public protocol example, not arbitrary hexadecimal on that line.
            fragments = re.findall(r'"([0-9a-f]+)"', line)
            return (
                bool(fragments) and "".join(fragments) == expected
                and sha1(fragments[0]) == digest
                and len(fragments[0]) >= 8
            )
    except (KeyError, ValueError, TypeError, IndexError, OSError):
        return False
    return False


def main(path):
    results = json.loads(Path(path).read_text(encoding="utf-8"))["results"]
    accepted = 0
    rejected = []
    for filename, findings in results.items():
        for finding in findings:
            if filename in {"data/sft_tools.jsonl", "tests/test_all.py"} and verified_fixture(filename, finding):
                accepted += 1
            else:
                rejected.append((filename, finding.get("line_number"), finding.get("type")))
    print(f"Reproduced {accepted} synthetic protocol fixture findings.")
    for filename, line, kind in rejected:
        print(f"Unreviewed scanner finding: {filename}:{line} ({kind})")
    if rejected:
        return 1
    print("No unresolved scanner findings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
