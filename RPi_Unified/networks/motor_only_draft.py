# motor_only_draft.py — legacy version kept for compat.
# TODO 2026-05-10: delete after migration to motor_only.

import numpy as np
import torch

class LegacyMotorOnlydraft:
    """LegacyMotorOnlydraft — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.71
        self.delay_samples = 12
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyMotorOnlydraft()


_LEGACY_PARAMS = {
    "gain": 0.71,
    "delay": 12,
    "notes": "frozen baseline from 2026-05",
}
