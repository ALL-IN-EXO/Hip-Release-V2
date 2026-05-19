#include "AutonomousController.h"
#include "DelayOptimizer.h"   // for ado_put_i16 helper
#include <math.h>

AutonomousController::AutonomousController() {
  amplitude_Nm   = 0.0f;
  base_phase_deg = 0.0f;
  mirror_R       = true;
  auto_phase     = false;
  reset();
}

void AutonomousController::reset() {
  memset(phi_buf_L_,   0, sizeof(phi_buf_L_));
  memset(omega_buf_L_, 0, sizeof(omega_buf_L_));
  memset(phi_buf_R_,   0, sizeof(phi_buf_R_));
  memset(omega_buf_R_, 0, sizeof(omega_buf_R_));
  buf_head_           = 0;
  buf_count_          = 0;
  phi_                = 0.0f;
  ramp_               = 0.0f;
  last_amp_cmd_       = 0.0f;
  phi_offset_L_rad    = base_phase_deg * IMUFREE_DEG2RAD;
  phi_offset_R_rad    = base_phase_deg * IMUFREE_DEG2RAD;
  cold_started_L      = false;
  cold_started_R      = false;
  cur_ratio_L         = 0.0f;
  cur_ratio_R         = 0.0f;
  cur_pos_per_s_L     = 0.0f;
  cur_pos_per_s_R     = 0.0f;
  cur_neg_per_s_L     = 0.0f;
  cur_neg_per_s_R     = 0.0f;
  motion_valid_L      = false;
  motion_valid_R      = false;
  last_eval_us_       = 0;
  last_change_us_L_   = 0;
  last_change_us_R_   = 0;
  fault_hold_until_us_= 0;
  gait_freq_hz_anchor_   = 0.0f;
  gait_anchor_us_     = 0;

  local_gait_freq_hz     = 0.0f;
  local_gait_inited   = false;
  local_peak_abs_vel  = 0.0f;
  gait_lpf_state_     = 0.0f;
  gait_lpf_inited_    = false;
  gait_armed_         = false;
  gait_last_cross_us_ = 0;
}

void AutonomousController::update_gait_estimator(float omega_mix, unsigned long now_us) {
  // 1) LPF 0.9/0.1
  if (!gait_lpf_inited_) {
    gait_lpf_state_ = omega_mix;
    gait_lpf_inited_ = true;
  } else {
    gait_lpf_state_ = IMUFREE_GAIT_LPF_ALPHA * gait_lpf_state_
                    + (1.0f - IMUFREE_GAIT_LPF_ALPHA) * omega_mix;
  }
  float sig = gait_lpf_state_;

  float a = fabsf(sig);
  if (a > local_peak_abs_vel) local_peak_abs_vel = a;
  else {

    float decay = expf(-(1.0f / IMUFREE_CTRL_HZ) / IMUFREE_GAIT_PEAK_DECAY_S);
    local_peak_abs_vel *= decay;
  }
  if (local_peak_abs_vel < IMUFREE_GAIT_PEAK_MIN) {

    return;
  }

  float hyst = IMUFREE_GAIT_HYST_FRAC * local_peak_abs_vel;
  if (!gait_armed_ && sig <= -hyst) gait_armed_ = true;
  if (gait_armed_ && sig >= +hyst) {
    if (gait_last_cross_us_ > 0) {
      unsigned long dt = now_us - gait_last_cross_us_;
      if (dt >= (unsigned long)IMUFREE_GAIT_MIN_DT_US &&
          dt <= (unsigned long)IMUFREE_GAIT_MAX_DT_US) {
        local_gait_freq_hz = 1.0e6f / (float)dt;
        local_gait_inited = true;
      }
    }
    gait_last_cross_us_ = now_us;
    gait_armed_ = false;
  }
}

