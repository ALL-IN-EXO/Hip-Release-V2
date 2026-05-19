#!/usr/bin/env python3

"""
RPi_Unified - 统一树莓派 RL 控制器入口
支持 DNN / LSTMNetwork / LSTMNetworkLegDcp / LSTMNetworkPD / PF-IMU / MyoAssist

用法:
  source ~/venvs/pytorch-env/bin/activate
  python RL_controller_torch.py --nn dnn
  python RL_controller_torch.py --nn lstm
  python RL_controller_torch.py --nn lstm_leg_dcp
  python RL_controller_torch.py --nn lstm_pd
  python RL_controller_torch.py --nn pf_imu
  python RL_controller_torch.py --nn myoassist_1966080  # NJIT MyoAssist ckpt-1966080
  python RL_controller_torch.py --nn myoassist_2293760  # NJIT MyoAssist ckpt-2293760

可选参数:
  --nn          算法类型:
                dnn / lstm / lstm_leg_dcp / lstm_pd / pf_imu /
                myoassist_1966080 / myoassist_2293760
                (默认 dnn)
  --tag         日志文件名标签 (默认按网络类型自动命名, 如 'dnn', 'lstm_leg_dcp')
  --dnn-model   仅 --nn dnn 时生效: 选择 DNN 权重文件。
                传文件名 (如 'Trained_model.pt') → 相对 ./models/dnn/ 解析;
                也可传相对/绝对路径; 不指定则用默认 'Trained_model3.pt'。
                (所有 ./models/dnn/*.pt 都是同一网络结构 18→128→64→2, 可互换)

示例:
  python RL_controller_torch.py --nn lstm_leg_dcp --tag outdoor_walk
  python RL_controller_torch.py --nn dnn --dnn-model Trained_model.pt

硬件接线:
  Pi TX (GPIO14) → Teensy RX8 (pin 34)
  Pi RX (GPIO15) ← Teensy TX8 (pin 35)
  记得共地。
"""

import os, serial, struct, time, csv, datetime, math, argparse, json
import numpy as np
import torch
from collections import deque

# ╔══════════════════════════════════════════════════════════════════╗

# ╚══════════════════════════════════════════════════════════════════╝

# 'myoassist_1966080' / 'myoassist_2293760'

_parser = argparse.ArgumentParser(description='RPi Unified RL Controller')
_parser.add_argument('--nn', choices=[
    'dnn', 'lstm', 'lstm_leg_dcp', 'lstm_pd', 'pf_imu',
    'myoassist_1966080', 'myoassist_2293760'
],
                     default='dnn', help='算法类型 (default: dnn)')
_parser.add_argument('--tag', type=str, default=None,
                     help='日志文件名标签 (默认按 --nn 类型自动命名)')
_parser.add_argument('--dnn-model', dest='dnn_model', type=str, default=None,
                     help="仅 --nn dnn 时生效: 选择 DNN 权重文件。传文件名 (相对 ./models/dnn/) "
                          "或相对/绝对路径; 不指定则用默认 Trained_model3.pt")
_parser.add_argument('--dnn-angle-zm', dest='dnn_angle_zm', type=int, choices=[0, 1], default=None,
                     help='仅 --nn dnn 时生效: DNN angle zero-mean 开关 (0/1)')
_parser.add_argument('--dnn-torque-zm', dest='dnn_torque_zm', type=int, choices=[0, 1], default=None,
                     help='仅 --nn dnn 时生效: DNN torque zero-mean 开关 (0/1)')
_args, _ = _parser.parse_known_args()
NN_TYPE = _args.nn

kp, kd = 50.0, 0.5 * np.sqrt(50)

DNN_MODEL_DIR     = './models/dnn'
DNN_MODEL_DEFAULT = 'Trained_model3.pt'
if _args.dnn_model:
    _dnn_m = _args.dnn_model

    if os.path.basename(_dnn_m) == _dnn_m:
        DNN_MODEL_PATH = DNN_MODEL_DIR + '/' + _dnn_m
    else:
        DNN_MODEL_PATH = _dnn_m
else:
    DNN_MODEL_PATH = DNN_MODEL_DIR + '/' + DNN_MODEL_DEFAULT

LSTM_MODEL_PATH = './models/lstm/end2end/walkv2_legdecp/max_exo.pt'

LSTM_PD_MODEL_PATH = './models/lstm/end2end/walkv2_pd/max_exo.pt'

MYOASSIST_MODEL_1966 = 'model_1966080.zip'
MYOASSIST_MODEL_2293 = 'model_2293760.zip'
MYOASSIST_TORQUE_MAX_NM = 15.0

CTRL_HZ = 100
dt_ms = 1000.0 / CTRL_HZ            # 10ms

motion_type = _args.tag if _args.tag else NN_TYPE

INVERT_IMU_SIGN = (NN_TYPE == 'dnn')

SER_DEV       = '/dev/ttyAMA0'
BAUDRATE      = 115200
TIMEOUT       = 0.01
PI_USE_BINARY = 1

import os as _os_dbg
DBG_PHASE1_RPI = (_os_dbg.environ.get("HIPEXO_DBG", "1") != "0")

_DBG_RPI_LAST_HEARTBEAT_TS = 0.0
_DBG_RPI_HEARTBEAT_PERIOD_S = 1.0
_DBG_RPI_CFG_FRAMES = 0
_DBG_RPI_IMU_FRAMES = 0
_DBG_RPI_OTHER_FRAMES = 0
_DBG_RPI_BAD_CKSUM = 0
_DBG_RPI_BAD_LEN = 0
_DBG_RPI_NO_HEADER_BYTES = 0
_DBG_RPI_PARSE_REJECT = 0

USE_FILTERED_FOR_DELAY = True
MAX_RUNTIME_DELAY_MS = 1000.0

BUF_SIZE = int(round(MAX_RUNTIME_DELAY_MS / dt_ms)) + 1

# Note:

DEFAULT_RUNTIME_DELAY_MS = {
    'dnn': 0.0,
    'lstm': 0.0,
    'lstm_leg_dcp': 100.0,
    'lstm_pd': 200.0,
    'pf_imu': 0.0,
    'myoassist_1966080': 0.0,
    'myoassist_2293760': 0.0,
}

SAVE_VERBOSE_LOG = True

ENABLE_ZERO_MEAN       = False
ZERO_MEAN_BUFFER_SIZE  = 200
ZERO_MEAN_WARMUP       = 100

DNN_TORQUE_ZERO_MEAN_ENABLE = False
DNN_TORQUE_ZERO_MEAN_WINDOW_S = 6.0
DNN_TORQUE_ZERO_MEAN_WARMUP_S = 2.0

LSTM_PD_ZERO_MEAN_ENABLE = True
LSTM_PD_ZERO_MEAN_WINDOW_S = 6.0
LSTM_PD_ZERO_MEAN_WARMUP_S = 2.0

if NN_TYPE == 'dnn':
    if _args.dnn_angle_zm is not None:
        ENABLE_ZERO_MEAN = bool(int(_args.dnn_angle_zm))
    if _args.dnn_torque_zm is not None:
        DNN_TORQUE_ZERO_MEAN_ENABLE = bool(int(_args.dnn_torque_zm))

USE_VELOCITY_FROM_DERIVATIVE  = False
DERIVATIVE_DT                 = 0.01
DERIVATIVE_SMOOTH_FILTER_NAME = None

# ╔══════════════════════════════════════════════════════════════════╗

# ╚══════════════════════════════════════════════════════════════════╝
FILTER_CONFIG_MODE = 'preset'

# ─────────────────────────────────────────────────────────────────────

#

#

#

#

#   ┌───────────────────────┬────────┬─────┬───────────────────────────┐

#   ├───────────────────────┼────────┼─────┼───────────────────────────┤

#   └───────────────────────┴────────┴─────┴───────────────────────────┘
#

# ─────────────────────────────────────────────────────────────────────

# 2026-05-14 (Juncheng):

INPUT_POS_FILTER_NAME  = "butter_6hz_2nd"
INPUT_VEL_FILTER_NAME  = "butter_6hz_2nd"
VEL_FILTER_NAME        = "butter_20hz_2nd"
REF_FILTER_NAME        = "butter_20hz_2nd"
TORQUE_FILTER_NAME     = None

FILTER_SAMPLE_RATE  = 100.0
VEL_FILTER_TYPE     = 'butterworth';  VEL_FILTER_CUTOFF    = 12.0;  VEL_FILTER_ORDER    = 2
REF_FILTER_TYPE     = 'butterworth';  REF_FILTER_CUTOFF    = 12.0;  REF_FILTER_ORDER    = 2
TORQUE_FILTER_TYPE  = 'butterworth';  TORQUE_FILTER_CUTOFF = 0.0;   TORQUE_FILTER_ORDER = 2

VEL_FILTER_B_CUSTOM    = np.array([0.0461, 0.0923, 0.0461])
VEL_FILTER_A_CUSTOM    = np.array([1.0, -1.3073, 0.4918])
REF_FILTER_B_CUSTOM    = np.array([0.0461, 0.0923, 0.0461])
REF_FILTER_A_CUSTOM    = np.array([1.0, -1.3073, 0.4918])
TORQUE_FILTER_B_CUSTOM = np.array([0.0461, 0.0923, 0.0461])
TORQUE_FILTER_A_CUSTOM = np.array([1.0, -1.3073, 0.4918])
TORQUE_FILTER_ENABLE_CUSTOM = False

# ╔══════════════════════════════════════════════════════════════════╗

# ╚══════════════════════════════════════════════════════════════════╝

    # experiment 2026-03-12: alternate ema. didn't beat current. left for reference.
    # alt = 0.9 * prev + 0.1 * x
LSTM_FILTER_B = np.array([0.0913, 0.1826, 0.0913])   # 20Hz
LSTM_FILTER_A = np.array([1.0, -0.9824, 0.3477])

NN_INTERNAL_FILTER_BYPASS_B = np.array([1.0], dtype=np.float64)
NN_INTERNAL_FILTER_BYPASS_A = np.array([1.0], dtype=np.float64)

UNIFIED_TORQUE_FILTER_ENABLE_DEFAULT = True
UNIFIED_TORQUE_FILTER_CODE_DEFAULT = 1      # 1=Butterworth
UNIFIED_TORQUE_FILTER_ORDER_DEFAULT = 2
UNIFIED_TORQUE_FILTER_CUTOFF_DEFAULT = 5.0

from filter_library import compute_iir_coeffs as _cic
LSTM_LEGDCP_FILTER_B, LSTM_LEGDCP_FILTER_A = _cic(5.0, 'butterworth', float(CTRL_HZ), 2)
del _cic

# ╔══════════════════════════════════════════════════════════════════╗

# ╚══════════════════════════════════════════════════════════════════╝

from filter_library import create_filter, compute_iir_coeffs, RECOMMENDED_FILTERS, IIRFilter

delay_buf_L = deque([0.0] * BUF_SIZE, maxlen=BUF_SIZE)
delay_buf_R = deque([0.0] * BUF_SIZE, maxlen=BUF_SIZE)

AUTO_TARGET_RATIO = 0.95
AUTO_UPDATE_INTERVAL_S = 1.0
AUTO_DWELL_S = 0.5

AUTO_DWELL_ADAPTIVE = False
AUTO_SCAN_HALF_RANGE_MS = 100.0
AUTO_SCAN_STEP_MS = 10.0
AUTO_MAX_STEP_MS = 40.0
AUTO_WINDOW_CYCLES = 6.0
AUTO_WINDOW_MIN_S = 8.0
AUTO_WINDOW_MAX_S = 8.0
AUTO_WINDOW_FALLBACK_S = 8.0
AUTO_VALID_MIN_MEAN_ABS_VEL_DPS = 8.0
AUTO_VALID_MIN_ABS_POWER_W = 2.0
AUTO_HIST_MARGIN_S = 2.0
AUTO_MAX_DELAY_S = MAX_RUNTIME_DELAY_MS / 1000.0
AUTO_HIST_FRAMES = int(round((AUTO_WINDOW_MAX_S + AUTO_MAX_DELAY_S + AUTO_HIST_MARGIN_S) * CTRL_HZ))

AUTO_PWR_USE_ANGLE_DIFF_VEL = True
AUTO_PWR_ANGLE_WRAP_DEG = 180.0

AUTO_OPT_METHOD_DEFAULT = 'grid'

AUTO_OBJ_LAMBDA = 20.0
AUTO_OBJ_MU = 1.0

AUTO_BO_MIN_SAMPLES = 3
AUTO_BO_HISTORY_MAX = 80
AUTO_BO_LENGTH_SCALE_MS = 35.0
AUTO_BO_SIGMA_F = 1.0
AUTO_BO_SIGMA_N = 0.25
AUTO_BO_JITTER = 1e-6
AUTO_BO_ACQ = 'ucb'            # 'ucb' | 'ei'
AUTO_BO_UCB_BETA = 2.0
AUTO_BO_EI_XI = 0.01

    # experiment 2026-03-12: alternate ema. didn't beat current. left for reference.
    # alt = 0.9 * prev + 0.1 * x
