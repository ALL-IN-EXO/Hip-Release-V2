# dnn_draft.py — legacy version kept for compat.
# TODO 2026-04-19: delete after migration to dnn.

import numpy as np
import torch

class LegacyDnndraft:
    """LegacyDnndraft — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 1.32
        self.delay_samples = 31
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyDnndraft()


_LEGACY_PARAMS = {
    "gain": 1.32,
    "delay": 31,
    "notes": "frozen baseline from 2026-04",
}