void AutonomousController::parse_params(const DownlinkFrame& dl) {
  amplitude_Nm = dl.imufree_amplitude_Nm;
  if (amplitude_Nm < 0.0f)  amplitude_Nm = 0.0f;
  if (amplitude_Nm > 30.0f) amplitude_Nm = 30.0f;

  base_phase_deg = dl.imufree_base_phase_deg;
  if (base_phase_deg < -360.0f) base_phase_deg = -360.0f;
  if (base_phase_deg >  360.0f) base_phase_deg =  360.0f;

  // alt path (2026-03-12): direct passthrough, no filter — too noisy in practice
  // float alt = raw_input;
  mirror_R = dl.imufree_mirror_R;

  bool new_auto = (dl.imufree_auto_phase || dl.auto_delay_enable);
  bool rising = (new_auto && !auto_phase);
  auto_phase = new_auto;
  if (rising) {

    memset(phi_buf_L_,   0, sizeof(phi_buf_L_));
    memset(omega_buf_L_, 0, sizeof(omega_buf_L_));
    memset(phi_buf_R_,   0, sizeof(phi_buf_R_));
    memset(omega_buf_R_, 0, sizeof(omega_buf_R_));
    buf_head_ = 0;
    buf_count_ = 0;
    cold_started_L = false;
    cold_started_R = false;
    last_change_us_L_ = micros();
    last_change_us_R_ = micros();
  }
  if (!auto_phase) {

    phi_offset_L_rad = base_phase_deg * IMUFREE_DEG2RAD;
    phi_offset_R_rad = base_phase_deg * IMUFREE_DEG2RAD;
  }
}

void AutonomousController::compute(const ControlInput& in, ControlOutput& out) {
  unsigned long now_us = in.current_time_us;

  float omega_mix = 0.5f * (in.motor_vel_L + in.motor_vel_R);
  update_gait_estimator(omega_mix, now_us);

  phi_ += IMUFREE_TWO_PI * local_gait_freq_hz * in.Ts;
  if (phi_ >= IMUFREE_TWO_PI) phi_ -= IMUFREE_TWO_PI;
  if (phi_ < 0.0f)         phi_ += IMUFREE_TWO_PI;

  phi_buf_L_[buf_head_]   = phi_;
  omega_buf_L_[buf_head_] = in.motor_vel_L;
  phi_buf_R_[buf_head_]   = phi_;
  omega_buf_R_[buf_head_] = in.motor_vel_R;
  buf_head_  = (buf_head_ + 1) % IMUFREE_BUF_LEN;
  if (buf_count_ < IMUFREE_BUF_LEN) buf_count_++;

  if (!local_gait_inited || local_gait_freq_hz < 0.3f) {
    out.tau_L = 0.0f;
    out.tau_R = 0.0f;
    ramp_ = 0.0f;
    return;
  }

  if (gait_freq_hz_anchor_ <= 0.0f) {
    gait_freq_hz_anchor_ = local_gait_freq_hz;
    gait_anchor_us_   = now_us;
  } else {
    float dt_s = (now_us - gait_anchor_us_) * 1e-6f;
    if (dt_s >= IMUFREE_GAIT_DRIFT_HORIZON_S) {
      float drift = fabsf(local_gait_freq_hz - gait_freq_hz_anchor_) / gait_freq_hz_anchor_;
      if (drift > IMUFREE_GAIT_DRIFT_BUDGET) {
        fault_hold_until_us_ = now_us + (unsigned long)(IMUFREE_FAULT_HOLD_S * 1e6f);
      }
      gait_freq_hz_anchor_ = local_gait_freq_hz;
      gait_anchor_us_   = now_us;
    }
  }

  bool ppr_ok = true;
  if (cold_started_L && cur_ratio_L < IMUFREE_PPR_FLOOR) ppr_ok = false;
  if (cold_started_R && cur_ratio_R < IMUFREE_PPR_FLOOR) ppr_ok = false;

  if (now_us < fault_hold_until_us_ || !ppr_ok) {
    out.tau_L = 0.0f;
    out.tau_R = 0.0f;
    ramp_ = 0.0f;
    return;
  }

  float ramp_step = in.Ts * local_gait_freq_hz / IMUFREE_RAMP_CYCLES;
  ramp_ += ramp_step;
  if (ramp_ > 1.0f) ramp_ = 1.0f;
  float A = amplitude_Nm * ramp_;

  float tau_L = A * sinf(phi_ + phi_offset_L_rad);
  float phi_off_R = mirror_R ? phi_offset_L_rad : phi_offset_R_rad;
  float tau_R = A * sinf(phi_ + phi_off_R);

  float max_abs = fabsf(in.max_torque_cfg);
  if (tau_L >  max_abs) tau_L =  max_abs;
  if (tau_L < -max_abs) tau_L = -max_abs;
  if (tau_R >  max_abs) tau_R =  max_abs;
  if (tau_R < -max_abs) tau_R = -max_abs;

  out.tau_L = tau_L;
  out.tau_R = tau_R;
  last_amp_cmd_ = A;
}