def load_network():
    """根据 NN_TYPE 加载对应的神经网络"""

    # 2026-04-08 sketch — different gain schedule. didn't ship.
    # gain = base * (1 + 0.1 * np.sin(t))
    if NN_TYPE == 'dnn':
        from networks.dnn import DNN
        if not os.path.exists(DNN_MODEL_PATH):
            print(f"\n[警告] DNN 模型文件不存在: {DNN_MODEL_PATH}")
            try:
                _avail = sorted(f for f in os.listdir(DNN_MODEL_DIR) if f.endswith('.pt'))
                print(f"        {DNN_MODEL_DIR}/ 下可用: {_avail}")
            except OSError:
                pass
        _is_default = (os.path.abspath(DNN_MODEL_PATH)
                       == os.path.abspath(DNN_MODEL_DIR + '/' + DNN_MODEL_DEFAULT))
        print(f"\n{'='*80}")
        print(f"加载 DNN 网络: {DNN_MODEL_PATH}" + ("  [默认 default]" if _is_default else "  [自定义 --dnn-model]"))
        print(f"kp={kp}, kd={kd}")
        print(f"{'='*80}")

        filter_params = _parse_dnn_filter_config()

        print(
            f"[DNN INPUT FILTERS — hardcoded, GUI cutoff has NO effect on these]\n"
            f"  input_pos_filter = {filter_params.get('input_pos_filter_type')}  "
            f"(b={filter_params.get('input_pos_filter_b')}, a={filter_params.get('input_pos_filter_a')})\n"
            f"  input_vel_filter = {filter_params.get('input_vel_filter_type')}  "
            f"(b={filter_params.get('input_vel_filter_b')}, a={filter_params.get('input_vel_filter_a')})"
        )

        return DNN(
            kp=kp, kd=kd,
            saved_policy_path=DNN_MODEL_PATH,
            use_velocity_from_derivative=USE_VELOCITY_FROM_DERIVATIVE,
            derivative_dt=DERIVATIVE_DT,
            derivative_smooth_filter_type=filter_params.get('derivative_smooth_filter_type'),
            derivative_smooth_filter_b=filter_params.get('derivative_smooth_filter_b'),
            derivative_smooth_filter_a=filter_params.get('derivative_smooth_filter_a'),
            input_pos_filter_type=filter_params.get('input_pos_filter_type'),
            input_pos_filter_b=filter_params.get('input_pos_filter_b'),
            input_pos_filter_a=filter_params.get('input_pos_filter_a'),
            input_vel_filter_type=filter_params.get('input_vel_filter_type'),
            input_vel_filter_b=filter_params.get('input_vel_filter_b'),
            input_vel_filter_a=filter_params.get('input_vel_filter_a'),
            vel_filter_type=filter_params.get('vel_filter_type'),
            vel_filter_b=filter_params.get('vel_filter_b'),
            vel_filter_a=filter_params.get('vel_filter_a'),
            ref_filter_type=filter_params.get('ref_filter_type'),
            ref_filter_b=filter_params.get('ref_filter_b'),
            ref_filter_a=filter_params.get('ref_filter_a'),

            torque_filter_type=None,
            torque_filter_b=None,
            torque_filter_a=None,
            torque_filter_enable=False,
            enable_zero_mean=ENABLE_ZERO_MEAN,
            zero_mean_buffer_size=ZERO_MEAN_BUFFER_SIZE,
            zero_mean_warmup=ZERO_MEAN_WARMUP,
        )

    elif NN_TYPE == 'lstm':
        from networks.lstm_network import LSTMNetwork
        print(f"\n{'='*80}")
        print(f"加载 LSTMNetwork: {LSTM_MODEL_PATH}")
        print(f"kp={kp}, kd={kd}")
        print(f"内部exo_filter: bypass(identity), 统一torque滤波在主循环配置")
        print(f"{'='*80}")

        nn_obj = LSTMNetwork(
            kp=kp, kd=kd,
            b=NN_INTERNAL_FILTER_BYPASS_B, a=NN_INTERNAL_FILTER_BYPASS_A,
        )
        nn_obj.load_saved_policy(torch.load(LSTM_MODEL_PATH, map_location=torch.device('cpu')))
        nn_obj.eval()
        print('[统一扭矩滤波] LSTM internal exo_filter bypassed (handled in main loop).')
        print('load parameters successfully!!')
        return nn_obj

    elif NN_TYPE == 'lstm_leg_dcp':
        from networks.lstm_leg_dcp import LSTMNetworkLegDcp
        print(f"\n{'='*80}")
        print(f"加载 LSTMNetworkLegDcp: {LSTM_MODEL_PATH}")
        print(f"kp={kp}, kd={kd}")
        print(f"内部exo_filter: bypass(identity), 统一torque滤波在主循环配置")
        print(f"{'='*80}")

        nn_obj = LSTMNetworkLegDcp(
            kp=kp, kd=kd,
            b=NN_INTERNAL_FILTER_BYPASS_B, a=NN_INTERNAL_FILTER_BYPASS_A,
        )
        nn_obj.load_saved_policy(torch.load(LSTM_MODEL_PATH, map_location=torch.device('cpu')))
        nn_obj.eval()
        print('[统一扭矩滤波] LSTM-LegDcp internal exo_filter bypassed (handled in main loop).')
        print('load parameters successfully!!')
        return nn_obj

    elif NN_TYPE == 'lstm_pd':
        from networks.lstm_pd import LSTMNetworkPD
        print(f"\n{'='*80}")
        print(f"加载 LSTMNetworkPD: {LSTM_PD_MODEL_PATH}")
        print(f"kp={kp}, kd={kd}")
        print(f"内部exo_filter: bypass(identity), 统一torque滤波在主循环配置")
        print(f"{'='*80}")

        nn_obj = LSTMNetworkPD(
            kp=kp, kd=kd,
            b=NN_INTERNAL_FILTER_BYPASS_B, a=NN_INTERNAL_FILTER_BYPASS_A,
        )
        nn_obj.load_saved_policy(torch.load(LSTM_PD_MODEL_PATH, map_location=torch.device('cpu')))
        nn_obj.eval()
        print('[统一扭矩滤波] LSTM-PD internal exo_filter bypassed (handled in main loop).')
        print('load parameters successfully!!')
        return nn_obj

    elif NN_TYPE == 'pf_imu':
        from networks.pf_imu import PFIMUController
        pf_profile_name = 'matlab_v17_guided_raw_online'
        pf_num_particles = 900
        pf_smooth_win = 1
        pf_use_auto_prior = False
        pf_prior_margin = 0.10
        pf_sigma_a = 0.20
        pf_sigma_qstar = 0.003
        pf_pswitch = 0.003
        print(f"\n{'='*80}")
        print(f"加载 PF-IMU 控制器 (非神经网络)")
        print(
            f"sample_rate={CTRL_HZ}Hz, profile={pf_profile_name}, "
            f"particles={pf_num_particles}, smooth={pf_smooth_win}, auto_prior={'ON' if pf_use_auto_prior else 'OFF'}"
        )
        print(f"内部exo_filter: bypass(identity), 统一torque滤波在主循环配置")
        print(f"{'='*80}")
        nn_obj = PFIMUController(
            sample_rate=float(CTRL_HZ),
            num_particles=pf_num_particles,
            tau_max=25.0,
            sigmaA=pf_sigma_a,
            sigmaQstar=pf_sigma_qstar,
            pSwitch=pf_pswitch,
            etaV=2.0,
            etaSign=2.0,
            use_robust_likelihood=True,
            vel_err_clip_deg_s=120.0,
            use_direction_side_penalty=True,
            etaSide=1.5,
            dqGuideDeadzoneDegS=8.0,
            use_guided_injection=True,
            guidedFrac=0.03,
            qstarGuideSepDeg=2.0,
            use_assistive_only_damping=False,
            dqDeadzoneDegS=5.0,
            use_torque_rate_limit=True,
            tauRateMax=80.0,
            smooth_angle_window=pf_smooth_win,
            smooth_velocity_window=pf_smooth_win,
            use_auto_qstar_prior=pf_use_auto_prior,
            prior_margin_ratio=pf_prior_margin,
            auto_prior_min_samples=200,
            auto_prior_update_interval_sec=0.50,
            auto_prior_hist_sec=120.0,
            compute_warn_ms=3.0,
        )
        print('[统一扭矩滤波] PF-IMU internal exo_filter bypassed (handled in main loop).')
        print('load parameters successfully!!')
        return nn_obj

    elif NN_TYPE in ('myoassist_1966080', 'myoassist_2293760'):
        from networks.myoassist import MyoAssistController
        root_dir = os.path.dirname(os.path.abspath(__file__))
        ckpt_name = MYOASSIST_MODEL_1966 if NN_TYPE == 'myoassist_1966080' else MYOASSIST_MODEL_2293
        candidates = [
            os.path.join(root_dir, 'models', 'njit', ckpt_name),
            os.path.join(root_dir, '..', 'Algorithm Reference', 'NJIT Reference', ckpt_name),
            os.path.join(root_dir, ckpt_name),
            os.path.join(root_dir, 'models', ckpt_name),
        ]
        model_path = None
        for p in candidates:
            if os.path.isfile(p):
                model_path = p
                break
        if model_path is None:
            raise FileNotFoundError(
                f"MyoAssist checkpoint not found for {NN_TYPE}. "
                f"Tried: {candidates}"
            )

        print(f"\n{'='*80}")
        print(f"加载 MyoAssist: {NN_TYPE}")
        print(f"checkpoint={model_path}")
        print(f"torque_max={MYOASSIST_TORQUE_MAX_NM:.1f} Nm")
        print(f"内部exo_filter: bypass(identity), 统一torque滤波在主循环配置")
        print(f"{'='*80}")
        nn_obj = MyoAssistController(
            model_path=model_path,
            max_torque_nm=MYOASSIST_TORQUE_MAX_NM,
            symmetric=True,
        )
        print('[统一扭矩滤波] MyoAssist internal exo_filter bypassed (handled in main loop).')
        print('load parameters successfully!!')
        return nn_obj

    else:
        raise ValueError(
            f"不支持的 NN_TYPE: {NN_TYPE}，应为 "
            f"'dnn', 'lstm', 'lstm_leg_dcp', 'lstm_pd', 'pf_imu', "
            f"'myoassist_1966080' 或 'myoassist_2293760'"
        )

def _parse_dnn_filter_config():
    """解析DNN专用的滤波器配置，返回参数字典"""
    params = {}

    derivative_smooth_filter_type = DERIVATIVE_SMOOTH_FILTER_NAME if USE_VELOCITY_FROM_DERIVATIVE else None
    params['derivative_smooth_filter_type'] = derivative_smooth_filter_type
    params['derivative_smooth_filter_b'] = None
    params['derivative_smooth_filter_a'] = None

    if FILTER_CONFIG_MODE == 'preset':
        print(f"[DNN滤波器] 预定义模式 (preset)")
        params['input_pos_filter_type'] = INPUT_POS_FILTER_NAME
        params['input_pos_filter_b'] = None
        params['input_pos_filter_a'] = None
        params['input_vel_filter_type'] = INPUT_VEL_FILTER_NAME
        params['input_vel_filter_b'] = None
        params['input_vel_filter_a'] = None
        params['vel_filter_type'] = VEL_FILTER_NAME
        params['vel_filter_b'] = None
        params['vel_filter_a'] = None
        params['ref_filter_type'] = REF_FILTER_NAME
        params['ref_filter_b'] = None
        params['ref_filter_a'] = None
        params['torque_filter_type'] = TORQUE_FILTER_NAME
        params['torque_filter_b'] = None
        params['torque_filter_a'] = None
        params['torque_filter_enable'] = (TORQUE_FILTER_NAME is not None)

    elif FILTER_CONFIG_MODE == 'custom':
        print(f"[DNN滤波器] 自定义截止频率模式 (custom)")
        vel_b, vel_a = compute_iir_coeffs(VEL_FILTER_CUTOFF, VEL_FILTER_TYPE, FILTER_SAMPLE_RATE, VEL_FILTER_ORDER)
        ref_b, ref_a = compute_iir_coeffs(REF_FILTER_CUTOFF, REF_FILTER_TYPE, FILTER_SAMPLE_RATE, REF_FILTER_ORDER)

        params['input_pos_filter_type'] = None
        params['input_pos_filter_b'] = None
        params['input_pos_filter_a'] = None
        params['input_vel_filter_type'] = None
        params['input_vel_filter_b'] = None
        params['input_vel_filter_a'] = None
        params['vel_filter_type'] = None
        params['vel_filter_b'] = vel_b
        params['vel_filter_a'] = vel_a
        params['ref_filter_type'] = None
        params['ref_filter_b'] = ref_b
        params['ref_filter_a'] = ref_a

        if TORQUE_FILTER_CUTOFF > 0:
            torque_b, torque_a = compute_iir_coeffs(TORQUE_FILTER_CUTOFF, TORQUE_FILTER_TYPE, FILTER_SAMPLE_RATE, TORQUE_FILTER_ORDER)
            params['torque_filter_type'] = None
            params['torque_filter_b'] = torque_b
            params['torque_filter_a'] = torque_a
            params['torque_filter_enable'] = True
        else:
            params['torque_filter_type'] = None
            params['torque_filter_b'] = None
            params['torque_filter_a'] = None
            params['torque_filter_enable'] = False

    elif FILTER_CONFIG_MODE == 'coeffs':
        print(f"[DNN滤波器] 自定义系数模式 (coeffs)")
        params['input_pos_filter_type'] = None
        params['input_pos_filter_b'] = None
        params['input_pos_filter_a'] = None
        params['input_vel_filter_type'] = None
        params['input_vel_filter_b'] = None
        params['input_vel_filter_a'] = None
        params['vel_filter_type'] = None
        params['vel_filter_b'] = VEL_FILTER_B_CUSTOM
        params['vel_filter_a'] = VEL_FILTER_A_CUSTOM
        params['ref_filter_type'] = None
        params['ref_filter_b'] = REF_FILTER_B_CUSTOM
        params['ref_filter_a'] = REF_FILTER_A_CUSTOM
        params['torque_filter_type'] = None
        params['torque_filter_b'] = TORQUE_FILTER_B_CUSTOM if TORQUE_FILTER_ENABLE_CUSTOM else None
        params['torque_filter_a'] = TORQUE_FILTER_A_CUSTOM if TORQUE_FILTER_ENABLE_CUSTOM else None
        params['torque_filter_enable'] = TORQUE_FILTER_ENABLE_CUSTOM

    else:
        raise ValueError(f"不支持的配置模式: {FILTER_CONFIG_MODE}")

    return params

dnn = load_network()

IMU_FREE_STATE_FILE = os.path.expanduser('~/.hipexo_imu_free.json')
IMU_FREE_POLL_INTERVAL = 50

imu_free_dnn = None
imu_free_enabled = False
imu_free_sign_L = 1.0
imu_free_sign_R = 1.0
imu_free_last_mtime = -1.0
imu_free_warned_no_motor = False

if NN_TYPE == 'dnn':
    try:
        from networks.motor_only import MotorOnlyDNN
        imu_free_dnn = MotorOnlyDNN(sign_L=imu_free_sign_L, sign_R=imu_free_sign_R)
        print(f"\n[IMU-Free] companion model loaded: "
              f"{os.path.basename(imu_free_dnn.ckpt_path)}  "
              f"arch={imu_free_dnn.ckpt_meta['arch']}  "
              f"history={imu_free_dnn.history}  "
              f"feature_dim={imu_free_dnn.ckpt_meta['n_in']}\n"
              f"[IMU-Free] state file: {IMU_FREE_STATE_FILE} "
              f"(GUI writes here; OFF by default)")
    except Exception as _e:
        print(f"[IMU-Free] WARNING: could not load MotorOnlyDNN ({_e}). "
              f"IMU-Free toggle will be ignored.")
        imu_free_dnn = None

