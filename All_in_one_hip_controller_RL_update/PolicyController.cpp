#include "PolicyController.h"
#include <math.h>

#define PI_SERIAL  Serial8
#define PI_BAUD    115200

static uint8_t PI_SERIAL_RX_EXTRA[512];

PolicyController::PolicyController() {
  reset();
  memset(logtag, 0, sizeof(logtag));
  memset(rpi_status_buf, 0, sizeof(rpi_status_buf));
  rpi_status_valid = false;
  bad_sync_frames = 0;
  bad_status_frames = 0;
}

void PolicyController::reset() {
  tau_pi_L_ = 0.0f;
  tau_pi_R_ = 0.0f;
  tau_pi_Lp = 0.0f;
  tau_pi_Rp = 0.0f;
  tau_pi_Ld = 0.0f;
  tau_pi_Rd = 0.0f;
  pi_connected_ = false;
  last_rx_ms_ = 0;
  rx_state_ = WAIT_HEADER1;
  rx_idx_ = 0;
  rx_pkt_type_ = 0;
  sync_valid = false;
  sync_from_pi = false;
  sync_flags = 0;
  sync_sample_id = 0;
  sync_ang_L100 = 0;
  sync_ang_R100 = 0;
  sync_vel_L10 = 0;
  sync_vel_R10 = 0;
  sync_ctrl_pwr_L100 = 0;
  sync_ctrl_pwr_R100 = 0;
}

void PolicyController::init_serial() {
  PI_SERIAL.addMemoryForRead(PI_SERIAL_RX_EXTRA, sizeof(PI_SERIAL_RX_EXTRA));
  PI_SERIAL.begin(PI_BAUD);
}

void PolicyController::parse_params(const DownlinkFrame& dl) {

}

uint8_t PolicyController::cksum8(const uint8_t* p, size_t n) {
  uint8_t s = 0;
  while (n--) s += *p++;
  return s;
}

void PolicyController::send_imu_to_pi(uint16_t t_cs, float Lpos_rad, float Rpos_rad,
                                    float Lvel, float Rvel) {

  uint8_t pkt[34];
  pkt[0] = 0xA5;
  pkt[1] = 0x5A;
  pkt[2] = 30;      // TYPE(1) + payload(29)
  pkt[3] = 0x01;    // IMU packet type

  memcpy(&pkt[4],  &t_cs,      2);
  memcpy(&pkt[6],  &Lpos_rad,  4);
  memcpy(&pkt[10], &Rpos_rad,  4);
  memcpy(&pkt[14], &Lvel,      4);
  memcpy(&pkt[18], &Rvel,      4);
  memcpy(&pkt[22], logtag,    11);

  pkt[33] = cksum8(&pkt[3], 30);
  PI_SERIAL.write(pkt, sizeof(pkt));
}

void PolicyController::send_motor_telemetry_to_pi(uint16_t t_cs,
                                                float pos_L_deg, float pos_R_deg,
                                                float rpm_L,     float rpm_R,
                                                float cur_L_A,   float cur_R_A,
                                                uint8_t flags) {

  uint8_t pkt[32];
  pkt[0] = 0xA5;
  pkt[1] = 0x5A;
  pkt[2] = 28;
  pkt[3] = 0x03;

  memcpy(&pkt[4],  &t_cs,      2);
  memcpy(&pkt[6],  &pos_L_deg, 4);
  memcpy(&pkt[10], &pos_R_deg, 4);
  memcpy(&pkt[14], &rpm_L,     4);
  memcpy(&pkt[18], &rpm_R,     4);
  memcpy(&pkt[22], &cur_L_A,   4);
  memcpy(&pkt[26], &cur_R_A,   4);
  pkt[30] = flags;

  pkt[31] = cksum8(&pkt[3], 28);
  PI_SERIAL.write(pkt, sizeof(pkt));
}

static inline int16_t _pi_clip_i16(float v, float scale) {
  long iv = (long)lrintf(v * scale);
  if (iv >  32767L) iv =  32767L;
  if (iv < -32768L) iv = -32768L;
  return (int16_t)iv;
}

