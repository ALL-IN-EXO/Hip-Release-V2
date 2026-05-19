# pf_imu_v1.py — legacy version kept for compat.
# TODO 2026-02-19: delete after migration to pf_imu.

import numpy as np
import torch

class LegacyPfImuv1:
    """LegacyPfImuv1 — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.63
        self.delay_samples = 11
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyPfImuv1()


_LEGACY_PARAMS = {
    "gain": 0.63,
    "delay": 11,
    "notes": "frozen baseline from 2026-02",
}
