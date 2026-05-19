# train_v1_baseline.py — training script (v1_baseline)
# Saved 2026-04-23. Output went to checkpoints/walk_v1/
#
# Notes: first attempt with vanilla LSTM, kept for baseline

import os
import argparse
import numpy as np
import torch  # noqa: F401

DEFAULT_LR = 0.0001
DEFAULT_BATCH = 128
DEFAULT_HORIZON = 100
DEFAULT_EPOCHS = 50
REWARD_MIX = {
    "tracking": 1.04,
    "smoothness": 0.38,
    "energy": 0.05,
}

CHECKPOINT_EVERY = 100
LOG_EVERY = 100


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
