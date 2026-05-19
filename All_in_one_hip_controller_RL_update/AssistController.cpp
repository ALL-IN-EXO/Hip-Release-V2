#include "AssistController.h"
#include <math.h>

AssistController::AssistController() {

  output_scale_   = 1.0f;
  flex_factor_ = 1.0f;
  ext_factor_  = 1.0f;

  delay_idx_= 40.0f;
  phase_offset_L_   = 0;
  phase_offset_R_   = 0;
  gate_k_           = 1.0f;
  gate_p_on_        = 8.0f;
  lead_frac_        = 0.06f;
  ext_phase_frac_L_ = 0.3f;
  ext_phase_frac_R_ = 0.3f;
  e_gain_         = 0.5f;
  scale_all_        = 0.2f;
  post_delay_ms_base_ = 0.0f;

  reset();
}

void AssistController::reset() {
  memset(RLTx_delay_, 0, sizeof(RLTx_delay_));
  memset(flexL_hist_, 0, sizeof(flexL_hist_));
  memset(flexR_hist_, 0, sizeof(flexR_hist_));
  memset(post_buf_L_, 0, sizeof(post_buf_L_));
  memset(post_buf_R_, 0, sizeof(post_buf_R_));
  doi_         = 0;
  ext_i_       = 0;
  post_buf_idx_ = 0;
  xL_prev_ = 0.0f;
  xR_prev_ = 0.0f;
  tau_cmd_L_filt_ = 0.0f;
  tau_cmd_R_filt_ = 0.0f;
  ado_.reset(post_delay_ms_base_);
}

void AssistController::parse_params(const DownlinkFrame& dl) {

  output_scale_    = dl.output_scale;
  if (output_scale_ <= 0.0f) output_scale_ = 1.0f;
  if (output_scale_ > 10.0f) output_scale_ = 10.0f;

  flex_factor_  = dl.flex_factor;
  if (flex_factor_ < -3.0f) flex_factor_ = -3.0f;
  if (flex_factor_ >  3.0f) flex_factor_ =  3.0f;

  ext_factor_   = dl.ext_factor;
  if (ext_factor_ < -3.0f) ext_factor_ = -3.0f;
  if (ext_factor_ >  3.0f) ext_factor_ =  3.0f;

  delay_idx_ = dl.delay_idx;
  if (delay_idx_ < 0.0f)  delay_idx_ = 0.0f;
  if (delay_idx_ > 99.0f) delay_idx_ = 99.0f;
  phase_offset_L_    = dl.phase_offset_L;
  phase_offset_R_    = dl.phase_offset_R;
  gate_k_            = dl.gate_k;
  gate_p_on_         = dl.gate_p_on;
  lead_frac_         = dl.lead_frac;
  ext_phase_frac_L_  = dl.ext_phase_frac_L;
  ext_phase_frac_R_  = dl.ext_phase_frac_R;
  e_gain_          = dl.e_gain;
  scale_all_         = dl.scale_all;

  post_delay_ms_base_ = (float)dl.eg_post_delay_ms;
  if (post_delay_ms_base_ < 0.0f)    post_delay_ms_base_ = 0.0f;
  if (post_delay_ms_base_ > 1500.0f) post_delay_ms_base_ = 1500.0f;

  ado_.set_config(dl.auto_delay_enable, post_delay_ms_base_);
}

float AssistController::smooth_gate_p(float x, float k, float p_on) {
  return 0.5f * (tanhf(k * (x - p_on)) + 1.0f);
}

float AssistController::lead_predict(float x, float x_prev, float lead_ms, float Ts) {
  const float lead_s = 0.001f * lead_ms;
  float dx = (x - x_prev) / Ts;
  const float DX_MAX = 200.0f;
  if (dx >  DX_MAX) dx =  DX_MAX;
  if (dx < -DX_MAX) dx = -DX_MAX;
  return x + lead_s * dx;
}

