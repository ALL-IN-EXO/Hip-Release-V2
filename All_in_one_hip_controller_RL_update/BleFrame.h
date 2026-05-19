#ifndef BLE_PROTOCOL_H
#define BLE_PROTOCOL_H

#include <Arduino.h>
#include <cstring>

static const uint8_t BLE_FRAME_LEN   = 128;
static const uint8_t BLE_HEADER_LEN  = 3;
static const uint8_t BLE_PAYLOAD_LEN = BLE_FRAME_LEN - BLE_HEADER_LEN; // 125
static const uint8_t BLE_TELEM_EXT_OFFSET = 101;
static const uint8_t BLE_TELEM_EXT_LEN = 27;

enum AlgoID : uint8_t {
  ALGO_ASSIST      = 0,
  ALGO_BASIC = 1,
  ALGO_POLICY      = 2,
  ALGO_SIGNAL    = 3,
  ALGO_OSC    = 4,
  ALGO_AUTO    = 5,
};

static inline void put_u8(uint8_t* buf, int idx, uint8_t v) {
  buf[idx] = v;
}
static inline void put_i16(uint8_t* buf, int idx, int16_t v) {
  buf[idx]   = (uint8_t)(v & 0xFF);
  buf[idx+1] = (uint8_t)((v >> 8) & 0xFF);
}
static inline int16_t get_i16(const uint8_t* buf, int idx) {
  return (int16_t)(buf[idx] | (buf[idx+1] << 8));
}
static inline uint8_t get_u8(const uint8_t* buf, int idx) {
  return buf[idx];
}

static inline void write_header(uint8_t* data_ble) {
  data_ble[0] = 0xA5;
  data_ble[1] = 0x5A;
  data_ble[2] = BLE_FRAME_LEN;
}

struct UplinkFrame {
  uint16_t t_cs;
  int16_t  L_ang100, R_ang100;
  int16_t  L_tau100, R_tau100;
  int16_t  L_cmd100, R_cmd100;
  uint8_t  status0;
  int16_t  mt100;
  int8_t   motor_cur_L_q;    // [21] 0.5A/LSB
  int8_t   motor_cur_R_q;    // [22] 0.5A/LSB
  int16_t  gf100;
  uint8_t  logtag_char;
  uint8_t  imu_status_bits;
  int8_t   temp_L, temp_R;
  int16_t  TX1_100, TX2_100, TX3_100, TX4_100;  // IMU 1-4 angles
  int16_t  LTAVx_10, RTAVx_10;
  int16_t  motor_pos_L_q;    // [44..45] 0.1deg/LSB
  int16_t  motor_pos_R_q;    // [46..47] 0.1deg/LSB
  int16_t  motor_rpm_L_q16;  // [48..49] 1rpm/LSB
  int16_t  motor_rpm_R_q16;  // [50..51] 1rpm/LSB
  uint8_t  battL_pct, battR_pct, batt1_pct, batt2_pct, batt3_pct, batt4_pct;
  int8_t   motor_rpm_L_q;    // [58] 50rpm/LSB
  int8_t   motor_rpm_R_q;    // [59] 50rpm/LSB
  uint8_t  motor_telem_flags;
};

static inline void pack_uplink(uint8_t* data_ble, const UplinkFrame& d) {
  write_header(data_ble);
  // [3..4] time
  put_i16(data_ble, 3, (int16_t)d.t_cs);

  put_i16(data_ble, 5,  d.L_ang100);
  put_i16(data_ble, 7,  d.R_ang100);
  put_i16(data_ble, 9,  d.L_tau100);
  put_i16(data_ble, 11, d.R_tau100);
  put_i16(data_ble, 13, d.L_cmd100);
  put_i16(data_ble, 15, d.R_cmd100);

  data_ble[17] = d.status0;
  // [18..19] max torque
  put_i16(data_ble, 18, d.mt100);
  // [20] reserved
  data_ble[20] = 0;

  data_ble[21] = (uint8_t)d.motor_cur_L_q;
  data_ble[22] = (uint8_t)d.motor_cur_R_q;
  // [23..24] gait freq
  put_i16(data_ble, 23, d.gf100);
  // [25..27]
  data_ble[25] = 0;            // reserved
  data_ble[26] = d.logtag_char;
  data_ble[27] = d.imu_status_bits;
  // [28..31]
  data_ble[28] = 0;            // reserved
  data_ble[29] = d.temp_L;
  data_ble[30] = d.temp_R;
  data_ble[31] = 0;            // reserved

  put_i16(data_ble, 32, d.TX1_100);
  put_i16(data_ble, 34, d.TX2_100);
  put_i16(data_ble, 36, d.TX3_100);
  put_i16(data_ble, 38, d.TX4_100);

  put_i16(data_ble, 40, d.LTAVx_10);
  put_i16(data_ble, 42, d.RTAVx_10);

  put_i16(data_ble, 44, d.motor_pos_L_q);
  put_i16(data_ble, 46, d.motor_pos_R_q);

  put_i16(data_ble, 48, d.motor_rpm_L_q16);
  put_i16(data_ble, 50, d.motor_rpm_R_q16);

  data_ble[52] = d.battL_pct;
  data_ble[53] = d.battR_pct;
  data_ble[54] = d.batt1_pct;
  data_ble[55] = d.batt2_pct;
  data_ble[56] = d.batt3_pct;
  data_ble[57] = d.batt4_pct;

  data_ble[58] = (uint8_t)d.motor_rpm_L_q;
  data_ble[59] = (uint8_t)d.motor_rpm_R_q;
  data_ble[60] = d.motor_telem_flags;
}