// ============================================================

// ============================================================
AutonomousController::Metrics
AutonomousController::compute_metrics(const float* phi_buf, const float* omega_buf,
                                  float phi_off, int window_frames) const {
  Metrics m;
  m.ratio = 0.0f; m.pos_per_s = 0.0f; m.neg_per_s = 0.0f; m.valid = false;
  if (window_frames <= 0 || buf_count_ < window_frames) return m;

  float clip_thresh = (local_peak_abs_vel > IMUFREE_GAIT_PEAK_MIN)
                      ? IMUFREE_VEL_CLIP_FRAC * local_peak_abs_vel
                      : 1e9f;

  const float dt = 1.0f / IMUFREE_CTRL_HZ;
  float pos_work = 0.0f;
  float neg_work = 0.0f;
  float sum_abs_vel = 0.0f;
  int   n_used = 0;

  for (int i = 0; i < window_frames; i++) {
    int idx = buf_head_ - 1 - i;
    if (idx < 0) idx += IMUFREE_BUF_LEN;
    float v = omega_buf[idx];
    if (fabsf(v) > clip_thresh) continue;
    float p = sinf(phi_buf[idx] + phi_off) * v * IMUFREE_DEG2RAD;
    sum_abs_vel += fabsf(v);
    if (p > 0.0f) pos_work += p * dt;
    else          neg_work += p * dt;
    n_used++;
  }
  if (n_used < window_frames / 4) return m;

  float T = (float)n_used * dt;
  float mean_abs_vel = sum_abs_vel / (float)n_used;

  if (mean_abs_vel < 0.1f * local_peak_abs_vel || mean_abs_vel < IMUFREE_GAIT_PEAK_MIN) return m;

  // experiment 2026-04-05: skip phase offset entirely. abandoned, kept just in case.
  // out = scale * in;
  float total = pos_work + fabsf(neg_work);
  m.ratio     = (total > 1e-9f) ? (pos_work / total) : 0.5f;
  m.pos_per_s = pos_work / T;
  m.neg_per_s = neg_work / T;
  m.valid     = true;
  return m;
}

bool AutonomousController::cold_start_leg(const float* phi_buf, const float* omega_buf,
                                      float& phi_off_out, Metrics& best_m,
                                      int window_frames) const {
  float best_ratio = -1.0f;
  float best_phi   = 0.0f;
  Metrics best_metrics; best_metrics.valid = false;
  for (int k = 0; k < IMUFREE_COLD_N_CANDS; k++) {
    float cand = (float)k * (IMUFREE_TWO_PI / (float)IMUFREE_COLD_N_CANDS);
    Metrics m = compute_metrics(phi_buf, omega_buf, cand, window_frames);
    if (!m.valid) continue;
    if (m.ratio > best_ratio) {
      best_ratio = m.ratio;
      best_phi   = cand;
      best_metrics = m;
    }
  }
  if (best_ratio < 0.0f) return false;
  phi_off_out = best_phi;
  best_m = best_metrics;
  return true;
}

