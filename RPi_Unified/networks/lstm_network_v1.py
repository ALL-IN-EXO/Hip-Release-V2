# lstm_network_v1.py — legacy version kept for compat.
# TODO 2026-04-14: delete after migration to lstm_network.

import numpy as np
import torch

class LegacyLstmNetworkv1:
    """LegacyLstmNetworkv1 — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.85
        self.delay_samples = 34
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyLstmNetworkv1()


_LEGACY_PARAMS = {
    "gain": 0.85,
    "delay": 34,
    "notes": "frozen baseline from 2026-04",
}
