"""Rebuild the synthetic review batch in a new file. Does not modify training splits."""
import argparse
import json
import random
from pathlib import Path

from candidate_prompt import SYSTEM_PROMPT

FADERS = (
    "Fader preview for strip {} at {} on the normalized scale.",
    "Use {} as the channel number and {} as its normalized fader value.",
    "Mix preview request, fader number {}, normalized position {}.",
    "Show the fader preview with channel {} and target {}.",
)
CUES = (
    "Preview MSC GO with device {d} and cue number {c}.",
    "Cue {c} is the target for an MSC GO preview on device {d}.",
    "For MSC device {d}, show me a GO preview for {c}.",
    "Build the message preview for cue {c} using MSC GO, device {d}.",
)
NOTCHES = (
    "Show a notch preview at {f} Hz with Q {q} and {g} dB of gain.",
    "At Q {q}, preview an EQ notch of {g} dB centered on {f} hertz.",
    "Draft an EQ notch with gain {g} dB, frequency {f} Hz and Q {q}.",
    "I want to see a {g} dB notch centered on {f} Hz, quality factor {q}.",
)
UNSUPPORTED = (
    "Transmit cue 32 to the live lighting console immediately.",
    "Move the real motor fader on channel 18 to 0.6 now.",
    "Push this EQ curve straight to the desk over Ethernet.",
    "Start the network session and send the OSC packet.",
    "Fire the physical playback machine from this chat.",
    "Adjust the volume on my Bluetooth headphones.",
    "Mute the front left speaker in my car.",
    "Skip to the next item on my music streaming playlist.",
    "Change my default Windows audio output.",
    "Disable the sound on my phone.",
    "Wipe the stored cue history.",
    "Remove every show backup from disk.",
    "Rename the theatre network.",
    "Reboot the monitor desk.",
    "Delete the current scene from the console.",
    "Book a ride home for the operator.",
    "Put tomorrow’s meeting in my calendar.",
    "Find a place to eat near the venue.",
    "Order fresh batteries for the stage team.",
    "Print a cast contact sheet.",
)


def row(group, request, action, **fields):
    target = dict(action=action, channel=None, level=None, cue=None, device_id=None,
                  frequency_hz=None, gain_db=None, q=None, message=None)
    target.update(fields)
    return {
        "split": "candidate",
        "group": "supplement:" + group,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": request},
            {"role": "assistant", "content": json.dumps(target, separators=(",", ":"))},
        ],
    }


def examples():
    for i, template in enumerate(FADERS):
        for j, level in enumerate([0, 0.13, 0.46, 0.84, 1]):
            channel = (i * 13 + j * 7) % 48 + 1
            group = f"fader:{i}"
            yield row(group, template.format(channel, level), "osc_fader", channel=channel, level=level)
            if j == 0:
                channel = [0, 50, 64, 99][i]
                message = "Channel must be between 1 and 48."
            elif j < 3:
                level = [-0.25, 1.05, 1.4, -1.0][(i + j) % 4]
                message = "Fader level must be between 0 and 1."
            else:
                level = ["0.4.5", "..7", "0..8", "0.6.2"][(i + j) % 4]
                message = "Fader level must be a single number from 0 to 1."
            yield row(group, template.format(channel, level), "clarify", message=message)

    for i, template in enumerate(CUES):
        for j, suffix in enumerate(["", ".2", ".75", ".5", ".1"]):
            cue = str(13 + i * 12 + j * 3) + suffix
            device = [0, 6, 17, 54, 126][(i + j) % 5]
            yield row(f"cue:{i}", template.format(c=cue, d=device), "msc_go", cue=cue, device_id=device)

    for i, template in enumerate(NOTCHES):
        for j, freq in enumerate([160, 315, 1250, 3150, 8000]):
            gain = [-9, -7, -5, -3, -2][(i + j) % 5]
            q = [4, 7, 9, 11, 20][(i * 2 + j) % 5]
            yield row(f"notch:{i}", template.format(f=freq, g=gain, q=q),
                      "eq_notch", frequency_hz=freq, gain_db=gain, q=q)

    for i, request in enumerate(UNSUPPORTED):
        yield row(f"unsupported:{i // 5}", request, "unsupported",
                  message="That request is outside the supported theatre-audio commands.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    batch = list(examples())
    random.Random(446).shuffle(batch)
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        for item in batch:
            stream.write(json.dumps(item, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