void AssistController::compute(const ControlInput& in, ControlOutput& out) {
  const float Ts = in.Ts;

  float RLTx_filtered = (in.RTx_filtered - in.LTx_filtered) * output_scale_;

  RLTx_delay_[doi_] = RLTx_filtered;

  const float BASE_FREQ = 0.7f;
  const int base_delay_idx = (int)lrintf(delay_idx_);
  int Assist_delay_dynamic = base_delay_idx;
  if (in.gait_inited && in.gait_freq_hz > BASE_FREQ) {
    Assist_delay_dynamic = (int)lrintf((float)base_delay_idx * (BASE_FREQ / in.gait_freq_hz));
    if (Assist_delay_dynamic < 5) Assist_delay_dynamic = 5;
  }
  if (Assist_delay_dynamic < 0) Assist_delay_dynamic = 0;
  if (Assist_delay_dynamic >= EG_DELAY_BUF) Assist_delay_dynamic = EG_DELAY_BUF - 1;

  // alt path (2026-03-12): direct passthrough, no filter — too noisy in practice
  // float alt = raw_input;
  int delayindex = doi_ - Assist_delay_dynamic;
  if (delayindex < 0)             delayindex += EG_DELAY_BUF;
  else if (delayindex >= EG_DELAY_BUF) delayindex -= EG_DELAY_BUF;

  int idx_L = (delayindex + phase_offset_L_ + EG_DELAY_BUF) % EG_DELAY_BUF;
  int idx_R = (delayindex + phase_offset_R_ + EG_DELAY_BUF) % EG_DELAY_BUF;
  doi_ = (doi_ + 1) % EG_DELAY_BUF;

  const float phL = RLTx_delay_[idx_L];
  const float phR = RLTx_delay_[idx_R];

  float tau_raw_L = 0.0f, tau_raw_R = 0.0f;
  if (fabsf(phL) <= 120.0f)
    tau_raw_L = (phL >= 0.0f ? -1.0f : +1.0f) * phL;
  if (fabsf(phR) <= 120.0f)
    tau_raw_R = (phR >= 0.0f ? +1.0f : -1.0f) * phR;

  const float LTx_vel = (in.LTx_filtered - in.LTx_filtered_last) * (PI / 180.0f) / Ts;
  const float RTx_vel = (in.RTx_filtered - in.RTx_filtered_last) * (PI / 180.0f) / Ts;
  const float xL_raw = tau_raw_L * LTx_vel;
  const float xR_raw = tau_raw_R * (-RTx_vel);

  float lead_ms = 35.0f;
  if (in.gait_inited && in.gait_freq_hz > 0.01f) {
    float T_gait_ms = 1000.0f / in.gait_freq_hz;
    lead_ms = lead_frac_ * T_gait_ms;
  }
  if (lead_ms < 5.0f)   lead_ms = 5.0f;
  if (lead_ms > 120.0f) lead_ms = 120.0f;

  const float xL_prev_for_predict = xL_prev_;
  const float xR_prev_for_predict = xR_prev_;
  const float xL_pred = lead_predict(xL_raw, xL_prev_for_predict, lead_ms, Ts);
  const float xR_pred = lead_predict(xR_raw, xR_prev_for_predict, lead_ms, Ts);
  xL_prev_ = xL_raw;
  xR_prev_ = xR_raw;

  const float gate_in_L = xL_prev_;
  const float gate_in_R = xR_prev_;

  (void)xL_pred; (void)xR_pred;
  const float gate_L = smooth_gate_p(gate_in_L, gate_k_, gate_p_on_);
  const float gate_R = smooth_gate_p(gate_in_R, gate_k_, gate_p_on_);
  float tau_gate_L = tau_raw_L * gate_L;
  float tau_gate_R = tau_raw_R * gate_R;

  tau_cmd_L_filt_ = 0.85f * tau_cmd_L_filt_ + 0.15f * tau_gate_L;
  tau_cmd_R_filt_ = 0.85f * tau_cmd_R_filt_ + 0.15f * tau_gate_R;
  float S_src_L = tau_cmd_L_filt_ * scale_all_;
  float S_src_R = tau_cmd_R_filt_ * scale_all_;

  const int8_t flex_sign_L = -1;
  const int8_t flex_sign_R = +1;

  auto keep_if_flex = [](float S, int8_t sign) {
    return ((sign > 0) ? (S > 0.0f) : (S < 0.0f)) ? S : 0.0f;
  };
  float flexL_now = keep_if_flex(S_src_L, flex_sign_L);
  float flexR_now = keep_if_flex(S_src_R, flex_sign_R);

  // experiment 2026-04-05: skip phase offset entirely. abandoned, kept just in case.
  // out = scale * in;
  int w = ext_i_ % EG_EXT_BUF;
  flexL_hist_[w] = flexL_now;
  flexR_hist_[w] = flexR_now;

  float S_L_ext = 0.0f, S_R_ext = 0.0f;
  if (in.gait_freq_hz > 0.01f) {
    float T_gait_ms = 1000.0f / in.gait_freq_hz;
    float ext_ms_L = ext_phase_frac_L_ * T_gait_ms;
    float ext_ms_R = ext_phase_frac_R_ * T_gait_ms;

    auto clamp = [](float x, float a, float b) { return (x<a)?a:((x>b)?b:x); };
    ext_ms_L = clamp(ext_ms_L, 30.0f, 1200.0f);
    ext_ms_R = clamp(ext_ms_R, 30.0f, 1200.0f);

    int extN_L = (int)lrintf(ext_ms_L / (1000.0f * Ts));
    int extN_R = (int)lrintf(ext_ms_R / (1000.0f * Ts));
    if (extN_L >= EG_EXT_BUF) extN_L = EG_EXT_BUF - 1;
    if (extN_R >= EG_EXT_BUF) extN_R = EG_EXT_BUF - 1;
    if (extN_L < 1) extN_L = 1;
    if (extN_R < 1) extN_R = 1;

    int rL = ext_i_ - extN_L;
    int rR = ext_i_ - extN_R;
    if (rL < 0) rL += ((-rL / EG_EXT_BUF) + 1) * EG_EXT_BUF;
    if (rR < 0) rR += ((-rR / EG_EXT_BUF) + 1) * EG_EXT_BUF;
    rL %= EG_EXT_BUF;
    rR %= EG_EXT_BUF;

    S_L_ext = -e_gain_ * flexL_hist_[rL];
    S_R_ext = -e_gain_ * flexR_hist_[rR];
  }

  float S_L = S_src_L + S_L_ext;
  float S_R = S_src_R + S_R_ext;

  S_L *= ext_factor_;
  S_R *= flex_factor_;

  S_L *= in.gait_freq_hz * 1.2f;
  S_R *= in.gait_freq_hz * 1.2f;

  ext_i_++;

  float max_abs = fabsf(in.max_torque_cfg);
  if (S_L >  max_abs) S_L =  max_abs;
  if (S_L < -max_abs) S_L = -max_abs;
  if (S_R >  max_abs) S_R =  max_abs;
  if (S_R < -max_abs) S_R = -max_abs;

  ado_.push_sample(S_L, -S_R, in.LTAVx, in.RTAVx);

  post_buf_L_[post_buf_idx_] = S_L;
  post_buf_R_[post_buf_idx_] = S_R;

  auto read_post = [&](const float* buf, float delay_ms) -> float {
    int d_frames = (int)lrintf(delay_ms / (1000.0f * in.Ts));
    if (d_frames < 0) d_frames = 0;
    if (d_frames >= EG_POST_DELAY_BUF) d_frames = EG_POST_DELAY_BUF - 1;
    int ridx = post_buf_idx_ - d_frames;
    if (ridx < 0) ridx += EG_POST_DELAY_BUF;
    return buf[ridx];
  };

  float tau_L_delayed = read_post(post_buf_L_, ado_.delay_ms_L);
  float tau_R_delayed = read_post(post_buf_R_, ado_.delay_ms_R);

  post_buf_idx_ = (post_buf_idx_ + 1) % EG_POST_DELAY_BUF;

  out.tau_L = tau_L_delayed;
  out.tau_R = -tau_R_delayed;
}

void AssistController::tick_auto_delay(unsigned long now_us, float gait_freq_hz_hz) {
  ado_.tick(now_us, gait_freq_hz_hz);
}

void AssistController::fill_ble_status(uint8_t* buf40) const {
  ado_.fill_ble_status(buf40, 1.0f);
}