static inline void ble_pack_rpi_uplink(uint8_t* data_ble, const uint8_t* rpi_data, uint8_t len) {
  if (len > 40) len = 40;
  memcpy(&data_ble[61], rpi_data, len);
}

struct TelemetryExt {
  uint8_t  flags;
  uint16_t sample_id;
  int16_t  phys_pwr_L100, phys_pwr_R100;
  int16_t  sync_ang_L100, sync_ang_R100;
  int16_t  sync_vel_L10, sync_vel_R10;
  int16_t  sync_cmd_L100, sync_cmd_R100;
  int16_t  ctrl_pwr_L100, ctrl_pwr_R100;
  uint8_t  age_ms_10;
};

static inline void ble_pack_telem_ext(uint8_t* data_ble, const TelemetryExt& d) {
  const int b = BLE_TELEM_EXT_OFFSET;
  data_ble[b + 0] = 'X';
  data_ble[b + 1] = 'T';
  data_ble[b + 2] = 0x01;  // version
  data_ble[b + 3] = d.flags;
  put_i16(data_ble, b + 4, (int16_t)d.sample_id);
  put_i16(data_ble, b + 6, d.phys_pwr_L100);
  put_i16(data_ble, b + 8, d.phys_pwr_R100);
  put_i16(data_ble, b + 10, d.sync_ang_L100);
  put_i16(data_ble, b + 12, d.sync_ang_R100);
  put_i16(data_ble, b + 14, d.sync_vel_L10);
  put_i16(data_ble, b + 16, d.sync_vel_R10);
  put_i16(data_ble, b + 18, d.sync_cmd_L100);
  put_i16(data_ble, b + 20, d.sync_cmd_R100);
  put_i16(data_ble, b + 22, d.ctrl_pwr_L100);
  put_i16(data_ble, b + 24, d.ctrl_pwr_R100);
  data_ble[b + 26] = d.age_ms_10;
}

struct DownlinkFrame {

  uint8_t  algo_select;     // [0]
  uint8_t  brand_request;   // [1]
  bool     imu_reinit;      // ctrl_flags bit0
  bool     motor_reinit;    // ctrl_flags bit1
  uint8_t  dir_bits;        // ctrl_flags bit2-3
  float    max_torque_cfg;  // [3..4] / 100
  float    filter_fc_hz;
  float    torque_filter_fc_hz;
  float    input_filter_alpha;
  float    torque_filter_alpha;
  uint8_t  filter_flags;
  uint8_t  eg_legacy_flags;

  float output_scale;     // [5..6]
  float flex_factor;   // [7..8]
  float ext_factor;    // [9..10]
  uint8_t delay_idx;// [11]
  int8_t phase_offset_L;    // [12]
  int8_t phase_offset_R;    // [13]
  float gate_k;             // [14..15]
  float gate_p_on;          // [16..17]
  float lead_frac;          // [18..19]
  float ext_phase_frac_L;   // [20..21]
  float ext_phase_frac_R;   // [22..23]
  float e_gain;           // [24..25]
  float scale_all;          // [26..27]

  float k_gain;          // [5..6]
  int16_t sam_delay_ms;     // [7..8]

  float test_torque_Nm;     // [5..6] amplitude
  uint8_t test_waveform;    // [7] 0=const, 1=sin
  float test_freq_hz;       // [8..9]

  float osc_amp;         // [5..6]   Nm
  float sogi_phi_lead_deg;   // [7..8]   deg
  float sogi_amp_min;        // [9..10]  deg/s
  float sogi_amp_on;         // [11..12] deg/s
  float sogi_amp_off;        // [13..14] deg/s
  float sogi_move_on_sec;    // [15..16] s
  float sogi_move_off_sec;   // [17..18] s

