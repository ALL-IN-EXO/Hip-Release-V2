#ifndef CONTROLLER_IMUFREE_H
#define CONTROLLER_IMUFREE_H

#include "Controller.h"

#define IMUFREE_BUF_LEN 1200

static const int   IMUFREE_COLD_N_CANDS        = 24;
static const float IMUFREE_COLD_WINDOW_CYCLES  = 2.0f;
static const float IMUFREE_STEADY_HALF_DEG     = 60.0f;
static const float IMUFREE_STEADY_STEP_DEG     = 12.0f;
static const float IMUFREE_STEADY_WINDOW_CYCLES= 4.0f;
static const float IMUFREE_STEADY_WINDOW_MIN_S = 4.0f;
static const float IMUFREE_STEADY_WINDOW_MAX_S = 12.0f;
static const float IMUFREE_STEADY_UPDATE_S     = 1.0f;
static const float IMUFREE_STEADY_DWELL_S      = 3.0f;
static const float IMUFREE_PPR_TARGET          = 0.95f;
static const float IMUFREE_PPR_FLOOR           = 0.55f;

static const float IMUFREE_VEL_CLIP_FRAC       = 0.97f;
static const float IMUFREE_CTRL_HZ             = 100.0f;
static const float IMUFREE_TWO_PI              = 6.28318530718f;
static const float IMUFREE_DEG2RAD             = 0.01745329252f;

static const float IMUFREE_GAIT_DRIFT_BUDGET   = 0.30f;
static const float IMUFREE_GAIT_DRIFT_HORIZON_S= 2.0f;
static const float IMUFREE_FAULT_HOLD_S        = 5.0f;
static const float IMUFREE_RAMP_CYCLES         = 1.0f;

static const float IMUFREE_GAIT_LPF_ALPHA      = 0.9f;
static const float IMUFREE_GAIT_PEAK_DECAY_S   = 5.0f;
static const float IMUFREE_GAIT_HYST_FRAC      = 0.20f;
static const float IMUFREE_GAIT_PEAK_MIN       = 20.0f;
static const float IMUFREE_GAIT_MIN_DT_US      = 250000.0f;
static const float IMUFREE_GAIT_MAX_DT_US      = 2000000.0f;

class AutonomousController : public Controller {
public:

  bool   auto_phase;
  bool   cold_started_L;
  bool   cold_started_R;
  float  phi_offset_L_rad;
  float  phi_offset_R_rad;
  float  cur_ratio_L;
  float  cur_ratio_R;
  float  cur_pos_per_s_L;
  float  cur_pos_per_s_R;
  float  cur_neg_per_s_L;
  float  cur_neg_per_s_R;
  bool   motion_valid_L;
  bool   motion_valid_R;
  float  amplitude_Nm;
  float  base_phase_deg;
  bool   mirror_R;

  float  local_gait_freq_hz;     // Hz
  bool   local_gait_inited;
  float  local_peak_abs_vel;

  AutonomousController();

  void compute(const ControlInput& in, ControlOutput& out) override;
  void parse_params(const DownlinkFrame& dl) override;
  void reset() override;
  const char* name() const override { return "Auto"; }
  AlgoID id() const override { return ALGO_AUTO; }

  void tick_auto_phase(unsigned long now_us, float gait_freq_hz_hz);

  void fill_ble_status(uint8_t* buf40) const;

private:

  float phi_;            // [0, 2π)
  float ramp_;           // [0, 1]
  float last_amp_cmd_;

  float gait_lpf_state_;
  bool  gait_lpf_inited_;
  bool  gait_armed_;
  unsigned long gait_last_cross_us_;

  void update_gait_estimator(float omega_mix, unsigned long now_us);

  float phi_buf_L_[IMUFREE_BUF_LEN];
  float omega_buf_L_[IMUFREE_BUF_LEN];
  float phi_buf_R_[IMUFREE_BUF_LEN];
  float omega_buf_R_[IMUFREE_BUF_LEN];
  int   buf_head_;
  int   buf_count_;

  unsigned long last_eval_us_;
  unsigned long last_change_us_L_;
  unsigned long last_change_us_R_;
  unsigned long fault_hold_until_us_;

  float gait_freq_hz_anchor_;
  unsigned long gait_anchor_us_;

  struct Metrics { float ratio; float pos_per_s; float neg_per_s; bool valid; };
  Metrics compute_metrics(const float* phi_buf, const float* omega_buf,
                          float phi_off, int window_frames) const;
  bool cold_start_leg(const float* phi_buf, const float* omega_buf,
                      float& phi_off_out, Metrics& best_m,
                      int window_frames) const;
  bool steady_step_leg(const float* phi_buf, const float* omega_buf,
                       float& phi_off, Metrics& cur_m,
                       int window_frames, unsigned long now_us,
                       unsigned long& last_change_us) const;
};

#endif