void PolicyController::send_state_to_pi(uint16_t t_cs,
                                      float L_ang_deg,  float R_ang_deg,
                                      float L_vel_dps,  float R_vel_dps,
                                      float motor_pos_L_deg, float motor_pos_R_deg,
                                      float motor_rpm_L, float motor_rpm_R,
                                      float motor_cur_L_A, float motor_cur_R_A,
                                      float raw_tau_L_Nm,  float raw_tau_R_Nm,
                                      float filt_tau_L_Nm, float filt_tau_R_Nm,
                                      float final_tau_L_Nm, float final_tau_R_Nm,
                                      float gait_freq_hz_Hz, float max_torque_Nm,
                                      uint8_t active_algo_id, uint8_t flags) {
  uint8_t pkt[45];
  pkt[0] = 0xA5;
  pkt[1] = 0x5A;
  pkt[2] = 41;
  pkt[3] = 0x04;

  auto put_i16 = [&](int off, int16_t v) {
    pkt[off]   = (uint8_t)(v & 0xFF);
    pkt[off+1] = (uint8_t)((v >> 8) & 0xFF);
  };

  pkt[4] = (uint8_t)(t_cs & 0xFF);
  pkt[5] = (uint8_t)((t_cs >> 8) & 0xFF);

  put_i16( 6, _pi_clip_i16(L_ang_deg, 100.0f));
  put_i16( 8, _pi_clip_i16(R_ang_deg, 100.0f));

  put_i16(10, _pi_clip_i16(L_vel_dps, 10.0f));
  put_i16(12, _pi_clip_i16(R_vel_dps, 10.0f));

  put_i16(14, _pi_clip_i16(motor_pos_L_deg, 10.0f));
  put_i16(16, _pi_clip_i16(motor_pos_R_deg, 10.0f));

  put_i16(18, _pi_clip_i16(isnan(motor_rpm_L) ? 0.0f : motor_rpm_L, 1.0f));
  put_i16(20, _pi_clip_i16(isnan(motor_rpm_R) ? 0.0f : motor_rpm_R, 1.0f));

  put_i16(22, _pi_clip_i16(isnan(motor_cur_L_A) ? 0.0f : motor_cur_L_A, 100.0f));
  put_i16(24, _pi_clip_i16(isnan(motor_cur_R_A) ? 0.0f : motor_cur_R_A, 100.0f));

  put_i16(26, _pi_clip_i16(raw_tau_L_Nm, 100.0f));
  put_i16(28, _pi_clip_i16(raw_tau_R_Nm, 100.0f));

  put_i16(30, _pi_clip_i16(filt_tau_L_Nm, 100.0f));
  put_i16(32, _pi_clip_i16(filt_tau_R_Nm, 100.0f));

  put_i16(34, _pi_clip_i16(final_tau_L_Nm, 100.0f));
  put_i16(36, _pi_clip_i16(final_tau_R_Nm, 100.0f));

  put_i16(38, _pi_clip_i16(gait_freq_hz_Hz, 100.0f));

  put_i16(40, _pi_clip_i16(max_torque_Nm, 100.0f));
  // payload[38] active_algo_id
  pkt[42] = active_algo_id;

  // alt path (2026-03-12): direct passthrough, no filter — too noisy in practice
  // float alt = raw_input;
  pkt[43] = flags;

  pkt[44] = cksum8(&pkt[3], 41);
  PI_SERIAL.write(pkt, sizeof(pkt));
}