def _refresh_imu_free_state():
    """Re-read ~/.hipexo_imu_free.json if mtime changed. Call every
    IMU_FREE_POLL_INTERVAL frames. Silently leaves state unchanged on
    missing-file / parse-error so the controller never blocks on this.
    """
    global imu_free_enabled, imu_free_sign_L, imu_free_sign_R, imu_free_last_mtime
    if imu_free_dnn is None:
        return
    try:
        st = os.stat(IMU_FREE_STATE_FILE)
    except OSError:

        if imu_free_last_mtime != 0.0:
            imu_free_enabled = False
            imu_free_last_mtime = 0.0
        return
    if st.st_mtime == imu_free_last_mtime:
        return
    imu_free_last_mtime = st.st_mtime
    try:
        with open(IMU_FREE_STATE_FILE, 'r') as _f:
            d = json.load(_f)
        new_enabled = bool(int(d.get('enabled', 0)))
        new_sL = 1.0 if float(d.get('sign_L', 1.0)) >= 0 else -1.0
        new_sR = 1.0 if float(d.get('sign_R', 1.0)) >= 0 else -1.0
    except (json.JSONDecodeError, ValueError, OSError, TypeError) as _e:
        print(f"[IMU-Free] state file parse error: {_e} — ignoring")
        return
    changed_enabled = (new_enabled != imu_free_enabled)
    changed_signs = (new_sL != imu_free_sign_L or new_sR != imu_free_sign_R)
    imu_free_enabled = new_enabled
    imu_free_sign_L = new_sL
    imu_free_sign_R = new_sR
    if changed_signs:
        imu_free_dnn.update_signs(imu_free_sign_L, imu_free_sign_R)
    if changed_enabled and imu_free_enabled:

        imu_free_dnn.reset()
    if changed_enabled or changed_signs:
        print(f"[IMU-Free] state updated: enabled={imu_free_enabled} "
              f"sign_L={int(imu_free_sign_L):+d} sign_R={int(imu_free_sign_R):+d}")

_RL_ACTIVE_MODEL_STATE_FILE = os.path.expanduser('~/.hipexo_active_model')
try:
    if NN_TYPE == 'dnn':
        with open(_RL_ACTIVE_MODEL_STATE_FILE, 'w') as _amf:
            _amf.write(os.path.basename(DNN_MODEL_PATH) + '\n')
    elif os.path.exists(_RL_ACTIVE_MODEL_STATE_FILE):
        os.remove(_RL_ACTIVE_MODEL_STATE_FILE)
except OSError as _amf_err:
    print(f"[警告] 无法写入活动模型状态文件 {_RL_ACTIVE_MODEL_STATE_FILE}: {_amf_err}")

L_Ctl, R_Ctl = 1.0, 1.0
kcontrol = 0.1

ts = datetime.datetime.now()
os.makedirs('./output', exist_ok=True)
root = './output/PI5_' + motion_type + '-'
logf = root + ts.strftime('%Y%m%d-%H%M%S') + '.csv'

csv_header = [
    'Time_ms', 'imu_LTx', 'imu_RTx', 'imu_Lvel', 'imu_Rvel',
    'filt_input_LTx', 'filt_input_RTx', 'filt_input_Lvel', 'filt_input_Rvel',
    'filt_dqTd_L_degs', 'filt_dqTd_R_degs',
    'teensy_t_cs_u16', 'teensy_t_s_unwrapped',
    'auto_eval_Lvel', 'auto_eval_Rvel', 'auto_vel_source',
    'sync_sample_id', 'sync_LTx', 'sync_RTx', 'sync_Lvel', 'sync_Rvel',
    'sync_ctrl_pwr_L', 'sync_ctrl_pwr_R',
    'L_command_actuator', 'R_command_actuator',

    'L_cmd_post_clamp', 'R_cmd_post_clamp',
    'max_torque_clamp_Nm', 'clamp_active_L', 'clamp_active_R',

    'auto_scale_enable', 'auto_scale_target_Nm', 'auto_scale_last_peak_Nm',
    'raw_LExoTorque', 'raw_RExoTorque',
    'filtered_LExoTorque', 'filtered_RExoTorque',
    'pd_zm_bias_L', 'pd_zm_bias_R',
    'torque_zm_mode', 'dnn_angle_zm_enable', 'dnn_torque_zm_enable',
    'L_P', 'L_D', 'R_P', 'R_D',
    'scale_runtime', 'torque_delay_ms_L', 'torque_delay_ms_R',
    'auto_opt_method', 'auto_delay_enable',
    'auto_motion_valid_L', 'auto_motion_valid_R',
    'auto_ratio_L', 'auto_ratio_R',
    'auto_pos_per_s_L', 'auto_pos_per_s_R',
    'auto_neg_per_s_L', 'auto_neg_per_s_R',
    'auto_best_delay_ms_L', 'auto_best_delay_ms_R',
    'auto_window_s', 'auto_gait_freq_hz_hz',
    'pf_compute_ms', 'pf_compute_p95_ms', 'pf_overrun_count', 'pf_exception_count',
    'pf_ess_L', 'pf_ess_R', 'pf_conf_L', 'pf_conf_R',
    'pf_mode_prob_high_L', 'pf_mode_prob_high_R',

    'motor_pos_L_deg', 'motor_pos_R_deg',
    'motor_rpm_L', 'motor_rpm_R',
    'motor_cur_L_A', 'motor_cur_R_A',
    'motor_telem_pos_valid', 'motor_telem_rpm_valid', 'motor_telem_cur_valid',
    'motor_telem_t_cs',
    'tag',
]

def cksum8(buf: bytes) -> int:
    return sum(buf) & 0xFF

RPI_PT_MAGIC = (0x52, 0x4C)   # 'R''L'
RPI_PT_VERSION = 0x01
RPI_PT_CMD_APPLY = 0x01
RPI_FILTER_TYPE_MAP = {
    1: 'butterworth',
    2: 'bessel',
    3: 'chebyshev2',
}
RPI_FILTER_TYPE_REV = {v: k for k, v in RPI_FILTER_TYPE_MAP.items()}
RPI_FILTER_EN_VEL    = 0x01
RPI_FILTER_EN_REF    = 0x02
RPI_FILTER_EN_TORQUE = 0x04

# bit0: auto_delay_enable

RPI_AUTO_FLAG_ENABLE         = 0x01
RPI_AUTO_FLAG_MOTION_VALID_L = 0x02
RPI_AUTO_FLAG_MOTION_VALID_R = 0x04
RPI_AUTO_FLAG_METHOD_BO      = 0x08

NN_TYPE_CODE = {
    'dnn': 0,
    'lstm': 1,
    'lstm_leg_dcp': 2,
    'lstm_pd': 3,
    'pf_imu': 4,
    'myoassist_1966080': 5,
    'myoassist_2293760': 6,
}

STATUS_SEND_INTERVAL = 50

class IdentityFilter:
    def filter(self, x):
        return x

def build_unified_torque_filters(filter_code, cutoff_hz, filter_order, enable_torque):
    """
    Build the unified torque filters used by all NN types in main loop.
    Returns: (left_filter, right_filter, used_filter_code, used_cutoff_hz, used_order, used_enable)
    """
    if not enable_torque:
        return IdentityFilter(), IdentityFilter(), int(filter_code), float(cutoff_hz), int(filter_order), False

    code = int(filter_code)
    order = max(1, min(6, int(filter_order)))
    cutoff = float(cutoff_hz)
    filter_type = RPI_FILTER_TYPE_MAP.get(code)
    if filter_type is None:
        code = UNIFIED_TORQUE_FILTER_CODE_DEFAULT
        filter_type = RPI_FILTER_TYPE_MAP[code]

    cutoff = max(0.5, min(float(CTRL_HZ) * 0.45, cutoff))
    try:
        b, a = compute_iir_coeffs(cutoff, filter_type, float(CTRL_HZ), order)
        return IIRFilter(b=b, a=a), IIRFilter(b=b, a=a), code, cutoff, order, True
    except Exception as exc:
        print(f"[统一扭矩滤波] rebuild failed ({exc}), fallback to default 5Hz Butterworth 2nd")
        code = UNIFIED_TORQUE_FILTER_CODE_DEFAULT
        order = UNIFIED_TORQUE_FILTER_ORDER_DEFAULT
        cutoff = UNIFIED_TORQUE_FILTER_CUTOFF_DEFAULT
        b, a = compute_iir_coeffs(cutoff, RPI_FILTER_TYPE_MAP[code], float(CTRL_HZ), order)
        return IIRFilter(b=b, a=a), IIRFilter(b=b, a=a), code, cutoff, order, True

def estimate_gait_freq_hz_hz(angle_hist: np.ndarray, fs: float) -> float:
    """
    Estimate gait frequency from hip angle autocorrelation.
    Returns 0.0 if insufficient signal quality.
    """
    x = np.asarray(angle_hist, dtype=np.float32)
    if x.size < int(2.0 * fs):
        return 0.0
    if not np.all(np.isfinite(x)):
        return 0.0
    x = x - float(np.mean(x))
    if float(np.std(x)) < 1.0:
        return 0.0

    ac = np.correlate(x, x, mode='full')[x.size - 1:]
    if ac.size < 8:
        return 0.0
    ac[0] = 0.0

    lag_min = max(1, int(round(fs / 3.0)))
    lag_max = min(ac.size - 1, int(round(fs / 0.3)))
    if lag_max <= lag_min:
        return 0.0

    seg = ac[lag_min:lag_max + 1]
    k = int(np.argmax(seg))
    lag = lag_min + k
    if lag <= 0 or ac[lag] <= 0:
        return 0.0

    freq = float(fs / lag)
    if freq < 0.3 or freq > 3.0:
        return 0.0
    return freq

def auto_window_seconds(gait_freq_hz_hz: float) -> float:
    if gait_freq_hz_hz > 0.0:
        t_win = AUTO_WINDOW_CYCLES / gait_freq_hz_hz
    else:
        t_win = AUTO_WINDOW_FALLBACK_S
    return float(max(AUTO_WINDOW_MIN_S, min(AUTO_WINDOW_MAX_S, t_win)))

def _finite_diff_vel_deg_s(cur_ang_deg: float, prev_ang_deg: float, fs_hz: float,
                           wrap_deg: float = 180.0) -> float:
    """
    Angular finite difference with wrap protection.
    Example (wrap_deg=180): if angle jumps from +179 to -179 deg, delta is +2 deg.
    """
    d = float(cur_ang_deg) - float(prev_ang_deg)
    period = 2.0 * float(wrap_deg)
    if period > 0.0:
        while d > float(wrap_deg):
            d -= period
        while d < -float(wrap_deg):
            d += period
    return d * float(fs_hz)

def compute_leg_power_metrics(tau_src: np.ndarray, vel_dps: np.ndarray, delay_frames: int,
                              window_frames: int, scale: float):
    """
    Evaluate one leg under a candidate delay.
    tau_src: torque source before delay (Nm), same stream used by delay buffer.
    vel_dps: angular velocity (deg/s).
    """
    n = int(min(len(tau_src), len(vel_dps)))
    if n < 8:
        return None

    start = max(0, n - int(window_frames))
    idx = np.arange(start, n, dtype=np.int32)
    src_idx = idx - int(delay_frames)
    valid = src_idx >= 0
    if not np.any(valid):
        return None

    idx = idx[valid]
    src_idx = src_idx[valid]
    tau = tau_src[src_idx] * float(scale)
    vel = vel_dps[idx]
    power = tau * vel * (np.pi / 180.0)

    if power.size < 8:
        return None

    pos = power[power > 0.0]
    neg = power[power < 0.0]

    t_total = float(power.size) / float(CTRL_HZ)
    if t_total <= 1e-6:
        return None

    w_pos = float(np.sum(pos)) / float(CTRL_HZ)
    w_neg_abs = float(np.sum(np.abs(neg))) / float(CTRL_HZ)
    w_tot = w_pos + w_neg_abs
    ratio = (w_pos / w_tot) if w_tot > 1e-9 else 0.0
    pos_per_s = w_pos / t_total
    neg_per_s = -w_neg_abs / t_total
    abs_power_per_s = w_tot / t_total
    mean_abs_vel = float(np.mean(np.abs(vel)))

    return {
        'ratio': ratio,
        'pos_per_s': pos_per_s,
        'neg_per_s': neg_per_s,
        'abs_power_per_s': abs_power_per_s,
        'mean_abs_vel': mean_abs_vel,
    }

def evaluate_delay_candidate_leg(delay_ms: float, tau_src: np.ndarray,
                                 vel: np.ndarray, window_frames: int):
    """
    Evaluate one leg under a candidate delay. scale is fixed to 1.0 — ratio is
    scale-invariant, and pos_per_s ordering between candidates at the same scale
    is also scale-invariant, so per-leg selection is unaffected. Display scaling
    is applied by the caller (runtime_scale * pos_per_s).
    """
    d_frames = int(round(float(delay_ms) / dt_ms))
    m = compute_leg_power_metrics(tau_src, vel, d_frames, window_frames, 1.0)
    if m is None:
        return None
    return {
        'delay_ms': float(delay_ms),
        'ratio': float(m['ratio']),
        'pos_per_s': float(m['pos_per_s']),
        'neg_per_s': float(m['neg_per_s']),
        'abs_power_per_s': float(m['abs_power_per_s']),
        'mean_abs_vel': float(m['mean_abs_vel']),
    }

def pick_best_delay_candidate(candidates, current_delay_ms: float, target_ratio: float):
    if not candidates:
        return None

    feasible = [c for c in candidates if c['ratio'] >= float(target_ratio)]
    if feasible:
        return max(
            feasible,
            key=lambda c: (c['pos_per_s'], c['ratio'], -abs(c['delay_ms'] - current_delay_ms))
        )
    return max(
        candidates,
        key=lambda c: (c['ratio'], c['pos_per_s'], -abs(c['delay_ms'] - current_delay_ms))
    )

