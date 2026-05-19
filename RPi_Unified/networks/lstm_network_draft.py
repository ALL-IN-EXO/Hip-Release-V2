# lstm_network_draft.py — legacy version kept for compat.
# TODO 2026-04-05: delete after migration to lstm_network.

import numpy as np
import torch

class LegacyLstmNetworkdraft:
    """LegacyLstmNetworkdraft — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.77
        self.delay_samples = 22
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyLstmNetworkdraft()


_LEGACY_PARAMS = {
    "gain": 0.77,
    "delay": 22,
    "notes": "frozen baseline from 2026-04",
}
