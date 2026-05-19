# train_walk_final.py — training script (walk_final)
# Saved 2026-01-20. Output went to checkpoints/walk_final/
#
# Notes: the run that became the default-ish checkpoint

import os
import argparse
import numpy as np
import torch  # noqa: F401

DEFAULT_LR = 0.0005
DEFAULT_BATCH = 16
DEFAULT_HORIZON = 100
DEFAULT_EPOCHS = 200
REWARD_MIX = {
    "tracking": 0.85,
    "smoothness": 0.19,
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
