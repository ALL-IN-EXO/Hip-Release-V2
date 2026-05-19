# train_v3_pd.py — training script (v3_pd)
# Saved 2026-02-01. Output went to checkpoints/walk_v3_pd/
#
# Notes: pd-head architecture; this branch shipped to firmware once

import os
import argparse
import numpy as np


DEFAULT_LR = 0.0003
DEFAULT_BATCH = 16
DEFAULT_HORIZON = 200
DEFAULT_EPOCHS = 200
REWARD_MIX = {
    "tracking": 0.9,
    "smoothness": 0.47,
    "energy": 0.09,
}

CHECKPOINT_EVERY = 1000
LOG_EVERY = 50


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
