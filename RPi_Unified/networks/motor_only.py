"""IMU-free torque predictor for the hip-exo DNN controller.

Loaded by ``RL_controller_torch.py`` alongside the regular DNN when the
GUI's ``IMU-Free`` toggle goes ON. Reads the motor-side telemetry
(``motor_pos_L/R_deg``, ``motor_rpm_L/R``) instead of IMU thigh angle /
angular velocity, then predicts the same ``hip_torque_L / hip_torque_R``
output that the live DNN would have produced from IMU.

This is an *end-to-end* distillation network — ONE MLP from motor
features directly to torque in Nm. It is NOT a "motor → IMU angle
regressor + reuse the existing IMU DNN" stack: that path (V1) was
tried offline and capped at R² ≈ 0.4 even with per-subject linear
fits, because IMU is world-frame and motor is body-frame and they
differ by torso pitch, which motor data physically cannot recover.
See ``Data for IMU Free/_imu_free_work/SUMMARY.md`` for the analysis.

Trained offline -- see ``Data for IMU Free/_imu_free_work/`` for the
distillation pipeline. Default checkpoint:
``RPi_Unified/models/motor_only/v3_final.pt``.

Internal preset constants (filter cutoffs, history length) live in this
file and are NOT surfaced to the GUI. Edit here, redeploy.

Sign convention: motor wiring is per-device. On most exos so far the
motor_pos sign agrees with imu_LTx (positive = flexion when wired
canonically). For Zhou-Joe-style mounts the L/R sign multipliers below
can be flipped at runtime via ``~/.hipexo_imu_free.json`` -- this file
applies the supplied (sign_L, sign_R) ∈ {+1, -1} at the entry boundary.
"""
from __future__ import annotations

import os
import math
import numpy as np
import torch
import torch.nn as nn

# =====================================================================

# =====================================================================

MOTOR_LP_ZM_CUTOFF_HZ = 0.2

MOTOR_LP_HP_CUTOFF_HZ = 0.5

MOTOR_LP_ORDER = 2

MOTOR_HISTORY_OVERRIDE = None

DEFAULT_MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'models', 'motor_only', 'v3_final.pt',
)

# =====================================================================

# =====================================================================
class _WideMLP3(nn.Module):
    def __init__(self, n_in, n1=512, n2=256, n3=128):
        super().__init__()
        self.fc1 = nn.Linear(n_in, n1)
        self.fc2 = nn.Linear(n1, n2)
        self.fc3 = nn.Linear(n2, n3)
        self.fc4 = nn.Linear(n3, 2)

    def forward(self, x):
        x = torch.relu(self.fc1(x))
        x = torch.relu(self.fc2(x))
        x = torch.relu(self.fc3(x))
        return self.fc4(x)

# =====================================================================

# =====================================================================
def _butter2_coeffs(cutoff_hz, fs=100.0, order=2):
    from scipy.signal import butter
    b, a = butter(order, cutoff_hz / (fs / 2.0), btype='low')
    return b.astype(float), a.astype(float)

class _BiquadLP:
    """One-channel 2nd-order IIR lowpass, DF-II-T.  ~150 ns/step on RPi 5."""
    __slots__ = ('b', 'a', 'z0', 'z1', '_inited')

    def __init__(self, b, a):
        self.b = b
        self.a = a
        self.z0 = 0.0
        self.z1 = 0.0
        self._inited = False

    def init_steady_state(self, x):

        self.z0 = (1.0 - self.b[0]) * x
        self.z1 = (1.0 - self.b[0] - self.b[1] + self.a[1]) * x
        self._inited = True

    def step(self, x):
        if not self._inited:
            self.init_steady_state(x)
        y = self.b[0] * x + self.z0
        self.z0 = self.b[1] * x - self.a[1] * y + self.z1
        self.z1 = self.b[2] * x - self.a[2] * y
        return y

# =====================================================================

