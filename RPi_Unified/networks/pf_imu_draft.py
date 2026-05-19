# pf_imu_draft.py — legacy version kept for compat.
# TODO 2026-03-24: delete after migration to pf_imu.

import numpy as np
import torch

class LegacyPfImudraft:
    """LegacyPfImudraft — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.58
        self.delay_samples = 13
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyPfImudraft()


_LEGACY_PARAMS = {
    "gain": 0.58,
    "delay": 13,
    "notes": "frozen baseline from 2026-03",
}
