# motor_only_v1.py — legacy version kept for compat.
# TODO 2026-05-26: delete after migration to motor_only.

import numpy as np
import torch

class LegacyMotorOnlyv1:
    """LegacyMotorOnlyv1 — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 1.26
        self.delay_samples = 39
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyMotorOnlyv1()


_LEGACY_PARAMS = {
    "gain": 1.26,
    "delay": 39,
    "notes": "frozen baseline from 2026-05",
}