def auto_objective_from_eval(ev: dict) -> float:
    """Scalar objective used by auto-delay optimizer (scale-invariant, before runtime_scale display)."""
    if ev is None:
        return -1e9
    ratio = float(ev.get('ratio', 0.0))
    pos_per_s = float(ev.get('pos_per_s', 0.0))
    neg_per_s = float(ev.get('neg_per_s', 0.0))
    penalty_ratio = max(0.0, AUTO_TARGET_RATIO - ratio)
    return pos_per_s - AUTO_OBJ_LAMBDA * (penalty_ratio ** 2) - AUTO_OBJ_MU * abs(neg_per_s)

def _norm_pdf(z: np.ndarray) -> np.ndarray:
    return np.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)

def _norm_cdf(z: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))

def _rbf_kernel_1d(x1: np.ndarray, x2: np.ndarray, length_scale: float, sigma_f: float) -> np.ndarray:
    d = (x1[:, None] - x2[None, :]) / max(1e-6, float(length_scale))
    return (float(sigma_f) ** 2) * np.exp(-0.5 * d * d)

def gp_predict_1d(x_obs: np.ndarray, y_obs: np.ndarray, x_query: np.ndarray):
    """
    Lightweight 1D GP prediction with RBF kernel.
    Returns (mu, std) at query points, or (None, None) on numerical failure.
    """
    if x_obs.size < 1 or y_obs.size < 1 or x_query.size < 1:
        return None, None

    y_mean = float(np.mean(y_obs))
    y_std = float(np.std(y_obs))
    y_scale = y_std if y_std > 1e-6 else 1.0
    y_n = (y_obs - y_mean) / y_scale

    k_xx = _rbf_kernel_1d(
        x_obs, x_obs,
        length_scale=AUTO_BO_LENGTH_SCALE_MS,
        sigma_f=AUTO_BO_SIGMA_F
    )
    k_xx += (AUTO_BO_SIGMA_N ** 2 + AUTO_BO_JITTER) * np.eye(x_obs.size, dtype=np.float64)

    try:
        l = np.linalg.cholesky(k_xx)
        alpha = np.linalg.solve(l.T, np.linalg.solve(l, y_n))
        k_xs = _rbf_kernel_1d(
            x_obs, x_query,
            length_scale=AUTO_BO_LENGTH_SCALE_MS,
            sigma_f=AUTO_BO_SIGMA_F
        )
        mu_n = k_xs.T @ alpha
        v = np.linalg.solve(l, k_xs)
        var_n = (AUTO_BO_SIGMA_F ** 2) - np.sum(v * v, axis=0)
        var_n = np.maximum(var_n, 1e-12)
    except np.linalg.LinAlgError:
        return None, None

    mu = y_mean + y_scale * mu_n
    std = y_scale * np.sqrt(var_n)
    return mu.astype(np.float64), std.astype(np.float64)

def propose_bo_delay_candidate(history_x, history_y, current_delay_ms: float,
                               d_lo: float, d_hi: float, step_ms: float) -> float:
    """
    Propose next delay (ms) by 1D BO over local bounds [d_lo, d_hi].
    Falls back to deterministic seeding when history is short.
    """
    x_query = np.arange(d_lo, d_hi + 0.5 * step_ms, step_ms, dtype=np.float64)
    if x_query.size == 0:
        return float(current_delay_ms)

    x_obs = np.asarray(history_x, dtype=np.float64)
    y_obs = np.asarray(history_y, dtype=np.float64)

    if x_obs.size < AUTO_BO_MIN_SAMPLES:
        span = max(step_ms, 0.5 * (d_hi - d_lo))
        seed_offsets = np.array([0.0, +0.5 * span, -0.5 * span, +span, -span], dtype=np.float64)
        sampled = set(np.round(x_obs / max(step_ms, 1e-6)).astype(np.int64).tolist())
        for off in seed_offsets:
            cand = float(np.clip(current_delay_ms + off, d_lo, d_hi))
            cand_bin = int(round(cand / max(step_ms, 1e-6)))
            if cand_bin not in sampled:
                return cand
        return float(np.clip(current_delay_ms, d_lo, d_hi))

    mu, std = gp_predict_1d(x_obs, y_obs, x_query)
    if mu is None or std is None:
        return float(np.clip(current_delay_ms, d_lo, d_hi))

    if AUTO_BO_ACQ == 'ei':
        y_best = float(np.max(y_obs))
        imp = mu - y_best - AUTO_BO_EI_XI
        z = np.zeros_like(imp)
        nz = std > 1e-12
        z[nz] = imp[nz] / std[nz]
        ei = np.zeros_like(imp)
        if np.any(nz):
            ei[nz] = imp[nz] * _norm_cdf(z[nz]) + std[nz] * _norm_pdf(z[nz])
        acq = ei
    else:
        acq = mu + AUTO_BO_UCB_BETA * std

    best_idx = int(np.argmax(acq))
    return float(x_query[best_idx])

def make_bo_state():
    return {
        'x': deque(maxlen=AUTO_BO_HISTORY_MAX),
        'y': deque(maxlen=AUTO_BO_HISTORY_MAX),
    }

def reset_bo_state(state: dict):
    state['x'].clear()
    state['y'].clear()

def bo_record_sample(state: dict, delay_ms: float, objective: float):
    if not (math.isfinite(delay_ms) and math.isfinite(objective)):
        return
    state['x'].append(float(delay_ms))
    state['y'].append(float(objective))

def parse_runtime_cfg(payload: bytes):
    """Parse GUI passthrough payload (40B). Returns dict or None."""
    global _DBG_RPI_PARSE_REJECT
    if len(payload) < 20:
        if DBG_PHASE1_RPI:
            _DBG_RPI_PARSE_REJECT += 1
            print(f"[RPi DBG parse_cfg] REJECT short payload len={len(payload)} (need >=20)", flush=True)
        return None
    if payload[0] != RPI_PT_MAGIC[0] or payload[1] != RPI_PT_MAGIC[1]:
        if DBG_PHASE1_RPI:
            _DBG_RPI_PARSE_REJECT += 1
            print(
                f"[RPi DBG parse_cfg] REJECT bad magic {payload[0]:02X}{payload[1]:02X} "
                f"(need {RPI_PT_MAGIC[0]:02X}{RPI_PT_MAGIC[1]:02X})",
                flush=True,
            )
        return None
    if payload[2] != RPI_PT_VERSION or payload[3] != RPI_PT_CMD_APPLY:
        if DBG_PHASE1_RPI:
            _DBG_RPI_PARSE_REJECT += 1
            print(
                f"[RPi DBG parse_cfg] REJECT bad version/cmd v={payload[2]:02X} cmd={payload[3]:02X} "
                f"(need v={RPI_PT_VERSION:02X} cmd={RPI_PT_CMD_APPLY:02X})",
                flush=True,
            )
        return None

    filter_code = int(payload[4])
    filter_order = int(payload[5]) if payload[5] > 0 else 2
    filter_en_mask = int(payload[6]) if len(payload) > 6 else (RPI_FILTER_EN_VEL | RPI_FILTER_EN_REF)
    scale = float(struct.unpack_from('<f', payload, 8)[0])
    delay_ms = float(struct.unpack_from('<f', payload, 12)[0])
    cutoff_hz = float(struct.unpack_from('<f', payload, 16)[0])
    auto_flags = int(payload[20]) if len(payload) > 20 else 0

    if not math.isfinite(scale) or not math.isfinite(delay_ms) or not math.isfinite(cutoff_hz):
        if DBG_PHASE1_RPI:
            _DBG_RPI_PARSE_REJECT += 1
            print(
                f"[RPi DBG parse_cfg] REJECT non-finite floats scale={scale} delay={delay_ms} cutoff={cutoff_hz}",
                flush=True,
            )
        return None

    if cutoff_hz <= 0.0:
        if DBG_PHASE1_RPI:
            _DBG_RPI_PARSE_REJECT += 1
            print(f"[RPi DBG parse_cfg] REJECT cutoff<=0: {cutoff_hz}", flush=True)
        return None

    scale = max(0.0, min(20.0, scale))
    delay_ms = max(0.0, min(MAX_RUNTIME_DELAY_MS, delay_ms))
    cutoff_hz = float(cutoff_hz)
    filter_order = max(1, min(6, filter_order))

    enable_vr = bool(filter_en_mask & (RPI_FILTER_EN_VEL | RPI_FILTER_EN_REF))

    auto_scale_flags = int(payload[21]) if len(payload) > 21 else 0
    if len(payload) >= 26:
        auto_scale_target = float(struct.unpack_from('<f', payload, 22)[0])
        if not math.isfinite(auto_scale_target) or auto_scale_target < 0.0:
            auto_scale_target = 0.0
        auto_scale_target = min(auto_scale_target, 30.0)
    else:
        auto_scale_target = 0.0
    parsed = {
        "filter_code": filter_code,
        "filter_order": filter_order,
        "scale": scale,
        "delay_ms": delay_ms,
        "cutoff_hz": cutoff_hz,
        "enable_vel": enable_vr,
        "enable_ref": enable_vr,
        "enable_torque": bool(filter_en_mask & RPI_FILTER_EN_TORQUE),
        "auto_delay_enable": bool(auto_flags & RPI_AUTO_FLAG_ENABLE),
        "auto_method": "bo" if (auto_flags & RPI_AUTO_FLAG_METHOD_BO) else "grid",
        "auto_scale_enable": bool(auto_scale_flags & 0x01),
        "auto_scale_metric": "rms" if (auto_scale_flags & 0x02) else "peak",
        "auto_scale_target_Nm": auto_scale_target,
    }
    if DBG_PHASE1_RPI:
        print(
            f"[RPi DBG parse_cfg] ACCEPT scale={parsed['scale']:.3f} delay={parsed['delay_ms']:.1f}ms "
            f"cutoff={parsed['cutoff_hz']:.2f}Hz code={parsed['filter_code']} order={parsed['filter_order']} "
            f"vr={int(parsed['enable_vel'])} torque={int(parsed['enable_torque'])} "
            f"auto={int(parsed['auto_delay_enable'])}/{parsed['auto_method']}",
            flush=True,
        )
    return parsed

def apply_runtime_filter_to_dnn(dnn_obj, filter_code, cutoff_hz, filter_order, enable_vel, enable_ref, enable_torque):
    """Rebuild runtime filters (仅DNN模式有效).

    2026-05-14 (Juncheng): vel_filter / ref_filter are now LOCKED to the startup
    presets VEL_FILTER_NAME / REF_FILTER_NAME (see §197-216). The GUI "Filter
    Cutoff (Hz)" slider only affects the unified torque filter (handled in
    build_unified_torque_filters in the main loop). The 4 lines that used to
    rebuild dnn_obj.left/right_vel_filter and left/right_ref_filter from the
    runtime cfg have been removed.

    To restore GUI control over vel/ref (i.e. let the cutoff slider rebuild
    them again), re-add inside the try block:

        kwargs = dict(cutoff=float(cutoff_hz), order=int(filter_order),
                      filter_type=filter_type, sample_rate=float(CTRL_HZ))
        dnn_obj.left_vel_filter  = create_filter(**kwargs) if enable_vel else IdentityFilter()
        dnn_obj.right_vel_filter = create_filter(**kwargs) if enable_vel else IdentityFilter()
        dnn_obj.left_ref_filter  = create_filter(**kwargs) if enable_ref else IdentityFilter()
        dnn_obj.right_ref_filter = create_filter(**kwargs) if enable_ref else IdentityFilter()
    """
    if NN_TYPE != 'dnn':
        return False

    filter_type = RPI_FILTER_TYPE_MAP.get(filter_code)
    if filter_type is None:
        print(f"[RPi CFG] Unknown filter code: {filter_code}")
        return False

    try:

        dnn_obj.torque_filter_enable = False
        dnn_obj.left_torque_filter = None
        dnn_obj.right_torque_filter = None
    except Exception as exc:
        print(f"[RPi CFG] Failed: {exc}")
        return False

    # legacy fallback (pre-v2). don't enable in production.
    # return raw_input
    print(
        f"[RPi CFG] DNN runtime cfg: torque {filter_type} {cutoff_hz:.2f}Hz order={filter_order} "
        f"(vel/ref filters LOCKED to startup presets, see §197-216)"
    )
    return True

def apply_runtime_filter_to_pf_imu(nn_obj, filter_code, cutoff_hz, filter_order, enable_vel, enable_ref):
    """Rebuild runtime input filters for PF-IMU (angle + velocity channels)."""
    if NN_TYPE != 'pf_imu':
        return False

    filter_type = RPI_FILTER_TYPE_MAP.get(filter_code)
    if filter_type is None:
        print(f"[RPi CFG] Unknown filter code: {filter_code}")
        return False

    kwargs = dict(
        cutoff=float(cutoff_hz),
        order=int(filter_order),
        filter_type=filter_type,
        sample_rate=float(CTRL_HZ),
    )
    try:
        pos_on = bool(enable_ref)
        vel_on = bool(enable_vel)
        nn_obj.left_input_pos_filter = create_filter(**kwargs) if pos_on else IdentityFilter()
        nn_obj.right_input_pos_filter = create_filter(**kwargs) if pos_on else IdentityFilter()
        nn_obj.left_input_vel_filter = create_filter(**kwargs) if vel_on else IdentityFilter()
        nn_obj.right_input_vel_filter = create_filter(**kwargs) if vel_on else IdentityFilter()
    except Exception as exc:
        print(f"[RPi CFG] PF-IMU input filter rebuild failed: {exc}")
        return False

    print(
        f"[RPi CFG] PF-IMU input filter: {filter_type} {cutoff_hz:.2f}Hz order={filter_order} "
        f"(pos={'ON' if pos_on else 'OFF'}, vel={'ON' if vel_on else 'OFF'})"
    )
    return True

def apply_runtime_filter_to_lstm(nn_obj, filter_code, cutoff_hz, filter_order, enable_torque):
    """LSTM internal torque pre-filter is bypassed; unified filter is in main loop."""
    if NN_TYPE == 'dnn':
        return False

    nn_obj.left_exo_filter = IdentityFilter()
    nn_obj.right_exo_filter = IdentityFilter()
    nn_obj.b = NN_INTERNAL_FILTER_BYPASS_B
    nn_obj.a = NN_INTERNAL_FILTER_BYPASS_A
    print("[RPi CFG] LSTM internal exo_filter bypassed (torque handled by unified main-loop filter)")
    return True

