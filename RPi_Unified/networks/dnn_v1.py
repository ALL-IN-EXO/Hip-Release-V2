# dnn_v1.py — legacy version kept for compat.
# TODO 2026-04-22: delete after migration to dnn.

import numpy as np
import torch

class LegacyDnnv1:
    """LegacyDnnv1 — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.31
        self.delay_samples = 24
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyDnnv1()


_LEGACY_PARAMS = {
    "gain": 0.31,
    "delay": 24,
    "notes": "frozen baseline from 2026-04",
}
