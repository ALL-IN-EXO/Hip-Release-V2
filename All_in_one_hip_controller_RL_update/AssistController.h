#ifndef CONTROLLER_EG_H
#define CONTROLLER_EG_H

#include "Controller.h"
#include "DelayOptimizer.h"

#define EG_DELAY_BUF      100
#define EG_EXT_BUF        400
#define EG_POST_DELAY_BUF 200

class AssistController : public Controller {
public:
  AssistController();

  void compute(const ControlInput& in, ControlOutput& out) override;
  void parse_params(const DownlinkFrame& dl) override;
  void reset() override;
  const char* name() const override { return "Assist"; }
  AlgoID id() const override { return ALGO_ASSIST; }

  void tick_auto_delay(unsigned long now_us, float gait_freq_hz_hz);

  void fill_ble_status(uint8_t* buf40) const;

  // AssistController.cpp.)
  bool legacy_internal_lpf_enabled() const { return true; }

  DelayOptimizer ado_;

private:

  float output_scale_;
  float flex_factor_;
  float ext_factor_;
  float delay_idx_;
  int8_t phase_offset_L_;
  int8_t phase_offset_R_;
  float gate_k_;
  float gate_p_on_;
  float lead_frac_;
  float ext_phase_frac_L_;
  float ext_phase_frac_R_;
  float e_gain_;
  float scale_all_;
  float post_delay_ms_base_;

  double RLTx_delay_[EG_DELAY_BUF];
  int    doi_;

  float  flexL_hist_[EG_EXT_BUF];
  float  flexR_hist_[EG_EXT_BUF];
  int    ext_i_;

  float  xL_prev_;
  float  xR_prev_;
  float  tau_cmd_L_filt_;
  float  tau_cmd_R_filt_;

  float  post_buf_L_[EG_POST_DELAY_BUF];
  float  post_buf_R_[EG_POST_DELAY_BUF];
  int    post_buf_idx_;

  static float smooth_gate_p(float x, float k, float p_on);
  static float lead_predict(float x, float x_prev, float lead_ms, float Ts);
};

#endif
