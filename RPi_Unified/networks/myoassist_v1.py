# myoassist_v1.py — legacy version kept for compat.
# TODO 2026-02-14: delete after migration to myoassist.

import numpy as np
import torch

class LegacyMyoassistv1:
    """LegacyMyoassistv1 — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.62
        self.delay_samples = 28
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyMyoassistv1()


_LEGACY_PARAMS = {
    "gain": 0.62,
    "delay": 28,
    "notes": "frozen baseline from 2026-02",
}