# =====================================================================
class MotorOnlyDNN:
    """Predicts ``hip_torque_L/R`` from motor telemetry (no IMU).

    Public attributes mirror the IMU-fed DNN so that the main loop in
    ``RL_controller_torch.py`` can use a uniform interface:
        hip_torque_L, hip_torque_R
        L_p, L_d, R_p, R_d
        qHr_L, qHr_R
        input_angle_L_deg, ...
    """

    FEATURE_NAMES = [
        'pos_L_zm', 'pos_R_zm', 'rpm_L', 'rpm_R', 'fdL', 'fdR',
        'diff_pos', 'diff_pos_zm', 'diff_rpm', 'hp_pos_L', 'hp_pos_R', 'speed'
    ]
    DT = 0.01  # 100 Hz controller

    def __init__(self,
                 model_path: str | None = None,
                 sign_L: float = 1.0,
                 sign_R: float = 1.0):
        path = model_path or DEFAULT_MODEL_PATH
        if not os.path.exists(path):
            raise FileNotFoundError(
                f'MotorOnlyDNN checkpoint not found: {path}\n'
                f'  Distillation pipeline: Data for IMU Free/_imu_free_work/'
            )
        ckpt = torch.load(path, map_location='cpu', weights_only=False)

        self.mu = np.asarray(ckpt['mu'], dtype=np.float32)
        self.sd = np.asarray(ckpt['sd'], dtype=np.float32)
        self.history = int(MOTOR_HISTORY_OVERRIDE or ckpt['history'])
        feature_names = ckpt.get('feature_names', self.FEATURE_NAMES)
        self.n_feat = len(feature_names)

        model = _WideMLP3(
            n_in=int(ckpt['n_in']),
            n1=int(ckpt['n1']),
            n2=int(ckpt['n2']),
            n3=int(ckpt.get('n3', 128)),
        )

        sd_clean = {k: v for k, v in ckpt['state_dict'].items() if 'drop' not in k}
        model.load_state_dict(sd_clean, strict=True)
        model.eval()
        self.model = model
        self.ckpt_path = path
        self.ckpt_meta = {
            'arch': ckpt.get('arch', 'WideMLP3'),
            'n_in': int(ckpt['n_in']),
            'n1': int(ckpt['n1']),
            'n2': int(ckpt['n2']),
            'n3': int(ckpt.get('n3', 128)),
            'history': self.history,
        }

        # Per-channel causal LPs
        b_zm, a_zm = _butter2_coeffs(MOTOR_LP_ZM_CUTOFF_HZ, fs=1.0 / self.DT,
                                      order=MOTOR_LP_ORDER)
        b_hp, a_hp = _butter2_coeffs(MOTOR_LP_HP_CUTOFF_HZ, fs=1.0 / self.DT,
                                      order=MOTOR_LP_ORDER)
        self._lp_pos_L_zm = _BiquadLP(b_zm, a_zm)
        self._lp_pos_R_zm = _BiquadLP(b_zm, a_zm)
        self._lp_dpos_zm  = _BiquadLP(b_zm, a_zm)
        self._lp_pos_L_hp = _BiquadLP(b_hp, a_hp)
        self._lp_pos_R_hp = _BiquadLP(b_hp, a_hp)

        # Sliding history buffer
        self.hist = np.zeros((self.history, self.n_feat), dtype=np.float32)

        self._sign_L = 1.0 if sign_L >= 0 else -1.0
        self._sign_R = 1.0 if sign_R >= 0 else -1.0

        self._prev_pos_L = 0.0
        self._prev_pos_R = 0.0
        self._first_frame = True

        self.hip_torque_L = 0.0
        self.hip_torque_R = 0.0
        self.hip_torque_L_raw = 0.0
        self.hip_torque_R_raw = 0.0
        self.L_p = 0.0; self.L_d = 0.0
        self.R_p = 0.0; self.R_d = 0.0
        self.qHr_L = 0.0; self.qHr_R = 0.0
        self.dqTd_filtered_L = 0.0; self.dqTd_filtered_R = 0.0

        self.input_angle_L_deg = 0.0; self.input_angle_R_deg = 0.0
        self.input_vel_L_deg_s = 0.0; self.input_vel_R_deg_s = 0.0

    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    def update_signs(self, sign_L: float, sign_R: float) -> None:
        new_L = 1.0 if sign_L >= 0 else -1.0
        new_R = 1.0 if sign_R >= 0 else -1.0
        if new_L != self._sign_L or new_R != self._sign_R:

            # sample.
            self.reset()
        self._sign_L = new_L
        self._sign_R = new_R

    @property
    def sign_L(self): return self._sign_L
    @property
    def sign_R(self): return self._sign_R

    def reset(self) -> None:
        self.hist[:] = 0.0
        self._first_frame = True
        for f in (self._lp_pos_L_zm, self._lp_pos_R_zm, self._lp_dpos_zm,
                  self._lp_pos_L_hp, self._lp_pos_R_hp):
            f.z0 = 0.0; f.z1 = 0.0; f._inited = False

    # ------------------------------------------------------------------
    #  Inference (single frame)
    # ------------------------------------------------------------------
    def generate_assistance(self,
                            motor_pos_L_deg: float, motor_pos_R_deg: float,
                            motor_rpm_L: float, motor_rpm_R: float):

        pos_L = float(self._sign_L * motor_pos_L_deg)
        pos_R = float(self._sign_R * motor_pos_R_deg)
        rpm_L = float(self._sign_L * motor_rpm_L)
        rpm_R = float(self._sign_R * motor_rpm_R)

        if self._first_frame:
            self._prev_pos_L = pos_L
            self._prev_pos_R = pos_R
            self._first_frame = False

        fdL = (pos_L - self._prev_pos_L) / self.DT
        fdR = (pos_R - self._prev_pos_R) / self.DT
        self._prev_pos_L = pos_L; self._prev_pos_R = pos_R

        dpos = pos_L - pos_R
        drpm = rpm_L - rpm_R

        lp_L_zm = self._lp_pos_L_zm.step(pos_L)
        lp_R_zm = self._lp_pos_R_zm.step(pos_R)
        lp_d_zm = self._lp_dpos_zm.step(dpos)
        lp_L_hp = self._lp_pos_L_hp.step(pos_L)
        lp_R_hp = self._lp_pos_R_hp.step(pos_R)

        pos_L_zm = pos_L - lp_L_zm
        pos_R_zm = pos_R - lp_R_zm
        dpos_zm = dpos - lp_d_zm
        hp_pos_L = pos_L - lp_L_hp
        hp_pos_R = pos_R - lp_R_hp
        speed = math.sqrt(fdL * fdL + fdR * fdR)

        feat = np.array([
            pos_L_zm, pos_R_zm, rpm_L, rpm_R, fdL, fdR,
            dpos, dpos_zm, drpm, hp_pos_L, hp_pos_R, speed,
        ], dtype=np.float32)

        self.hist[:-1] = self.hist[1:]
        self.hist[-1] = feat

        x = (self.hist.reshape(-1) - self.mu) / self.sd
        with torch.no_grad():
            y = self.model(torch.from_numpy(x.astype(np.float32))).numpy()
        self.hip_torque_L = float(y[0])
        self.hip_torque_R = float(y[1])
        self.hip_torque_L_raw = self.hip_torque_L
        self.hip_torque_R_raw = self.hip_torque_R

        self.input_angle_L_deg = pos_L
        self.input_angle_R_deg = pos_R
        self.input_vel_L_deg_s = fdL
        self.input_vel_R_deg_s = fdR

        return (self.hip_torque_L, self.hip_torque_R,
                self.L_p, self.L_d, self.R_p, self.R_d)