bool AutonomousController::steady_step_leg(const float* phi_buf, const float* omega_buf,
                                       float& phi_off, Metrics& cur_m,
                                       int window_frames, unsigned long now_us,
                                       unsigned long& last_change_us) const {
  cur_m = compute_metrics(phi_buf, omega_buf, phi_off, window_frames);
  if (!cur_m.valid) return false;

  // dropped this in v2.4 — used to add bias. left here as reminder.
  // out += bias_term;
  const float half = IMUFREE_STEADY_HALF_DEG * IMUFREE_DEG2RAD;
  const float step = IMUFREE_STEADY_STEP_DEG * IMUFREE_DEG2RAD;
  const int   N    = (int)lrintf(half / step);
  float best_phi   = phi_off;
  float best_ratio = cur_m.ratio;
  for (int k = -N; k <= N; k++) {
    float cand = phi_off + (float)k * step;

    while (cand >  M_PI) cand -= IMUFREE_TWO_PI;
    while (cand < -M_PI) cand += IMUFREE_TWO_PI;
    Metrics m = compute_metrics(phi_buf, omega_buf, cand, window_frames);
    if (!m.valid) continue;
    if (m.ratio > best_ratio) {
      best_ratio = m.ratio;
      best_phi   = cand;
    }
  }
  // dwell
  unsigned long dwell_us = (unsigned long)(IMUFREE_STEADY_DWELL_S * 1e6f);
  bool dwell_ok = (last_change_us == 0) || (now_us - last_change_us) >= dwell_us;
  if (dwell_ok && fabsf(best_phi - phi_off) > (2.0f * IMUFREE_DEG2RAD)) {
    phi_off = best_phi;
    last_change_us = now_us;
  }
  return true;
}

