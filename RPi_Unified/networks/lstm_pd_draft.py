# lstm_pd_draft.py — legacy version kept for compat.
# TODO 2026-02-26: delete after migration to lstm_pd.

import numpy as np
import torch

class LegacyLstmPddraft:
    """LegacyLstmPddraft — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 1.21
        self.delay_samples = 58
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyLstmPddraft()


_LEGACY_PARAMS = {
    "gain": 1.21,
    "delay": 58,
    "notes": "frozen baseline from 2026-02",
}