bool PolicyController::read_torque_from_pi() {
  
  bool got_torque = false;

  while (PI_SERIAL.available()) {
    uint8_t b = PI_SERIAL.read();

    switch (rx_state_) {
      case WAIT_HEADER1:
        if (b == 0xAA) rx_state_ = WAIT_HEADER2;
        break;

      case WAIT_HEADER2:
        if (b == 0x55 || b == 0x56 || b == 0x59) {
          rx_pkt_type_ = b;
          rx_idx_ = 2;  // header already consumed
          if (b == 0x55) {
            rx_state_ = READING_TORQUE;
            rx_torque_buf_[0] = 0xAA;
            rx_torque_buf_[1] = 0x55;
          } else if (b == 0x56) {
            rx_state_ = READING_STATUS;
            rx_status_buf_[0] = 0xAA;
            rx_status_buf_[1] = 0x56;
          } else {
            rx_state_ = READING_SYNC;
            rx_sync_buf_[0] = 0xAA;
            rx_sync_buf_[1] = 0x59;
          }
        } else {
          rx_state_ = WAIT_HEADER1;
        }
        break;

      case READING_TORQUE:
        rx_torque_buf_[rx_idx_++] = b;
        if (rx_idx_ == PI_TORQUE_SIZE) {

          int o = 2;
          memcpy(&tau_pi_L_, rx_torque_buf_ + o, 4); o += 4;
          memcpy(&tau_pi_R_, rx_torque_buf_ + o, 4); o += 4;
          memcpy(&tau_pi_Lp, rx_torque_buf_ + o, 4); o += 4;
          memcpy(&tau_pi_Ld, rx_torque_buf_ + o, 4); o += 4;
          memcpy(&tau_pi_Rp, rx_torque_buf_ + o, 4); o += 4;
          memcpy(&tau_pi_Rd, rx_torque_buf_ + o, 4);

          sync_valid = false;
          sync_from_pi = false;
          sync_flags = 0;
          last_rx_ms_ = millis();

#if DBG_PHASE1
          if (!pi_connected_) {
            Serial.printf("[RL_RX] pi RECONNECT via AA55 (torque)\r\n");
          }
#endif
          pi_connected_ = true;
          dbg_torque_frames_ok++;
          got_torque = true;
          rx_state_ = WAIT_HEADER1;
        }
        break;

      case READING_STATUS:
        rx_status_buf_[rx_idx_++] = b;
        if (rx_idx_ == PI_STATUS_SIZE) {

          // [0..1]='R''L', [2]=version(>=2), [4]=source(0/1),
          // [6]=order(1..6), [8..11]=cutoff(0..30Hz), [12..15]=scale(0..20).
          const uint8_t* p = rx_status_buf_ + 2;
          bool sane = (p[0] == 0x52 && p[1] == 0x4C && p[2] >= 2 && p[2] <= 3);
          if (sane) {
            const uint8_t src = p[4];
            const uint8_t ord = p[6];
            const uint8_t enm = p[7];
            float cutoff = 0.0f;
            float scale = 0.0f;
            memcpy(&cutoff, p + 8, 4);
            memcpy(&scale, p + 12, 4);
            sane = (src <= 1) &&
                   (ord >= 1 && ord <= 6) &&
                   ((enm & 0xF8) == 0) &&
                   isfinite(cutoff) && (cutoff >= 0.0f) && (cutoff <= 30.0f) &&
                   isfinite(scale) && (scale >= 0.0f) && (scale <= 20.0f);
          }

          if (sane) {

            memcpy(rpi_status_buf, p, 40);
            rpi_status_valid = true;
            last_rx_ms_ = millis();

#if DBG_PHASE1
            if (!pi_connected_) {
              Serial.printf("[RL_RX] pi RECONNECT via AA56 (status)\r\n");
            }
#endif
            pi_connected_ = true;
            dbg_status_frames_ok++;
          } else {
            bad_status_frames++;
          }
          rx_state_ = WAIT_HEADER1;
        }
        break;

      case READING_SYNC:
        rx_sync_buf_[rx_idx_++] = b;
        if (rx_idx_ == PI_SYNC_SIZE) {

          int o = 2;
          uint16_t tmp_sample_id;
          float tmp_tau_L, tmp_tau_R, tmp_Lp, tmp_Ld, tmp_Rp, tmp_Rd;
          int16_t tmp_ang_L, tmp_ang_R, tmp_vel_L, tmp_vel_R, tmp_pwr_L, tmp_pwr_R;

          memcpy(&tmp_sample_id, rx_sync_buf_ + o, 2); o += 2;
          memcpy(&tmp_tau_L, rx_sync_buf_ + o, 4); o += 4;
          memcpy(&tmp_tau_R, rx_sync_buf_ + o, 4); o += 4;
          memcpy(&tmp_Lp,    rx_sync_buf_ + o, 4); o += 4;
          memcpy(&tmp_Ld,    rx_sync_buf_ + o, 4); o += 4;
          memcpy(&tmp_Rp,    rx_sync_buf_ + o, 4); o += 4;
          memcpy(&tmp_Rd,    rx_sync_buf_ + o, 4); o += 4;
          memcpy(&tmp_ang_L, rx_sync_buf_ + o, 2); o += 2;
          memcpy(&tmp_ang_R, rx_sync_buf_ + o, 2); o += 2;
          memcpy(&tmp_vel_L, rx_sync_buf_ + o, 2); o += 2;
          memcpy(&tmp_vel_R, rx_sync_buf_ + o, 2); o += 2;
          memcpy(&tmp_pwr_L, rx_sync_buf_ + o, 2); o += 2;
          memcpy(&tmp_pwr_R, rx_sync_buf_ + o, 2); o += 2;
          uint8_t tmp_flags = rx_sync_buf_[o];

          const bool sane =
              (tmp_ang_L > -20000 && tmp_ang_L < 20000) &&
              (tmp_ang_R > -20000 && tmp_ang_R < 20000) &&
              (tmp_vel_L > -25000 && tmp_vel_L < 25000) &&
              (tmp_vel_R > -25000 && tmp_vel_R < 25000) &&
              (tmp_pwr_L > -30000 && tmp_pwr_L < 30000) &&
              (tmp_pwr_R > -30000 && tmp_pwr_R < 30000);

          if (sane) {
            sync_sample_id = tmp_sample_id;
            tau_pi_L_ = tmp_tau_L; tau_pi_R_ = tmp_tau_R;
            tau_pi_Lp = tmp_Lp;    tau_pi_Ld = tmp_Ld;
            tau_pi_Rp = tmp_Rp;    tau_pi_Rd = tmp_Rd;
            sync_ang_L100 = tmp_ang_L;
            sync_ang_R100 = tmp_ang_R;
            sync_vel_L10  = tmp_vel_L;
            sync_vel_R10  = tmp_vel_R;
            sync_ctrl_pwr_L100 = tmp_pwr_L;
            sync_ctrl_pwr_R100 = tmp_pwr_R;
            sync_flags = tmp_flags;
            sync_valid = true;
            sync_from_pi = true;
            last_rx_ms_ = millis();

#if DBG_PHASE1
            if (!pi_connected_) {
              Serial.printf("[RL_RX] pi RECONNECT via AA59 (sync)\r\n");
            }
#endif
            pi_connected_ = true;
            dbg_sync_frames_ok++;
            got_torque = true;
          } else {
            bad_sync_frames++;
          }
          rx_state_ = WAIT_HEADER1;
        }
        break;

      default:
        rx_state_ = WAIT_HEADER1;
        break;
    }
  }
  return got_torque;
}

