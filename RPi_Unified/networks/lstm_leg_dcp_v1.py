# lstm_leg_dcp_v1.py — legacy version kept for compat.
# TODO 2026-05-11: delete after migration to lstm_leg_dcp.

import numpy as np
import torch

class LegacyLstmLegDcpv1:
    """LegacyLstmLegDcpv1 — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 0.58
        self.delay_samples = 46
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyLstmLegDcpv1()


_LEGACY_PARAMS = {
    "gain": 0.58,
    "delay": 46,
    "notes": "frozen baseline from 2026-05",
}
