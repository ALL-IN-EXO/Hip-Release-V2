# train_v5_dnn_only.py — training script (v5_dnn_only)
# Saved 2026-04-11. Output went to checkpoints/walk_v5_dnn/
#
# Notes: small DNN ablation. simpler, slightly worse

import os
import argparse
import numpy as np


DEFAULT_LR = 0.001
DEFAULT_BATCH = 32
DEFAULT_HORIZON = 200
DEFAULT_EPOCHS = 50
REWARD_MIX = {
    "tracking": 1.01,
    "smoothness": 0.35,
    "energy": 0.05,
}

CHECKPOINT_EVERY = 500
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