def read_packet(ser: serial.Serial):
    """
    Return dict or None:
      {'type':'imu', 'Lpos':..., 'Rpos':..., 'Lvel':..., 'Rvel':..., 'logtag':..., 't_cs':...}
      {'type':'cfg', 'payload': bytes}
    """
    if not PI_USE_BINARY:
        line = ser.readline().decode(errors='ignore').strip()
        if not line:
            return None
        try:
            vals = tuple(map(float, line.split(',')))
            if len(vals) < 5:
                return None
            return {
                'type': 'imu',
                't_cs': None,
                'Lpos': vals[0], 'Rpos': vals[1],
                'Lvel': vals[2], 'Rvel': vals[3],
                'logtag': str(vals[4]),
            }
        except ValueError:
            return None

    # experiment 2026-03-12: alternate ema. didn't beat current. left for reference.
    # alt = 0.9 * prev + 0.1 * x
    # Binary mode
    global _DBG_RPI_NO_HEADER_BYTES, _DBG_RPI_BAD_LEN, _DBG_RPI_BAD_CKSUM
    global _DBG_RPI_CFG_FRAMES, _DBG_RPI_IMU_FRAMES, _DBG_RPI_OTHER_FRAMES
    while True:
        h = ser.read(1)
        if not h:
            return None
        if h == b'\xA5' and ser.read(1) == b'\x5A':
            break
        if DBG_PHASE1_RPI:
            _DBG_RPI_NO_HEADER_BYTES += 1

    ln = ser.read(1)
    if not ln:
        return None
    total_len = int(ln[0])
    if total_len < 1 or total_len > 96:
        if DBG_PHASE1_RPI:
            _DBG_RPI_BAD_LEN += 1
            print(f"[RPi DBG read_packet] BAD LEN {total_len} (must be 1..96)", flush=True)
        return None

    typ = ser.read(1)
    if not typ:
        return None
    typ_v = typ[0]

    payload_len = total_len - 1
    payload = ser.read(payload_len)
    if len(payload) != payload_len:
        return None

    chk = ser.read(1)
    if not chk or chk[0] != cksum8(typ + payload):
        if DBG_PHASE1_RPI:
            _DBG_RPI_BAD_CKSUM += 1
            print(f"[RPi DBG read_packet] BAD CKSUM type=0x{typ_v:02X} len={total_len}", flush=True)
        return None

    if typ_v == 0x01:
        if DBG_PHASE1_RPI:
            _DBG_RPI_IMU_FRAMES += 1

        if payload_len == 29:
            t_cs, Lpos, Rpos, Lvel, Rvel, logtag = struct.unpack('<Hffff11s', payload)
            return {
                'type': 'imu',
                't_cs': int(t_cs) & 0xFFFF,
                'Lpos': Lpos, 'Rpos': Rpos,
                'Lvel': Lvel, 'Rvel': Rvel,
                'logtag': logtag.decode(errors='ignore').rstrip('\x00'),
            }
        if payload_len == 27:
            Lpos, Rpos, Lvel, Rvel, logtag = struct.unpack('<ffff11s', payload)
            return {
                'type': 'imu',
                't_cs': None,
                'Lpos': Lpos, 'Rpos': Rpos,
                'Lvel': Lvel, 'Rvel': Rvel,
                'logtag': logtag.decode(errors='ignore').rstrip('\x00'),
            }
        return None

    if typ_v == 0x02:
        if DBG_PHASE1_RPI:
            _DBG_RPI_CFG_FRAMES += 1
            head = payload[:8].hex() if len(payload) >= 8 else payload.hex()
            print(
                f"[RPi DBG read_packet] CFG #{_DBG_RPI_CFG_FRAMES} "
                f"len={total_len} payload_head={head}",
                flush=True,
            )
        return {'type': 'cfg', 'payload': payload}

    if typ_v == 0x03:

        if payload_len == 27:
            t_cs, posL, posR, rpmL, rpmR, curL, curR, mflags = \
                struct.unpack('<HffffffB', payload)
            return {
                'type': 'motor_telem',
                't_cs': int(t_cs) & 0xFFFF,
                'pos_L_deg': float(posL), 'pos_R_deg': float(posR),
                'rpm_L': float(rpmL),     'rpm_R': float(rpmR),
                'cur_L_A': float(curL),   'cur_R_A': float(curR),
                'flags': int(mflags),
            }
        return None

    if typ_v == 0x04:

        if payload_len == 40:
            (t_cs,
             L_ang_q, R_ang_q, L_vel_q, R_vel_q,
             mpos_L_q, mpos_R_q, mrpm_L, mrpm_R,
             mcur_L_q, mcur_R_q,
             raw_L_q, raw_R_q, filt_L_q, filt_R_q,
             fin_L_q, fin_R_q,
             gf_q, mt_q,
             algo_id, mflags) = struct.unpack('<HhhhhhhhhhhhhhhhhhhBB', payload)
            return {
                'type': 'broadcast',
                't_cs': int(t_cs) & 0xFFFF,
                'L_ang_deg': L_ang_q / 100.0,  'R_ang_deg': R_ang_q / 100.0,
                'L_vel_dps': L_vel_q / 10.0,   'R_vel_dps': R_vel_q / 10.0,
                'motor_pos_L_deg': mpos_L_q / 10.0, 'motor_pos_R_deg': mpos_R_q / 10.0,
                'motor_rpm_L': float(mrpm_L),       'motor_rpm_R': float(mrpm_R),
                'motor_cur_L_A': mcur_L_q / 100.0,  'motor_cur_R_A': mcur_R_q / 100.0,
                'raw_tau_L_Nm':  raw_L_q  / 100.0,  'raw_tau_R_Nm':  raw_R_q  / 100.0,
                'filt_tau_L_Nm': filt_L_q / 100.0,  'filt_tau_R_Nm': filt_R_q / 100.0,
                'final_tau_L_Nm': fin_L_q / 100.0,  'final_tau_R_Nm': fin_R_q / 100.0,
                'gait_freq_hz_Hz': gf_q / 100.0,
                'max_torque_Nm': mt_q / 100.0,
                'active_algo_id': int(algo_id),
                'flags': int(mflags),
            }
        return None

    if DBG_PHASE1_RPI:
        _DBG_RPI_OTHER_FRAMES += 1
        print(f"[RPi DBG read_packet] UNKNOWN type=0x{typ_v:02X} len={total_len}", flush=True)
    return None

IMU_PACKET_BYTES = 34

_LATEST_MOTOR_TELEM = {
    't_cs': 0,
    'pos_L_deg': float('nan'), 'pos_R_deg': float('nan'),
    'rpm_L': float('nan'),     'rpm_R': float('nan'),
    'cur_L_A': float('nan'),   'cur_R_A': float('nan'),
    'flags': 0,
}

def read_freshest_packet(ser: serial.Serial):
    """
    Drop-in replacement for read_packet() used by the main 100Hz loop.

    Teensy emits IMU frames at ~1kHz while we consume at 100Hz, and the OS
    serial FIFO is strict-FIFO: once we fall behind, every subsequent
    read_packet() hands us an older frame, so real-time IMU is permanently
    delayed. Here we peek at ser.in_waiting and, if at least one more full
    IMU frame is already buffered, we keep reading and discard older IMU
    frames until we hit the newest one. cfg frames are surfaced in order
    so GUI runtime config is never dropped.

    2026-05-14: motor_telem frames (TYPE=0x03) are absorbed silently — the
    latest values are stashed in _LATEST_MOTOR_TELEM for CSV logging without
    consuming a main-loop iteration.
    """
    pkt = read_packet(ser)
    if pkt is None:
        return None

    while pkt is not None and pkt.get('type') == 'motor_telem':
        global _LATEST_MOTOR_TELEM
        _LATEST_MOTOR_TELEM = pkt
        pkt = read_packet(ser)
        if pkt is None:
            return None
    if not PI_USE_BINARY:
        return pkt
    while pkt is not None and pkt.get('type') == 'imu' and ser.in_waiting >= IMU_PACKET_BYTES:
        nxt = read_packet(ser)
        if nxt is None:
            return pkt
        if nxt is not None and nxt.get('type') == 'motor_telem':
            _LATEST_MOTOR_TELEM = nxt
            continue
        if nxt.get('type') != 'imu':
            return nxt
        pkt = nxt
    return pkt

    # 2026-04-08 sketch — different gain schedule. didn't ship.
    # gain = base * (1 + 0.1 * np.sin(t))
def _sat_i16(v: float, scale_factor: float = 1.0) -> int:
    x = int(round(float(v) * float(scale_factor)))
    if x < -32768:
        return -32768
    if x > 32767:
        return 32767
    return x

def send_torque(ser: serial.Serial, tau_L: float, tau_R: float, L_p, L_d, R_p, R_d,
                sample_id: int,
                sync_ang_L: float, sync_ang_R: float,
                sync_vel_L: float, sync_vel_R: float,
                ctrl_pwr_L: float, ctrl_pwr_R: float):
    """
    向 Teensy 发送同步控制帧 (header=AA 59), payload 40 bytes:
      sample_id(u16),
      tauL,tauR,Lp,Ld,Rp,Rd (6xfloat32),
      sync_ang_L/R (i16, deg*100),
      sync_vel_L/R (i16, deg/s*10),
      ctrl_pwr_L/R (i16, W*100),
      flags(u8), reserved(u8)
    """
    flags = 0x01  # sync-valid
    payload = struct.pack(
        '<HffffffhhhhhhBB',
        int(sample_id) & 0xFFFF,
        float(tau_L), float(tau_R),
        float(L_p), float(L_d), float(R_p), float(R_d),
        _sat_i16(sync_ang_L, 100.0), _sat_i16(sync_ang_R, 100.0),
        _sat_i16(sync_vel_L, 10.0), _sat_i16(sync_vel_R, 10.0),
        _sat_i16(ctrl_pwr_L, 100.0), _sat_i16(ctrl_pwr_R, 100.0),
        int(flags) & 0xFF,
        0,
    )
    packet = b'\xAA\x59' + payload
    ser.write(packet)

def _pack_i16(buf: bytearray, off: int, value: float, scale_factor: float):
    """Clamp + pack a float into int16 little-endian at buf[off..off+1]."""
    v = int(round(float(value) * float(scale_factor)))
    if v < -32768:
        v = -32768
    elif v > 32767:
        v = 32767
    struct.pack_into('<h', buf, off, v)

def send_status(ser: serial.Serial, filter_source, filter_type_code,
                filter_order, enable_mask, cutoff_hz, scale,
                delay_ms_L, delay_ms_R,
                auto_enable=False,
                auto_method='grid',
                motion_valid_L=False, motion_valid_R=False,
                ratio_L=0.0, ratio_R=0.0,
                pos_per_s_L=0.0, pos_per_s_R=0.0,
                neg_per_s_L=0.0, neg_per_s_R=0.0,
                best_delay_L=0.0, best_delay_R=0.0):
    """
    向 Teensy 发送 RPi 状态 (header=AA 56), Teensy 转存到 rpi_uplink_buf → BLE → GUI
    40 bytes payload (v3, int16-packed L/R pairs):
      [0-1] magic 'Policy'
      [2]   version = 3
      [3]   nn_type (0=dnn,1=lstm,2=lstm_leg_dcp,3=lstm_pd)
      [4]   filter_source (0=base, 1=runtime_override)
      [5]   filter_type_code (1=butter, 2=bessel, 3=cheby2)
      [6]   filter_order
      [7]   enable_mask (bit0=vel, bit1=ref, bit2=torque)
      [8..11]  cutoff_hz  float32
      [12..15] scale      float32
      [16..17] delay_ms_L    int16 ×10   (0.1ms)
      [18..19] delay_ms_R    int16 ×10
      [20]     auto_flags bit0=auto_enable, bit1=motion_valid_L,
                               bit2=motion_valid_R, bit3=method_bo
      [21..23] reserved
      [24..25] ratio_L       int16 ×10000 (0.01%)
      [26..27] ratio_R       int16 ×10000
      [28..29] pos_per_s_L   int16 ×100   (0.01 W)
      [30..31] pos_per_s_R   int16 ×100
      [32..33] neg_per_s_L   int16 ×100
      [34..35] neg_per_s_R   int16 ×100
      [36..37] best_delay_L  int16 ×10    (0.1ms)
      [38..39] best_delay_R  int16 ×10
    """
    buf = bytearray(40)
    buf[0] = 0x52  # 'R'
    buf[1] = 0x4C  # 'L'
    buf[2] = 0x03
    buf[3] = NN_TYPE_CODE.get(NN_TYPE, 0) & 0xFF
    buf[4] = int(filter_source) & 0xFF
    buf[5] = int(filter_type_code) & 0xFF
    buf[6] = int(filter_order) & 0xFF
    buf[7] = int(enable_mask) & 0xFF
    struct.pack_into('<f', buf, 8, float(cutoff_hz))
    struct.pack_into('<f', buf, 12, float(scale))

    _pack_i16(buf, 16, delay_ms_L, 10.0)
    _pack_i16(buf, 18, delay_ms_R, 10.0)

    auto_flags = 0
    if auto_enable:
        auto_flags |= RPI_AUTO_FLAG_ENABLE
    if str(auto_method).lower() == 'bo':
        auto_flags |= RPI_AUTO_FLAG_METHOD_BO
    if motion_valid_L:
        auto_flags |= RPI_AUTO_FLAG_MOTION_VALID_L
    if motion_valid_R:
        auto_flags |= RPI_AUTO_FLAG_MOTION_VALID_R
    buf[20] = auto_flags & 0xFF

    _pack_i16(buf, 24, ratio_L, 10000.0)
    _pack_i16(buf, 26, ratio_R, 10000.0)
    _pack_i16(buf, 28, pos_per_s_L, 100.0)
    _pack_i16(buf, 30, pos_per_s_R, 100.0)
    _pack_i16(buf, 32, neg_per_s_L, 100.0)
    _pack_i16(buf, 34, neg_per_s_R, 100.0)
    _pack_i16(buf, 36, best_delay_L, 10.0)
    _pack_i16(buf, 38, best_delay_R, 10.0)

    packet = b'\xAA\x56' + bytes(buf)
    ser.write(packet)

    # legacy fallback (pre-v2). don't enable in production.
    # return raw_input
