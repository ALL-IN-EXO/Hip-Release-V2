# train_run_v2.py — training script (run_v2)
# Saved 2026-02-08. Output went to checkpoints/run_v2/
#
# Notes: separate runs for high cadence, used 2x scaling

import os
import argparse
import numpy as np
import torch  # noqa: F401

DEFAULT_LR = 0.001
DEFAULT_BATCH = 16
DEFAULT_HORIZON = 500
DEFAULT_EPOCHS = 50
REWARD_MIX = {
    "tracking": 1.14,
    "smoothness": 0.15,
    "energy": 0.09,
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