void PolicyController::compute(const ControlInput& in, ControlOutput& out) {

  float Lpos = in.LTx;
  float Rpos = in.RTx;
  float Lvel = in.LTAVx;
  float Rvel = in.RTAVx;
  uint16_t t_cs = (uint16_t)((in.current_time_us / 10000UL) & 0xFFFF);

  send_imu_to_pi(t_cs, Lpos, Rpos, Lvel, Rvel);

  read_torque_from_pi();

  if (millis() - last_rx_ms_ > 500) {

    if (pi_connected_) {
      dbg_pi_disconnects++;
#if DBG_PHASE1
      Serial.printf("[RL_RX] pi DISCONNECT (timeout >500ms)\r\n");
#endif
    }
    tau_pi_L_ = 0.0f;
    tau_pi_R_ = 0.0f;
    pi_connected_ = false;
    sync_valid = false;
    sync_from_pi = false;
    sync_flags = 0;
    rpi_status_valid = false;
    memset(rpi_status_buf, 0, sizeof(rpi_status_buf));
  }

  float max_abs = fabsf(in.max_torque_cfg);
  float tL = tau_pi_L_;
  float tR = tau_pi_R_;
  if (tL >  max_abs) tL =  max_abs;
  if (tL < -max_abs) tL = -max_abs;
  if (tR >  max_abs) tR =  max_abs;
  if (tR < -max_abs) tR = -max_abs;

  out.tau_L = tL;
  out.tau_R = tR;
}
