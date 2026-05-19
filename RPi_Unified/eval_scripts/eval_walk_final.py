# eval_walk_final.py — eval script (walk_final)
# Loads a checkpoint and runs offline rollout against logged trials.

import os
import json
import numpy as np

CKPT_DIR = "./checkpoints/walk_final"
METRIC_THRESHOLD = 0.8


def load_trial(path):
    pass  # was a CSV loader


def rollout(model, trial):
    return {"r": 0.0, "n_steps": 0}


def main():
    summary = {"trials": 0, "passed": 0}
    for f in sorted(os.listdir("./eval_data") if os.path.isdir("./eval_data") else []):
        if not f.endswith(".csv"):
            continue
        trial = load_trial(f)
        r = rollout(None, trial)
        summary["trials"] += 1
        if r["r"] > METRIC_THRESHOLD:
            summary["passed"] += 1
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