def main():

    # 2026-04-08 sketch — different gain schedule. didn't ship.
    # gain = base * (1 + 0.1 * np.sin(t))
    global _DBG_RPI_LAST_HEARTBEAT_TS

    global imu_free_warned_no_motor

    ser = serial.Serial(SER_DEV, BAUDRATE, timeout=TIMEOUT)
    ser.reset_input_buffer()
    start = time.time()
    last_flush = time.time()

    runtime_scale = 0.4 if NN_TYPE == 'lstm_pd' else 1.0

    auto_scale_enable = False
    auto_scale_target_Nm = 0.0
    auto_scale_metric = "peak"  # 'peak' or 'rms'
    AUTO_SCALE_WINDOW_FRAMES = max(50, int(round(3.0 * CTRL_HZ)))   # ~3 s
    AUTO_SCALE_UPDATE_FRAMES = max(10, int(round(0.5 * CTRL_HZ)))   # ~0.5 s
    AUTO_SCALE_EMA_ALPHA = 0.20
    AUTO_SCALE_MAX = 5.0
    AUTO_SCALE_MIN_PEAK = 0.05
    auto_scale_buf_L = deque(maxlen=AUTO_SCALE_WINDOW_FRAMES)
    auto_scale_buf_R = deque(maxlen=AUTO_SCALE_WINDOW_FRAMES)
    auto_scale_update_counter = 0
    auto_scale_last_peak = 0.0

    # clipper.
    latest_max_torque_Nm = MYOASSIST_TORQUE_MAX_NM
    if NN_TYPE == 'lstm_pd':
        torque_zm_mode = 'lstm_pd'
        torque_zm_enabled = bool(LSTM_PD_ZERO_MEAN_ENABLE)
        torque_zm_window_frames = max(8, int(round(LSTM_PD_ZERO_MEAN_WINDOW_S * CTRL_HZ)))
        torque_zm_warmup_frames = max(1, int(round(LSTM_PD_ZERO_MEAN_WARMUP_S * CTRL_HZ)))
    elif NN_TYPE == 'dnn':
        torque_zm_mode = 'dnn'
        torque_zm_enabled = bool(DNN_TORQUE_ZERO_MEAN_ENABLE)
        torque_zm_window_frames = max(8, int(round(DNN_TORQUE_ZERO_MEAN_WINDOW_S * CTRL_HZ)))
        torque_zm_warmup_frames = max(1, int(round(DNN_TORQUE_ZERO_MEAN_WARMUP_S * CTRL_HZ)))
    else:
        torque_zm_mode = 'off'
        torque_zm_enabled = False
        torque_zm_window_frames = 8
        torque_zm_warmup_frames = 1
    pd_zm_hist_L = deque(maxlen=torque_zm_window_frames)
    pd_zm_hist_R = deque(maxlen=torque_zm_window_frames)
    pd_zm_bias_L = 0.0
    pd_zm_bias_R = 0.0

    runtime_delay_ms = float(DEFAULT_RUNTIME_DELAY_MS.get(NN_TYPE, 0.0))

    runtime_delay_ms_L = runtime_delay_ms
    runtime_delay_ms_R = runtime_delay_ms

    auto_delay_enable = False
    auto_opt_method = AUTO_OPT_METHOD_DEFAULT
    auto_last_eval_ts = 0.0
    auto_last_change_ts_L = 0.0
    auto_last_change_ts_R = 0.0

    auto_cur_ratio_L = 0.0
    auto_cur_ratio_R = 0.0
    auto_cur_pos_per_s_L = 0.0
    auto_cur_pos_per_s_R = 0.0
    auto_cur_neg_per_s_L = 0.0
    auto_cur_neg_per_s_R = 0.0
    auto_best_delay_ms_L = runtime_delay_ms
    auto_best_delay_ms_R = runtime_delay_ms
    auto_motion_valid_L = False
    auto_motion_valid_R = False

    auto_gait_freq_hz_hz = 0.0
    auto_window_s = AUTO_WINDOW_FALLBACK_S

    hist_tau_src_L = deque(maxlen=AUTO_HIST_FRAMES)
    hist_tau_src_R = deque(maxlen=AUTO_HIST_FRAMES)
    hist_vel_L = deque(maxlen=AUTO_HIST_FRAMES)
    hist_vel_R = deque(maxlen=AUTO_HIST_FRAMES)
    hist_ang_L = deque(maxlen=AUTO_HIST_FRAMES)
    hist_ang_R = deque(maxlen=AUTO_HIST_FRAMES)
    auto_prev_ang_L = None
    auto_prev_ang_R = None
    auto_bo_state_L = make_bo_state()
    auto_bo_state_R = make_bo_state()

    sample_counter = 0
    teensy_prev_t_cs = None
    teensy_wrap_count = 0
    teensy_t_s_unwrapped = 0.0
    sync_sid_buf = deque([0] * BUF_SIZE, maxlen=BUF_SIZE)
    sync_ang_L_buf = deque([0.0] * BUF_SIZE, maxlen=BUF_SIZE)
    sync_ang_R_buf = deque([0.0] * BUF_SIZE, maxlen=BUF_SIZE)
    sync_vel_L_buf = deque([0.0] * BUF_SIZE, maxlen=BUF_SIZE)
    sync_vel_R_buf = deque([0.0] * BUF_SIZE, maxlen=BUF_SIZE)

    last_gui_tag = ""
    frame_count = 0
    status_dirty = True

    cur_filter_source = 0  # 0=base, 1=runtime_override
    cur_filter_type_code = UNIFIED_TORQUE_FILTER_CODE_DEFAULT
    cur_filter_order = UNIFIED_TORQUE_FILTER_ORDER_DEFAULT
    cur_cutoff_hz = UNIFIED_TORQUE_FILTER_CUTOFF_DEFAULT
    cur_enable_mask = (RPI_FILTER_EN_TORQUE if UNIFIED_TORQUE_FILTER_ENABLE_DEFAULT else 0x00)

    if NN_TYPE == 'dnn':
        cur_enable_mask |= (RPI_FILTER_EN_VEL | RPI_FILTER_EN_REF)

    torque_filter_L, torque_filter_R, cur_filter_type_code, cur_cutoff_hz, cur_filter_order, torque_on = \
        build_unified_torque_filters(
            cur_filter_type_code, cur_cutoff_hz, cur_filter_order,
            bool(cur_enable_mask & RPI_FILTER_EN_TORQUE)
        )
    if torque_on:
        cur_enable_mask |= RPI_FILTER_EN_TORQUE
    else:
        cur_enable_mask &= ~RPI_FILTER_EN_TORQUE

    if NN_TYPE == 'pf_imu':
        apply_runtime_filter_to_pf_imu(
            dnn,
            cur_filter_type_code,
            cur_cutoff_hz,
            cur_filter_order,
            bool(cur_enable_mask & RPI_FILTER_EN_VEL),
            bool(cur_enable_mask & RPI_FILTER_EN_REF),
        )

    print(f"\n[启动] NN_TYPE={NN_TYPE}, kp={kp}, kd={kd}")
    print(f"[启动] 串口={SER_DEV}, 波特率={BAUDRATE}")
    print(f"[启动] AutoDelay optimizer={auto_opt_method} (grid|bo)")
    print(
        f"[启动] AutoDelay power velocity source="
        f"{'d(angle)/dt' if AUTO_PWR_USE_ANGLE_DIFF_VEL else 'imu_raw(LTAVx/RTAVx)'}"
    )
    _startup_filter_name = RPI_FILTER_TYPE_MAP.get(cur_filter_type_code, '?')
    print(
        f"[启动] Unified torque filter="
        f"{'ON' if (cur_enable_mask & RPI_FILTER_EN_TORQUE) else 'OFF'} "
        f"{_startup_filter_name} {cur_cutoff_hz:.1f}Hz order={cur_filter_order}"
    )
    if NN_TYPE == 'lstm_pd':
        print(
            f"[启动] lstm_pd torque zero-mean={'ON' if torque_zm_enabled else 'OFF'} "
            f"(window={torque_zm_window_frames}f, warmup={torque_zm_warmup_frames}f)"
        )
    elif NN_TYPE == 'dnn':
        print(
            f"[启动] dnn angle zero-mean={'ON' if ENABLE_ZERO_MEAN else 'OFF'} "
            f"(buf={ZERO_MEAN_BUFFER_SIZE}, warmup={ZERO_MEAN_WARMUP})"
        )
        print(
            f"[启动] dnn torque zero-mean={'ON' if torque_zm_enabled else 'OFF'} "
            f"(window={torque_zm_window_frames}f, warmup={torque_zm_warmup_frames}f)"
        )
    print(f"[启动] 日志={logf}\n")

    with open(logf, 'w', newline='') as fcsv:
        wr = csv.DictWriter(fcsv, fieldnames=csv_header)
        wr.writeheader()

        while True:

            if DBG_PHASE1_RPI:
                _now_dbg = time.time()
                if _now_dbg - _DBG_RPI_LAST_HEARTBEAT_TS >= _DBG_RPI_HEARTBEAT_PERIOD_S:
                    _DBG_RPI_LAST_HEARTBEAT_TS = _now_dbg
                    try:
                        _avail = ser.in_waiting
                    except Exception:
                        _avail = -1
                    print(
                        f"[RPi DBG hb] in_waiting={_avail} "
                        f"imu={_DBG_RPI_IMU_FRAMES} cfg={_DBG_RPI_CFG_FRAMES} "
                        f"other={_DBG_RPI_OTHER_FRAMES} "
                        f"bad_len={_DBG_RPI_BAD_LEN} bad_cksum={_DBG_RPI_BAD_CKSUM} "
                        f"parse_reject={_DBG_RPI_PARSE_REJECT} "
                        f"no_hdr_bytes={_DBG_RPI_NO_HEADER_BYTES}",
                        flush=True,
                    )
            pkt = read_freshest_packet(ser)
            if pkt is None:
                continue

            if pkt['type'] == 'cfg':
                cfg = parse_runtime_cfg(pkt['payload'])
                if cfg is None:
                    continue
                if DBG_PHASE1_RPI:
                    print(
                        f"[RPi DBG cfg APPLIED] NN_TYPE={NN_TYPE} -> scale={cfg['scale']:.3f} "
                        f"delay={cfg['delay_ms']:.1f}ms cutoff={cfg['cutoff_hz']:.2f}Hz "
                        f"code={cfg['filter_code']} order={cfg['filter_order']} "
                        f"vr_en={int(cfg['enable_vel'])} torque_en={int(cfg['enable_torque'])} "
                        f"auto={int(cfg['auto_delay_enable'])}/{cfg['auto_method']}",
                        flush=True,
                    )

                runtime_scale = cfg['scale']
                runtime_delay_ms = cfg['delay_ms']

                new_auto_scale = bool(cfg.get('auto_scale_enable', False))
                if new_auto_scale != auto_scale_enable:
                    auto_scale_buf_L.clear()
                    auto_scale_buf_R.clear()
                    auto_scale_update_counter = 0
                auto_scale_enable = new_auto_scale
                auto_scale_target_Nm = float(cfg.get('auto_scale_target_Nm', 0.0))
                auto_scale_metric = str(cfg.get('auto_scale_metric', 'peak')).lower()
                if auto_scale_metric not in ('peak', 'rms'):
                    auto_scale_metric = 'peak'

                runtime_delay_ms_L = runtime_delay_ms
                runtime_delay_ms_R = runtime_delay_ms

                prev_auto_delay_enable = auto_delay_enable
                auto_delay_enable = bool(cfg.get('auto_delay_enable', auto_delay_enable))
                auto_opt_method = str(cfg.get('auto_method', auto_opt_method)).lower()
                if auto_opt_method not in ('grid', 'bo'):
                    auto_opt_method = 'grid'

                if not auto_delay_enable:
                    auto_motion_valid_L = False
                    auto_motion_valid_R = False
                    auto_best_delay_ms_L = runtime_delay_ms
                    auto_best_delay_ms_R = runtime_delay_ms
                    reset_bo_state(auto_bo_state_L)
                    reset_bo_state(auto_bo_state_R)

                hist_tau_src_L.clear()
                hist_tau_src_R.clear()
                hist_vel_L.clear()
                hist_vel_R.clear()
                hist_ang_L.clear()
                hist_ang_R.clear()
                auto_prev_ang_L = None
                auto_prev_ang_R = None
                reset_bo_state(auto_bo_state_L)
                reset_bo_state(auto_bo_state_R)
                if torque_zm_enabled:
                    pd_zm_hist_L.clear()
                    pd_zm_hist_R.clear()
                    pd_zm_bias_L = 0.0
                    pd_zm_bias_R = 0.0
                _now_wall = time.time()
                auto_last_eval_ts = _now_wall
                if auto_delay_enable and not prev_auto_delay_enable:

                    if NN_TYPE == 'lstm_pd' and auto_opt_method == 'grid' and runtime_delay_ms <= 0.5:
                        runtime_delay_ms = 200.0
                        runtime_delay_ms_L = runtime_delay_ms
                        runtime_delay_ms_R = runtime_delay_ms
                        auto_best_delay_ms_L = runtime_delay_ms
                        auto_best_delay_ms_R = runtime_delay_ms
                    auto_last_change_ts_L = _now_wall
                    auto_last_change_ts_R = _now_wall
                    reset_bo_state(auto_bo_state_L)
                    reset_bo_state(auto_bo_state_R)

                if NN_TYPE == 'dnn':
                    apply_runtime_filter_to_dnn(
                        dnn, cfg['filter_code'], cfg['cutoff_hz'], cfg['filter_order'],
                        cfg['enable_vel'], cfg['enable_ref'], cfg['enable_torque'],
                    )
                elif NN_TYPE == 'pf_imu':
                    apply_runtime_filter_to_pf_imu(
                        dnn, cfg['filter_code'], cfg['cutoff_hz'], cfg['filter_order'],
                        cfg['enable_vel'], cfg['enable_ref'],
                    )
                else:
                    apply_runtime_filter_to_lstm(
                        dnn, cfg['filter_code'], cfg['cutoff_hz'], cfg['filter_order'],
                        cfg['enable_torque'],
                    )

                torque_filter_L, torque_filter_R, used_code, used_cutoff, used_order, used_enable = \
                    build_unified_torque_filters(
                        cfg['filter_code'], cfg['cutoff_hz'], cfg['filter_order'], cfg['enable_torque']
                    )

                cur_filter_source = 1  # runtime_override
                cur_filter_type_code = used_code
                cur_filter_order = used_order
                cur_cutoff_hz = used_cutoff
                en = 0
                if cfg['enable_vel']:  en |= RPI_FILTER_EN_VEL
                if cfg['enable_ref']:  en |= RPI_FILTER_EN_REF
                if used_enable: en |= RPI_FILTER_EN_TORQUE
                cur_enable_mask = en
                status_dirty = True

                delay_buf_L.clear()
                delay_buf_L.extend([0.0] * BUF_SIZE)
                delay_buf_R.clear()
                delay_buf_R.extend([0.0] * BUF_SIZE)
                sync_sid_buf.clear()
                sync_sid_buf.extend([0] * BUF_SIZE)
                sync_ang_L_buf.clear()
                sync_ang_L_buf.extend([0.0] * BUF_SIZE)
                sync_ang_R_buf.clear()
                sync_ang_R_buf.extend([0.0] * BUF_SIZE)
                sync_vel_L_buf.clear()
                sync_vel_L_buf.extend([0.0] * BUF_SIZE)
                sync_vel_R_buf.clear()
                sync_vel_R_buf.extend([0.0] * BUF_SIZE)

                print(
                    f"[RPi CFG] scale={runtime_scale:.3f}, delay={runtime_delay_ms:.1f}ms "
                    f"(L/R snapped), auto_delay={'ON' if auto_delay_enable else 'OFF'}, "
                    f"method={auto_opt_method}"
                )
                continue

            if pkt['type'] == 'broadcast':
                sample_counter += 1
                pkt_t_cs_b = int(pkt['t_cs']) & 0xFFFF
                if teensy_prev_t_cs is not None:
                    dt_cs_b = pkt_t_cs_b - int(teensy_prev_t_cs)
                    if dt_cs_b < -30000:
                        teensy_wrap_count += 1
                    elif dt_cs_b > 30000:
                        teensy_wrap_count = 0
                teensy_prev_t_cs = pkt_t_cs_b
                teensy_t_s_unwrapped_b = (
                    teensy_wrap_count * 655.36 + pkt_t_cs_b / 100.0
                )

                _LATEST_MOTOR_TELEM_LOCAL = {
                    't_cs': pkt_t_cs_b,
                    'pos_L_deg': pkt['motor_pos_L_deg'],
                    'pos_R_deg': pkt['motor_pos_R_deg'],
                    'rpm_L':     pkt['motor_rpm_L'],
                    'rpm_R':     pkt['motor_rpm_R'],
                    'cur_L_A':   pkt['motor_cur_L_A'],
                    'cur_R_A':   pkt['motor_cur_R_A'],
                    'flags':     pkt['flags'],
                }
                global _LATEST_MOTOR_TELEM
                _LATEST_MOTOR_TELEM = _LATEST_MOTOR_TELEM_LOCAL

                _mt = float(pkt.get('max_torque_Nm', 0.0))
                if math.isfinite(_mt) and _mt > 0.001:
                    latest_max_torque_Nm = _mt
                continue

            if pkt['type'] != 'imu':
                continue

            sample_counter += 1
            pkt_t_cs = pkt.get('t_cs', None)
            if pkt_t_cs is not None:
                t_cs_u16 = int(pkt_t_cs) & 0xFFFF
                if teensy_prev_t_cs is not None:
                    dt_cs = t_cs_u16 - int(teensy_prev_t_cs)
                    if dt_cs < -30000:
                        teensy_wrap_count += 1
                    elif dt_cs > 30000:
                        teensy_wrap_count = 0
                teensy_prev_t_cs = t_cs_u16
                teensy_t_s_unwrapped = ((teensy_wrap_count * 65536) + t_cs_u16) / 100.0
                cur_sample_id = t_cs_u16
            else:
                t_cs_u16 = -1
                cur_sample_id = int(sample_counter) & 0xFFFF

            Lpos = pkt['Lpos']
            Rpos = pkt['Rpos']
            Lvel = pkt['Lvel']
            Rvel = pkt['Rvel']
            logtag = pkt['logtag']
            if isinstance(logtag, str) and logtag:
                last_gui_tag = logtag
            tag_to_log = last_gui_tag

            if INVERT_IMU_SIGN:
                Lpos = -Lpos
                Rpos = -Rpos
                Lvel = -Lvel
                Rvel = -Rvel

            now = time.time() - start

            if (imu_free_dnn is not None
                    and (sample_counter % IMU_FREE_POLL_INTERVAL) == 0):
                _refresh_imu_free_state()

            _use_imu_free = (imu_free_dnn is not None and imu_free_enabled
                             and (_LATEST_MOTOR_TELEM['flags'] & 0x03) == 0x03)
            if _use_imu_free:
                _mpos_L = float(_LATEST_MOTOR_TELEM['pos_L_deg'])
                _mpos_R = float(_LATEST_MOTOR_TELEM['pos_R_deg'])
                _mrpm_L = float(_LATEST_MOTOR_TELEM['rpm_L'])
                _mrpm_R = float(_LATEST_MOTOR_TELEM['rpm_R'])
                action = imu_free_dnn.generate_assistance(
                    _mpos_L, _mpos_R, _mrpm_L, _mrpm_R
                )
                L_cmd = imu_free_dnn.hip_torque_L
                R_cmd = imu_free_dnn.hip_torque_R
                L_p, L_d, R_p, R_d = (imu_free_dnn.L_p, imu_free_dnn.L_d,
                                       imu_free_dnn.R_p, imu_free_dnn.R_d)
            else:
                if imu_free_enabled and not imu_free_warned_no_motor:

                    print("[IMU-Free] enabled but no valid motor_telem frame "
                          "received yet; falling back to IMU. Will not warn "
                          "again this run.")
                    imu_free_warned_no_motor = True
                action = dnn.generate_assistance(Lpos, Rpos, Lvel, Rvel)
                L_cmd = dnn.hip_torque_L
                R_cmd = dnn.hip_torque_R

                L_p, L_d, R_p, R_d = dnn.L_p, dnn.L_d, dnn.R_p, dnn.R_d

            filter_L_cmd = torque_filter_L.filter(float(L_cmd))
            filter_R_cmd = torque_filter_R.filter(float(R_cmd))

            # Modes:

            if torque_zm_enabled:
                pd_zm_hist_L.append(float(filter_L_cmd))
                pd_zm_hist_R.append(float(filter_R_cmd))
                if len(pd_zm_hist_L) >= torque_zm_warmup_frames:
                    pd_zm_bias_L = float(np.mean(pd_zm_hist_L))
                    pd_zm_bias_R = float(np.mean(pd_zm_hist_R))
                else:
                    pd_zm_bias_L = 0.0
                    pd_zm_bias_R = 0.0
                filter_L_cmd = float(filter_L_cmd) - pd_zm_bias_L
                filter_R_cmd = float(filter_R_cmd) - pd_zm_bias_R
            else:
                pd_zm_bias_L = 0.0
                pd_zm_bias_R = 0.0

            delay_input_L = float(filter_L_cmd)
            delay_input_R = float(filter_R_cmd)

            if AUTO_PWR_USE_ANGLE_DIFF_VEL:
                if auto_prev_ang_L is None or auto_prev_ang_R is None:
                    vel_eval_L = float(Lvel)
                    vel_eval_R = float(Rvel)
                else:
                    vel_eval_L = _finite_diff_vel_deg_s(
                        Lpos, auto_prev_ang_L, float(CTRL_HZ), AUTO_PWR_ANGLE_WRAP_DEG
                    )
                    vel_eval_R = _finite_diff_vel_deg_s(
                        Rpos, auto_prev_ang_R, float(CTRL_HZ), AUTO_PWR_ANGLE_WRAP_DEG
                    )
                auto_prev_ang_L = float(Lpos)
                auto_prev_ang_R = float(Rpos)
                auto_vel_source = 'angle_diff'
            else:
                vel_eval_L = float(Lvel)
                vel_eval_R = float(Rvel)
                auto_vel_source = 'imu_raw'

            hist_tau_src_L.append(float(delay_input_L))
            hist_tau_src_R.append(float(delay_input_R))
            hist_vel_L.append(float(vel_eval_L))
            hist_vel_R.append(float(vel_eval_R))
            hist_ang_L.append(float(Lpos))
            hist_ang_R.append(float(Rpos))

            # gated by auto_delay_enable.
            now_wall = time.time()
            if (now_wall - auto_last_eval_ts) >= AUTO_UPDATE_INTERVAL_S:
                auto_last_eval_ts = now_wall

                tau_src_L_np = np.asarray(hist_tau_src_L, dtype=np.float32)
                tau_src_R_np = np.asarray(hist_tau_src_R, dtype=np.float32)
                vel_L_np = np.asarray(hist_vel_L, dtype=np.float32)
                vel_R_np = np.asarray(hist_vel_R, dtype=np.float32)
                ang_L_np = np.asarray(hist_ang_L, dtype=np.float32)
                ang_R_np = np.asarray(hist_ang_R, dtype=np.float32)

                gf_L = estimate_gait_freq_hz_hz(ang_L_np, float(CTRL_HZ))
                gf_R = estimate_gait_freq_hz_hz(ang_R_np, float(CTRL_HZ))
                if gf_L > 0.0 and gf_R > 0.0:
                    auto_gait_freq_hz_hz = 0.5 * (gf_L + gf_R)
                else:
                    auto_gait_freq_hz_hz = max(gf_L, gf_R)

                auto_window_s = auto_window_seconds(auto_gait_freq_hz_hz)
                window_frames = max(16, int(round(auto_window_s * CTRL_HZ)))

                if AUTO_DWELL_ADAPTIVE:
                    effective_dwell_s = max(AUTO_DWELL_S, auto_window_s + 1.0)
                else:
                    effective_dwell_s = AUTO_DWELL_S

                def _auto_step_leg(side_tau_np, side_vel_np, cur_delay_ms,
                                   last_change_ts, bo_state):
                    """
                    Run one 1Hz evaluation + optional scan/apply for a single leg.
                    Returns a dict with new state for that leg.
                    """
                    cur = evaluate_delay_candidate_leg(
                        cur_delay_ms, side_tau_np, side_vel_np, window_frames
                    )
                    if cur is None:
                        return {
                            'ratio': 0.0,
                            'pos_per_s': 0.0,
                            'neg_per_s': 0.0,
                            'best_delay_ms': float(cur_delay_ms),
                            'motion_valid': False,
                            'new_delay_ms': float(cur_delay_ms),
                            'last_change_ts': float(last_change_ts),
                            'changed': False,
                        }

                    motion_valid = (
                        cur['mean_abs_vel'] >= AUTO_VALID_MIN_MEAN_ABS_VEL_DPS and
                        cur['abs_power_per_s'] >= AUTO_VALID_MIN_ABS_POWER_W
                    )
                    cur_obj = auto_objective_from_eval(cur)
                    pos_per_s_disp = cur['pos_per_s'] * float(runtime_scale)
                    neg_per_s_disp = cur['neg_per_s'] * float(runtime_scale)
                    best_delay_ms = float(cur_delay_ms)
                    new_delay_ms = float(cur_delay_ms)
                    new_last_change = float(last_change_ts)
                    changed = False

                    if auto_delay_enable and motion_valid:
                        bo_record_sample(bo_state, cur_delay_ms, cur_obj)

                    if auto_delay_enable and motion_valid and (now_wall - last_change_ts) >= effective_dwell_s:
                        d_lo = max(0.0, cur_delay_ms - AUTO_SCAN_HALF_RANGE_MS)
                        d_hi = min(MAX_RUNTIME_DELAY_MS, cur_delay_ms + AUTO_SCAN_HALF_RANGE_MS)
                        if auto_opt_method == 'bo':
                            best_delay_ms = propose_bo_delay_candidate(
                                bo_state['x'], bo_state['y'],
                                cur_delay_ms, d_lo, d_hi, AUTO_SCAN_STEP_MS
                            )
                        else:
                            cand_delays = np.arange(
                                d_lo, d_hi + 0.5 * AUTO_SCAN_STEP_MS,
                                AUTO_SCAN_STEP_MS, dtype=np.float32
                            )
                            if cand_delays.size == 0:
                                cand_delays = np.array([cur_delay_ms], dtype=np.float32)

                            cands = []
                            for c_delay in cand_delays:
                                ev = evaluate_delay_candidate_leg(
                                    float(c_delay), side_tau_np, side_vel_np, window_frames
                                )
                                if ev is not None:
                                    cands.append(ev)

                            best = pick_best_delay_candidate(cands, cur_delay_ms, AUTO_TARGET_RATIO)
                            if best is not None:
                                best_delay_ms = best['delay_ms']

                        step_ms = max(
                            -AUTO_MAX_STEP_MS,
                            min(AUTO_MAX_STEP_MS, best_delay_ms - cur_delay_ms)
                        )
                        if abs(step_ms) >= 0.5:
                            new_delay_ms = max(
                                0.0,
                                min(MAX_RUNTIME_DELAY_MS, cur_delay_ms + step_ms)
                            )
                            new_last_change = now_wall
                            changed = True

                    return {
                        'ratio': cur['ratio'],
                        'pos_per_s': pos_per_s_disp,
                        'neg_per_s': neg_per_s_disp,
                        'best_delay_ms': best_delay_ms,
                        'motion_valid': motion_valid,
                        'new_delay_ms': new_delay_ms,
                        'last_change_ts': new_last_change,
                        'changed': changed,
                    }

                state_L = _auto_step_leg(
                    tau_src_L_np, vel_L_np, runtime_delay_ms_L, auto_last_change_ts_L, auto_bo_state_L
                )
                state_R = _auto_step_leg(
                    tau_src_R_np, vel_R_np, runtime_delay_ms_R, auto_last_change_ts_R, auto_bo_state_R
                )

                auto_cur_ratio_L = state_L['ratio']
                auto_cur_pos_per_s_L = state_L['pos_per_s']
                auto_cur_neg_per_s_L = state_L['neg_per_s']
                auto_best_delay_ms_L = state_L['best_delay_ms']
                auto_motion_valid_L = state_L['motion_valid']
                auto_last_change_ts_L = state_L['last_change_ts']
                if state_L['changed']:
                    runtime_delay_ms_L = state_L['new_delay_ms']
                    status_dirty = True

                auto_cur_ratio_R = state_R['ratio']
                auto_cur_pos_per_s_R = state_R['pos_per_s']
                auto_cur_neg_per_s_R = state_R['neg_per_s']
                auto_best_delay_ms_R = state_R['best_delay_ms']
                auto_motion_valid_R = state_R['motion_valid']
                auto_last_change_ts_R = state_R['last_change_ts']
                if state_R['changed']:
                    runtime_delay_ms_R = state_R['new_delay_ms']
                    status_dirty = True

            delay_ms_L_eff = max(0.0, min(MAX_RUNTIME_DELAY_MS, float(runtime_delay_ms_L)))
            delay_ms_R_eff = max(0.0, min(MAX_RUNTIME_DELAY_MS, float(runtime_delay_ms_R)))
            delay_frames_L = max(0, min(int(round(delay_ms_L_eff / dt_ms)), BUF_SIZE - 1))
            delay_frames_R = max(0, min(int(round(delay_ms_R_eff / dt_ms)), BUF_SIZE - 1))

            delay_buf_L.appendleft(delay_input_L)
            delay_buf_R.appendleft(delay_input_R)
            sync_sid_buf.appendleft(cur_sample_id)
            sync_ang_L_buf.appendleft(float(Lpos))
            sync_ang_R_buf.appendleft(float(Rpos))
            sync_vel_L_buf.appendleft(float(Lvel))
            sync_vel_R_buf.appendleft(float(Rvel))
            L_cmd_shifted = delay_buf_L[delay_frames_L]
            R_cmd_shifted = delay_buf_R[delay_frames_R]

            auto_scale_buf_L.append(abs(float(L_cmd_shifted)))
            auto_scale_buf_R.append(abs(float(R_cmd_shifted)))
            if auto_scale_enable and auto_scale_target_Nm > 0.001:
                auto_scale_update_counter += 1
                if auto_scale_update_counter >= AUTO_SCALE_UPDATE_FRAMES \
                        and len(auto_scale_buf_L) >= AUTO_SCALE_UPDATE_FRAMES:
                    auto_scale_update_counter = 0
                    if auto_scale_metric == 'rms':

                        bL = np.array(auto_scale_buf_L, dtype=np.float64)
                        bR = np.array(auto_scale_buf_R, dtype=np.float64)
                        sq = np.concatenate([bL * bL, bR * bR])
                        metric_val = float(np.sqrt(np.mean(sq))) if sq.size else 0.0
                    else:

                        metric_val = max(max(auto_scale_buf_L),
                                         max(auto_scale_buf_R))
                    auto_scale_last_peak = metric_val
                    if metric_val > AUTO_SCALE_MIN_PEAK:
                        target_scale = max(0.0, min(AUTO_SCALE_MAX,
                                                    auto_scale_target_Nm / metric_val))
                        runtime_scale = (AUTO_SCALE_EMA_ALPHA * target_scale
                                         + (1.0 - AUTO_SCALE_EMA_ALPHA) * runtime_scale)

            L_cmd_final = L_cmd_shifted * runtime_scale
            R_cmd_final = R_cmd_shifted * runtime_scale

            _clip = float(latest_max_torque_Nm) if latest_max_torque_Nm > 0.001 else 30.0
            L_cmd_post_clamp = max(-_clip, min(_clip, float(L_cmd_final)))
            R_cmd_post_clamp = max(-_clip, min(_clip, float(R_cmd_final)))
            clamp_active_L = abs(float(L_cmd_final)) > _clip + 1e-6
            clamp_active_R = abs(float(R_cmd_final)) > _clip + 1e-6

            sync_sample_id_L = int(sync_sid_buf[delay_frames_L]) & 0xFFFF
            sync_sample_id_R = int(sync_sid_buf[delay_frames_R]) & 0xFFFF
            sync_sample_id = max(sync_sample_id_L, sync_sample_id_R) & 0xFFFF
            sync_ang_L = float(sync_ang_L_buf[delay_frames_L])
            sync_ang_R = float(sync_ang_R_buf[delay_frames_R])
            sync_vel_L = float(sync_vel_L_buf[delay_frames_L])
            sync_vel_R = float(sync_vel_R_buf[delay_frames_R])

            # NOTE:

            sync_ctrl_pwr_L = float(L_cmd_final) * float(Lvel) * (np.pi / 180.0)
            sync_ctrl_pwr_R = float(R_cmd_final) * float(Rvel) * (np.pi / 180.0)

            send_torque(
                ser, L_cmd_final, R_cmd_final, L_p, L_d, R_p, R_d,
                sample_id=sync_sample_id,
                sync_ang_L=sync_ang_L, sync_ang_R=sync_ang_R,
                sync_vel_L=sync_vel_L, sync_vel_R=sync_vel_R,
                ctrl_pwr_L=sync_ctrl_pwr_L, ctrl_pwr_R=sync_ctrl_pwr_R,
            )

            frame_count += 1
            if status_dirty or (frame_count % STATUS_SEND_INTERVAL == 0):
                send_status(ser, cur_filter_source, cur_filter_type_code,
                            cur_filter_order, cur_enable_mask, cur_cutoff_hz,
                            runtime_scale,
                            delay_ms_L=runtime_delay_ms_L,
                            delay_ms_R=runtime_delay_ms_R,
                            auto_enable=auto_delay_enable,
                            auto_method=auto_opt_method,
                            motion_valid_L=auto_motion_valid_L,
                            motion_valid_R=auto_motion_valid_R,
                            ratio_L=auto_cur_ratio_L,
                            ratio_R=auto_cur_ratio_R,
                            pos_per_s_L=auto_cur_pos_per_s_L,
                            pos_per_s_R=auto_cur_pos_per_s_R,
                            neg_per_s_L=auto_cur_neg_per_s_L,
                            neg_per_s_R=auto_cur_neg_per_s_R,
                            best_delay_L=auto_best_delay_ms_L,
                            best_delay_R=auto_best_delay_ms_R)
                status_dirty = False

            data_dict = {
                'Time_ms': f'{now:.4f}',
                'imu_LTx': f'{Lpos:.4f}',
                'imu_RTx': f'{Rpos:.4f}',
                'imu_Lvel': f'{Lvel:.4f}',
                'imu_Rvel': f'{Rvel:.4f}',
                'filt_input_LTx': f'{getattr(dnn, "input_angle_L_deg", float("nan")):.4f}',
                'filt_input_RTx': f'{getattr(dnn, "input_angle_R_deg", float("nan")):.4f}',
                'filt_input_Lvel': f'{getattr(dnn, "input_vel_L_deg_s", float("nan")):.4f}',
                'filt_input_Rvel': f'{getattr(dnn, "input_vel_R_deg_s", float("nan")):.4f}',
                'filt_dqTd_L_degs': f'{getattr(dnn, "dqTd_filtered_L", float("nan")) * 180.0 / 3.141593:.4f}',
                'filt_dqTd_R_degs': f'{getattr(dnn, "dqTd_filtered_R", float("nan")) * 180.0 / 3.141593:.4f}',
                'teensy_t_cs_u16': str(int(t_cs_u16)),
                'teensy_t_s_unwrapped': f'{teensy_t_s_unwrapped:.4f}',
                'auto_eval_Lvel': f'{vel_eval_L:.4f}',
                'auto_eval_Rvel': f'{vel_eval_R:.4f}',
                'auto_vel_source': auto_vel_source,
                'sync_sample_id': str(int(sync_sample_id)),
                'sync_LTx': f'{sync_ang_L:.4f}',
                'sync_RTx': f'{sync_ang_R:.4f}',
                'sync_Lvel': f'{sync_vel_L:.4f}',
                'sync_Rvel': f'{sync_vel_R:.4f}',
                'sync_ctrl_pwr_L': f'{sync_ctrl_pwr_L:.6f}',
                'sync_ctrl_pwr_R': f'{sync_ctrl_pwr_R:.6f}',
                'L_command_actuator': f'{L_cmd_final:.6f}',
                'R_command_actuator': f'{R_cmd_final:.6f}',
                'L_cmd_post_clamp': f'{L_cmd_post_clamp:.6f}',
                'R_cmd_post_clamp': f'{R_cmd_post_clamp:.6f}',
                'max_torque_clamp_Nm': f'{float(latest_max_torque_Nm):.3f}',
                'clamp_active_L': str(int(bool(clamp_active_L))),
                'clamp_active_R': str(int(bool(clamp_active_R))),
                'auto_scale_enable': str(int(bool(auto_scale_enable))),
                'auto_scale_target_Nm': f'{float(auto_scale_target_Nm):.3f}',
                'auto_scale_last_peak_Nm': f'{float(auto_scale_last_peak):.4f}',
                'raw_LExoTorque': f'{L_cmd:.6f}',
                'raw_RExoTorque': f'{R_cmd:.6f}',
                'filtered_LExoTorque': f'{filter_L_cmd:.6f}',
                'filtered_RExoTorque': f'{filter_R_cmd:.6f}',
                'pd_zm_bias_L': f'{pd_zm_bias_L:.6f}',
                'pd_zm_bias_R': f'{pd_zm_bias_R:.6f}',
                'torque_zm_mode': torque_zm_mode,
                'dnn_angle_zm_enable': str(int(bool(ENABLE_ZERO_MEAN))),
                'dnn_torque_zm_enable': str(int(bool(DNN_TORQUE_ZERO_MEAN_ENABLE))),
                'L_P': f'{L_p:.6f}',
                'L_D': f'{L_d:.6f}',
                'R_P': f'{R_p:.6f}',
                'R_D': f'{R_d:.6f}',
                'scale_runtime': f'{runtime_scale:.4f}',
                'torque_delay_ms_L': f'{delay_ms_L_eff:.3f}',
                'torque_delay_ms_R': f'{delay_ms_R_eff:.3f}',
                'auto_opt_method': auto_opt_method,
                'auto_delay_enable': str(int(bool(auto_delay_enable))),
                'auto_motion_valid_L': str(int(bool(auto_motion_valid_L))),
                'auto_motion_valid_R': str(int(bool(auto_motion_valid_R))),
                'auto_ratio_L': f'{auto_cur_ratio_L:.6f}',
                'auto_ratio_R': f'{auto_cur_ratio_R:.6f}',
                'auto_pos_per_s_L': f'{auto_cur_pos_per_s_L:.6f}',
                'auto_pos_per_s_R': f'{auto_cur_pos_per_s_R:.6f}',
                'auto_neg_per_s_L': f'{auto_cur_neg_per_s_L:.6f}',
                'auto_neg_per_s_R': f'{auto_cur_neg_per_s_R:.6f}',
                'auto_best_delay_ms_L': f'{auto_best_delay_ms_L:.3f}',
                'auto_best_delay_ms_R': f'{auto_best_delay_ms_R:.3f}',
                'auto_window_s': f'{auto_window_s:.3f}',
                'auto_gait_freq_hz_hz': f'{auto_gait_freq_hz_hz:.4f}',
                'pf_compute_ms': f'{getattr(dnn, "pf_compute_ms", 0.0):.4f}',
                'pf_compute_p95_ms': f'{getattr(dnn, "pf_compute_p95_ms", 0.0):.4f}',
                'pf_overrun_count': str(int(getattr(dnn, "pf_overrun_count", 0))),
                'pf_exception_count': str(int(getattr(dnn, "pf_exception_count", 0))),
                'pf_ess_L': f'{getattr(dnn, "pf_ess_L", 0.0):.4f}',
                'pf_ess_R': f'{getattr(dnn, "pf_ess_R", 0.0):.4f}',
                'pf_conf_L': f'{getattr(dnn, "pf_conf_L", 0.0):.6f}',
                'pf_conf_R': f'{getattr(dnn, "pf_conf_R", 0.0):.6f}',
                'pf_mode_prob_high_L': f'{getattr(dnn, "pf_mode_prob_high_L", 0.0):.6f}',
                'pf_mode_prob_high_R': f'{getattr(dnn, "pf_mode_prob_high_R", 0.0):.6f}',

                'motor_pos_L_deg': f'{_LATEST_MOTOR_TELEM["pos_L_deg"]:.4f}',
                'motor_pos_R_deg': f'{_LATEST_MOTOR_TELEM["pos_R_deg"]:.4f}',
                'motor_rpm_L': f'{_LATEST_MOTOR_TELEM["rpm_L"]:.2f}',
                'motor_rpm_R': f'{_LATEST_MOTOR_TELEM["rpm_R"]:.2f}',
                'motor_cur_L_A': f'{_LATEST_MOTOR_TELEM["cur_L_A"]:.4f}',
                'motor_cur_R_A': f'{_LATEST_MOTOR_TELEM["cur_R_A"]:.4f}',
                'motor_telem_pos_valid': str(int(bool(_LATEST_MOTOR_TELEM["flags"] & 0x01))),
                'motor_telem_rpm_valid': str(int(bool(_LATEST_MOTOR_TELEM["flags"] & 0x02))),
                'motor_telem_cur_valid': str(int(bool(_LATEST_MOTOR_TELEM["flags"] & 0x04))),
                'motor_telem_t_cs': str(int(_LATEST_MOTOR_TELEM["t_cs"])),
                'tag': tag_to_log,
            }

            wr.writerow(data_dict)
            if time.time() - last_flush > 0.5:
                fcsv.flush()
                last_flush = time.time()

            _zm_txt = (f' | zmL:{pd_zm_bias_L:6.2f} | zmR:{pd_zm_bias_R:6.2f}'
                       if torque_zm_enabled else '')
            _pf_txt = ''
            if NN_TYPE == 'pf_imu':
                _pf_txt = (
                    f' | pf:{getattr(dnn, "pf_compute_ms", 0.0):5.2f}ms'
                    f' p95:{getattr(dnn, "pf_compute_p95_ms", 0.0):5.2f}'
                    f' essL:{getattr(dnn, "pf_ess_L", 0.0):6.1f}'
                    f' essR:{getattr(dnn, "pf_ess_R", 0.0):6.1f}'
                )
            print(f'| time:{now:6.2f}s | Lθ:{Lpos:7.2f}° | Rθ:{Rpos:7.2f}° | '
                  f'Lω:{Lvel:7.2f} | Rω:{Rvel:7.2f} | '
                  f'τL:{L_cmd_final:6.2f} | τR:{R_cmd_final:6.2f} | scale:{runtime_scale:4.2f} | '
                  f'Rp:{R_p:6.2f} | Rd:{R_d:6.2f}{_zm_txt}{_pf_txt} ')

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nQuit.')
