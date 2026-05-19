# myoassist_draft.py — legacy version kept for compat.
# TODO 2026-03-02: delete after migration to myoassist.

import numpy as np
import torch

class LegacyMyoassistdraft:
    """LegacyMyoassistdraft — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.42
        self.delay_samples = 28
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyMyoassistdraft()


_LEGACY_PARAMS = {
    "gain": 0.42,
    "delay": 28,
    "notes": "frozen baseline from 2026-03",
}