  float imufree_amplitude_Nm;   // [5..6]   Nm
  float imufree_base_phase_deg; // [7..8]   deg
  bool  imufree_mirror_R;       // [9] bit0
  bool  imufree_auto_phase;

  bool    auto_delay_enable;  // payload[28] bit0
  int16_t eg_post_delay_ms;

  uint8_t rpi_passthru[40]; // [58..97]
  bool    has_rpi_data;
};

static inline DownlinkFrame parse_downlink(const uint8_t* payload) {
  DownlinkFrame d;
  memset(&d, 0, sizeof(d));

  d.algo_select    = payload[0];
  d.brand_request  = payload[1];

  uint8_t flags    = payload[2];
  d.imu_reinit     = (flags & 0x01) != 0;
  d.motor_reinit   = (flags & 0x02) != 0;
  d.dir_bits       = (flags >> 2) & 0x03;

  d.max_torque_cfg = get_i16(payload, 3) / 100.0f;
  d.filter_fc_hz = get_i16(payload, 31) / 100.0f;
  if (!(d.filter_fc_hz > 0.0f)) d.filter_fc_hz = 5.0f;
  d.torque_filter_fc_hz = get_i16(payload, 34) / 100.0f;
  if (!(d.torque_filter_fc_hz > 0.0f)) d.torque_filter_fc_hz = d.filter_fc_hz;
  d.filter_flags = payload[98];
  d.input_filter_alpha = get_i16(payload, 99) / 1000.0f;
  if (d.input_filter_alpha <= 0.0f || d.input_filter_alpha > 1.0f) d.input_filter_alpha = 0.20f;
  d.torque_filter_alpha = get_i16(payload, 101) / 1000.0f;
  if (d.torque_filter_alpha <= 0.0f || d.torque_filter_alpha > 1.0f) d.torque_filter_alpha = 0.20f;
  d.eg_legacy_flags = payload[33];

  switch (d.algo_select) {
    case ALGO_ASSIST:
      d.output_scale    = get_i16(payload, 5)  / 100.0f;
      d.flex_factor  = get_i16(payload, 7)  / 100.0f;
      d.ext_factor   = get_i16(payload, 9)  / 100.0f;
      d.delay_idx = payload[11];
      d.phase_offset_L    = (int8_t)payload[12];
      d.phase_offset_R    = (int8_t)payload[13];
      d.gate_k            = get_i16(payload, 14) / 100.0f;
      d.gate_p_on         = get_i16(payload, 16) / 100.0f;
      d.lead_frac         = get_i16(payload, 18) / 1000.0f;
      d.ext_phase_frac_L  = get_i16(payload, 20) / 1000.0f;
      d.ext_phase_frac_R  = get_i16(payload, 22) / 1000.0f;
      d.e_gain          = get_i16(payload, 24) / 100.0f;
      d.scale_all         = get_i16(payload, 26) / 100.0f;
      break;

    case ALGO_BASIC:
      d.k_gain    = get_i16(payload, 5) / 100.0f;
      d.sam_delay_ms = get_i16(payload, 7);
      break;

    case ALGO_POLICY:

      break;

    case ALGO_SIGNAL:
      d.test_torque_Nm = get_i16(payload, 5) / 100.0f;
      d.test_waveform  = payload[7];
      d.test_freq_hz   = get_i16(payload, 8) / 100.0f;
      break;

    case ALGO_OSC:
      d.osc_amp        = get_i16(payload, 5) / 100.0f;
      d.sogi_phi_lead_deg  = get_i16(payload, 7) / 100.0f;
      d.sogi_amp_min       = get_i16(payload, 9) / 10.0f;
      d.sogi_amp_on        = get_i16(payload, 11) / 10.0f;
      d.sogi_amp_off       = get_i16(payload, 13) / 10.0f;
      d.sogi_move_on_sec   = get_i16(payload, 15) / 1000.0f;
      d.sogi_move_off_sec  = get_i16(payload, 17) / 1000.0f;
      break;

    case ALGO_AUTO: {
      d.imufree_amplitude_Nm   = get_i16(payload, 5) / 100.0f;
      d.imufree_base_phase_deg = get_i16(payload, 7) / 10.0f;
      uint8_t df = payload[9];
      d.imufree_mirror_R   = (df & 0x01) != 0;
      d.imufree_auto_phase = (df & 0x02) != 0;
      break;
    }
  }

  d.auto_delay_enable = (payload[28] & 0x01) != 0;
  d.eg_post_delay_ms  = get_i16(payload, 29);

  memcpy(d.rpi_passthru, &payload[58], 40);

  d.has_rpi_data = false;
  for (int i = 0; i < 40; i++) {
    if (d.rpi_passthru[i] != 0) { d.has_rpi_data = true; break; }
  }

  return d;
}

#endif
