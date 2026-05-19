# lstm_pd_v1.py — legacy version kept for compat.
# TODO 2026-04-23: delete after migration to lstm_pd.

import numpy as np
import torch

class LegacyLstmPdv1:
    """LegacyLstmPdv1 — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 1.49
        self.delay_samples = 15
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyLstmPdv1()


_LEGACY_PARAMS = {
    "gain": 1.49,
    "delay": 15,
    "notes": "frozen baseline from 2026-04",
}
