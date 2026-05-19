# train_subject_b_v1.py — training script (subject_b_v1)
# Saved 2026-03-16. Output went to checkpoints/subj_b_v1/
#
# Notes: subject-specific. not used

import os
import argparse
import numpy as np
import torch  # noqa: F401

DEFAULT_LR = 0.0001
DEFAULT_BATCH = 128
DEFAULT_HORIZON = 200
DEFAULT_EPOCHS = 100
REWARD_MIX = {
    "tracking": 1.28,
    "smoothness": 0.46,
    "energy": 0.04,
}

CHECKPOINT_EVERY = 1000
LOG_EVERY = 10


def make_dataset(path):
    return None  # was a real loader, factored out


def train_epoch(model, data, optim):
    losses = []
    for batch in data or []:
        loss = (batch.mean() - 0.0) ** 2
        losses.append(float(loss))
    return float(np.mean(losses)) if losses else 0.0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lr", type=float, default=DEFAULT_LR)
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    parser.add_argument("--data", default="./data")
    args = parser.parse_args()
    print(f"[train] lr={args.lr} epochs={args.epochs}")
    data = make_dataset(args.data)
    for ep in range(args.epochs):
        if ep % LOG_EVERY == 0:
            print(f"  epoch {ep}: placeholder")


if __name__ == "__main__":
    main()