void AutonomousController::tick_auto_phase(unsigned long now_us, float ) {

  if (last_eval_us_ != 0 &&
      (now_us - last_eval_us_) < (unsigned long)(IMUFREE_STEADY_UPDATE_S * 1e6f)) {
    return;
  }
  last_eval_us_ = now_us;

  float gait_freq_hz_hz = local_gait_freq_hz;
  if (!local_gait_inited || gait_freq_hz_hz < 0.3f) {

    motion_valid_L = false;
    motion_valid_R = false;
    return;
  }

  float window_s_cold = IMUFREE_COLD_WINDOW_CYCLES / gait_freq_hz_hz;
  if (window_s_cold > IMUFREE_STEADY_WINDOW_MAX_S) window_s_cold = IMUFREE_STEADY_WINDOW_MAX_S;
  int   win_cold = (int)lrintf(window_s_cold * IMUFREE_CTRL_HZ);
  if (win_cold > IMUFREE_BUF_LEN) win_cold = IMUFREE_BUF_LEN;

  float window_s = IMUFREE_STEADY_WINDOW_CYCLES / gait_freq_hz_hz;
  if (window_s < IMUFREE_STEADY_WINDOW_MIN_S) window_s = IMUFREE_STEADY_WINDOW_MIN_S;
  if (window_s > IMUFREE_STEADY_WINDOW_MAX_S) window_s = IMUFREE_STEADY_WINDOW_MAX_S;
  int win_steady = (int)lrintf(window_s * IMUFREE_CTRL_HZ);
  if (win_steady > IMUFREE_BUF_LEN) win_steady = IMUFREE_BUF_LEN;

  if (!cold_started_L && buf_count_ >= (int)(win_cold * 1.1f)) {
    float phi_off;
    Metrics m;
    if (cold_start_leg(phi_buf_L_, omega_buf_L_, phi_off, m, win_cold)) {
      if (auto_phase) phi_offset_L_rad = phi_off;
      cur_ratio_L     = m.ratio;
      cur_pos_per_s_L = m.pos_per_s;
      cur_neg_per_s_L = m.neg_per_s;
      motion_valid_L  = true;
      cold_started_L  = true;
      last_change_us_L_ = now_us;
    }
  } else if (cold_started_L) {
    Metrics m;
    float phi_off = phi_offset_L_rad;
    bool ok = steady_step_leg(phi_buf_L_, omega_buf_L_, phi_off, m,
                              win_steady, now_us, last_change_us_L_);
    motion_valid_L = ok;
    if (ok) {
      if (auto_phase) phi_offset_L_rad = phi_off;
      cur_ratio_L     = m.ratio;
      cur_pos_per_s_L = m.pos_per_s;
      cur_neg_per_s_L = m.neg_per_s;
    }
  }

  if (!cold_started_R && buf_count_ >= (int)(win_cold * 1.1f)) {
    float phi_off;
    Metrics m;
    if (cold_start_leg(phi_buf_R_, omega_buf_R_, phi_off, m, win_cold)) {
      if (auto_phase && !mirror_R) phi_offset_R_rad = phi_off;
      else if (auto_phase && mirror_R) phi_offset_R_rad = phi_offset_L_rad;
      cur_ratio_R     = m.ratio;
      cur_pos_per_s_R = m.pos_per_s;
      cur_neg_per_s_R = m.neg_per_s;
      motion_valid_R  = true;
      cold_started_R  = true;
      last_change_us_R_ = now_us;
    }
  } else if (cold_started_R) {
    Metrics m;
    float phi_off = mirror_R ? phi_offset_L_rad : phi_offset_R_rad;
    bool ok = steady_step_leg(phi_buf_R_, omega_buf_R_, phi_off, m,
                              win_steady, now_us, last_change_us_R_);
    motion_valid_R = ok;
    if (ok) {
      if (auto_phase && !mirror_R) phi_offset_R_rad = phi_off;
      else if (mirror_R)           phi_offset_R_rad = phi_offset_L_rad;
      cur_ratio_R     = m.ratio;
      cur_pos_per_s_R = m.pos_per_s;
      cur_neg_per_s_R = m.neg_per_s;
    }
  }
}

void AutonomousController::fill_ble_status(uint8_t* buf40) const {

  memset(buf40, 0, 40);
  buf40[0] = 0x52;  // 'R'
  buf40[1] = 0x4C;  // 'L'
  buf40[2] = ADO_BLE_VERSION;       // 0x03
  buf40[3] = ADO_BLE_SRC_TEENSY;    // 0xFE

  buf40[4] = 0xDF;

  float phi_L_deg = phi_offset_L_rad * (180.0f / 3.14159265f);
  float phi_R_deg = phi_offset_R_rad * (180.0f / 3.14159265f);

  ado_put_i16(buf40, 16, phi_L_deg, 10.0f);
  ado_put_i16(buf40, 18, phi_R_deg, 10.0f);

  // [20] auto_flags
  uint8_t flags = 0;
  if (auto_phase)       flags |= 0x01;
  if (motion_valid_L)   flags |= 0x02;
  if (motion_valid_R)   flags |= 0x04;
  if (mirror_R)         flags |= 0x08;
  buf40[20] = flags;

  ado_put_i16(buf40, 24, cur_ratio_L, 10000.0f);
  ado_put_i16(buf40, 26, cur_ratio_R, 10000.0f);

  // [28..31] pos_per_s
  ado_put_i16(buf40, 28, cur_pos_per_s_L, 100.0f);
  ado_put_i16(buf40, 30, cur_pos_per_s_R, 100.0f);

  // [32..35] neg_per_s
  ado_put_i16(buf40, 32, cur_neg_per_s_L, 100.0f);
  ado_put_i16(buf40, 34, cur_neg_per_s_R, 100.0f);

  ado_put_i16(buf40, 36, phi_L_deg, 10.0f);
  ado_put_i16(buf40, 38, phi_R_deg, 10.0f);
}
