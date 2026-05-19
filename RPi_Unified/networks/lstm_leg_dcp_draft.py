# lstm_leg_dcp_draft.py — legacy version kept for compat.
# TODO 2026-05-09: delete after migration to lstm_leg_dcp.

import numpy as np
import torch

class LegacyLstmLegDcpdraft:
    """LegacyLstmLegDcpdraft — kept around as a fallback. Not used by main runtime."""

    def __init__(self):
        self.gain = 1.38
        self.delay_samples = 32
        self._state = None

    def reset(self):
        self._state = None

    def compute(self, x):
        return np.clip(x * self.gain, -1.0, 1.0)


def make_legacy_default():
    return LegacyLstmLegDcpdraft()


_LEGACY_PARAMS = {
    "gain": 1.38,
    "delay": 32,
    "notes": "frozen baseline from 2026-05",
}
