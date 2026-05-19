#include "BasicController.h"
#include <math.h>

BasicController::BasicController() {
  k_gain_         = 10.0f;

  base_delay_ms_ = 250.0f;
  LTx_filt_      = 0.0f;
  RTx_filt_      = 0.0f;
  filt_inited_   = false;
  reset();
}

void BasicController::reset() {
  memset(delay_buf_, 0, sizeof(delay_buf_));
  buf_idx_ = 0;
  LTx_filt_ = 0.0f;
  RTx_filt_ = 0.0f;
  filt_inited_ = false;
  ado_.reset(base_delay_ms_);
}

void BasicController::parse_params(const DownlinkFrame& dl) {
  k_gain_ = dl.k_gain;
  if (k_gain_ < 0.0f)  k_gain_ = 0.0f;
  if (k_gain_ > 20.0f) k_gain_ = 20.0f;

  base_delay_ms_ = (float)dl.sam_delay_ms;
  if (base_delay_ms_ < 0.0f)    base_delay_ms_ = 0.0f;
  if (base_delay_ms_ > 1500.0f) base_delay_ms_ = 1500.0f;

  ado_.set_config(dl.auto_delay_enable, base_delay_ms_);
}

void BasicController::compute(const ControlInput& in, ControlOutput& out) {
  const float DEG2RAD = PI / 180.0f;

  const float ALPHA_LPF = 0.05f;
  if (!filt_inited_) {
    LTx_filt_ = in.LTx;
    RTx_filt_ = in.RTx;
    filt_inited_ = true;
  } else {
    LTx_filt_ = ALPHA_LPF * in.LTx + (1.0f - ALPHA_LPF) * LTx_filt_;
    RTx_filt_ = ALPHA_LPF * in.RTx + (1.0f - ALPHA_LPF) * RTx_filt_;
  }

  float y_src = sinf(RTx_filt_ * DEG2RAD) - sinf(LTx_filt_ * DEG2RAD);
  float tau_src = k_gain_ * y_src;

  ado_.push_sample(tau_src, -tau_src, in.LTAVx, in.RTAVx);

  float eff_delay_ms = 0.5f * (ado_.delay_ms_L + ado_.delay_ms_R);

  delay_buf_[buf_idx_] = y_src;

  int delay_samples = (int)lrintf(eff_delay_ms / (1000.0f * in.Ts));
  if (delay_samples < 0) delay_samples = 0;
  if (delay_samples >= SAM_DELAY_BUF) delay_samples = SAM_DELAY_BUF - 1;

  int read_idx = buf_idx_ - delay_samples;
  if (read_idx < 0) read_idx += SAM_DELAY_BUF;

  float y_delayed = delay_buf_[read_idx];
  buf_idx_ = (buf_idx_ + 1) % SAM_DELAY_BUF;

  float tau = k_gain_ * y_delayed;

  float max_abs = fabsf(in.max_torque_cfg);
  if (tau >  max_abs) tau =  max_abs;
  if (tau < -max_abs) tau = -max_abs;

  out.tau_L =  tau;
  out.tau_R = -tau;
}

void BasicController::tick_auto_delay(unsigned long now_us, float gait_freq_hz_hz) {
  ado_.tick(now_us, gait_freq_hz_hz);
}

void BasicController::fill_ble_status(uint8_t* buf40) const {
  ado_.fill_ble_status(buf40, 1.0f);
}
