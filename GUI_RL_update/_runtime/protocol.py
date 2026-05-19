"""BLE 128-byte frame constants + helpers.

Match the layout in the existing ``GUI.py`` (search for ``BLE_FRAME_LEN``)
so both clients can connect to the same Teensy without firmware changes.
"""
from __future__ import annotations

import struct

BLE_FRAME_LEN   = 128
BLE_HEADER      = bytes([0xA5, 0x5A, BLE_FRAME_LEN])
BLE_PAYLOAD_LEN = BLE_FRAME_LEN - 3

ALGO_ASSIST       = 0
ALGO_BASIC  = 1
ALGO_POLICY       = 2
ALGO_SIGNAL     = 3
ALGO_OSC     = 4
ALGO_AUTO  = 5
ALGO_NAMES = {
    ALGO_ASSIST:      "Assist",
    ALGO_BASIC: "Basic",
    ALGO_POLICY:      "Policy",
    ALGO_SIGNAL:    "Signal",
    ALGO_OSC:    "Osc",
    ALGO_AUTO: "IMU-Free",
}
NAME_TO_ALGO = {v: k for k, v in ALGO_NAMES.items()}

BLE_WRITE_MIN_INTERVAL_S = 0.050

def parse_uplink(payload: bytes) -> dict | None:
    """Parse a 125-byte uplink payload from Teensy.

    Returns a dict of common telemetry fields, or None on short/corrupt
    frame. Field set matches what the v1/v2/v3 UIs need; not the full
    column list the original GUI logs (see GUI.py:_handle_uplink_payload
    for the complete decoder).
    """
    if len(payload) < BLE_PAYLOAD_LEN:
        return None
    try:
        t_cs, aL_i, aR_i, tL_i, tR_i, cL_i, cR_i = struct.unpack('<Hhhhhhh', payload[:14])
    except struct.error:
        return None
    status0 = int(payload[14]) & 0xFF
    mt100   = struct.unpack('<h', payload[15:17])[0]
    gf100   = struct.unpack('<h', payload[20:22])[0]
    imu_ok  = bool(status0 & 0x01)
    sd_ok   = bool((status0 >> 1) & 0x01)
    tag_ok  = bool((status0 >> 2) & 0x01)
    brand   = (status0 >> 3) & 0x03
    active_algo = (status0 >> 5) & 0x07
    tag_char = chr(payload[23]) if payload[23] else ''
    temp_L = int(payload[26]) if payload[26] else None
    temp_R = int(payload[27]) if payload[27] else None
    motor_cur_L_q = struct.unpack('<b', payload[18:19])[0]
    motor_cur_R_q = struct.unpack('<b', payload[19:20])[0]
    motor_pos_L_q = struct.unpack('<h', payload[41:43])[0]
    motor_pos_R_q = struct.unpack('<h', payload[43:45])[0]
    motor_rpm_L_q = struct.unpack('<h', payload[45:47])[0]
    motor_rpm_R_q = struct.unpack('<h', payload[47:49])[0]
    return {
        't_cs':         t_cs & 0xFFFF,
        'angle_L_deg':  aL_i / 100.0,
        'angle_R_deg':  aR_i / 100.0,
        'tau_L_Nm':     tL_i / 100.0,
        'tau_R_Nm':     tR_i / 100.0,
        'cmd_L_Nm':     cL_i / 100.0,
        'cmd_R_Nm':     cR_i / 100.0,
        'max_torque_rx_Nm': mt100 / 100.0,
        'gait_freq_hz_Hz': gf100 / 100.0,
        'imu_ok':       imu_ok,
        'sd_ok':        sd_ok,
        'tag_ok':       tag_ok,
        'brand':        brand,
        'active_algo':  active_algo,
        'tag_char':     tag_char,
        'temp_L':       temp_L,
        'temp_R':       temp_R,
        'motor_cur_L_A': motor_cur_L_q / 1.0,
        'motor_cur_R_A': motor_cur_R_q / 1.0,
        'motor_pos_L_deg': motor_pos_L_q / 10.0,
        'motor_pos_R_deg': motor_pos_R_q / 10.0,
        'motor_rpm_L':  motor_rpm_L_q,
        'motor_rpm_R':  motor_rpm_R_q,
    }

def build_params_payload(*, algo_id: int, max_torque_Nm: float,
                         power_on: bool, brand: int = 0,
                         dir_bits: int = 0x03,
                         imu_init_request: bool = False,
                         motor_init_request: bool = False,
                         input_fc_Hz: float = 12.0,
                         torque_fc_Hz: float = 12.0,
                         input_alpha: float = 0.5,
                         torque_alpha: float = 0.5,
                         input_filter_on: bool = True,
                         torque_filter_on: bool = True) -> bytes:
    """Pack the 125-byte 'params' downlink payload.

    Mirrors the relevant slice of ``GUI.py:_tx_params``. We send a
    sensible default for the per-algo bytes; advanced per-algo tuning
    stays in the original GUI.
    """
    def put_s16(buf, ix, val, scale=100):
        v = max(-32768, min(32767, int(round(val * scale))))
        buf[ix]   = v & 0xFF
        buf[ix+1] = (v >> 8) & 0xFF

    payload = bytearray(BLE_PAYLOAD_LEN)
    payload[0] = int(algo_id) & 0xFF
    payload[1] = int(brand) & 0xFF
    flags = 0
    if imu_init_request:   flags |= 0x01
    if motor_init_request: flags |= 0x02
    flags |= (int(dir_bits) & 0x03) << 2
    payload[2] = flags
    mt = float(max_torque_Nm) if power_on else 0.0
    mt = max(0.0, min(30.0, mt))
    put_s16(payload, 3, mt)
    put_s16(payload, 31, float(input_fc_Hz))
    put_s16(payload, 34, float(torque_fc_Hz))
    put_s16(payload, 99, float(input_alpha), 1000)
    put_s16(payload, 101, float(torque_alpha), 1000)
    fflags = 0
    if input_filter_on:  fflags |= 0x01
    if torque_filter_on: fflags |= 0x02
    payload[98] = fflags & 0xFF
    payload[33] = 0x0F  # legacy compat
    return bytes(payload)

def build_logtag_payload(tag: str, persist: bool = False) -> bytes:
    """Pack a log-tag downlink. Mirrors ``GUI.py:_send_logtag_text``."""
    tag_b = (tag or "").encode('ascii', 'ignore')[:10]
    payload = bytearray(BLE_PAYLOAD_LEN)
    payload[0] = ord('L')
    payload[1] = ord('G')
    payload[2] = len(tag_b)
    payload[13] = 0x01 if persist else 0x00
    if len(tag_b):
        payload[3:3+len(tag_b)] = tag_b
    return bytes(payload)

def wrap_frame(payload: bytes) -> bytes:
    """Prepend the 3-byte BLE header to make a complete 128-byte frame."""
    return BLE_HEADER + payload
