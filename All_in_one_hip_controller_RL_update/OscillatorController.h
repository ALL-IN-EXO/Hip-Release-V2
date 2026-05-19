#ifndef CONTROLLER_SOGI_H
#define CONTROLLER_SOGI_H

#include "Controller.h"
#include "DelayOptimizer.h"

class OscillatorController : public Controller {
public:
  OscillatorController();

  void compute(const ControlInput& in, ControlOutput& out) override;
  void parse_params(const DownlinkFrame& dl) override;
  void reset() override;
  const char* name() const override { return "Osc"; }
  AlgoID id() const override { return ALGO_OSC; }

  void tick_auto_delay(unsigned long now_us, float gait_freq_hz_hz);

  void fill_ble_status(uint8_t* buf40) const;

  DelayOptimizer ado_;

private:
  enum MotionState : uint8_t {
    MOTION_STOPPED = 0,
    MOTION_MOVING  = 1,
  };

  float osc_amp_;          // Nm
  float phi_lead_rad_;
  float amp_min_;         // deg/s
  float amp_on_;          // deg/s
  float amp_off_;         // deg/s
  float move_on_sec_;     // s
  float move_off_sec_;    // s

  float filter_fc_hz_;
  bool  filter_vel_on_;
  bool  filter_butter_;

  float sym_score_;
  bool  is_bilateral_;

  float stand_hold_elapsed_s_;

  struct Sogi {
    float wn;
    float x1;
    float x2;
  };
  Sogi L_;
  Sogi R_;

  float amp_peak_L_;
  float amp_peak_R_;
  float amp_hold_L_;
  float amp_hold_R_;
  float sin_prev_L_;
  float sin_prev_R_;

  float ramp_elapsed_;

  MotionState motion_state_;
  float moving_candidate_s_;
  float stopped_candidate_s_;
  float stop_hold_elapsed_s_;

  void update_motion_state(float ampL, float ampR, float dt);

  struct ZcTracker {
    float prev_v;
    float since_last_cross_s;
    float fake_window_elapsed_s;
    float hold_elapsed_s;
    uint8_t fake_count_in_window;
    bool initialized;
  };
  ZcTracker zc_L_;
  ZcTracker zc_R_;

  static void reset_zc_tracker(ZcTracker& z);
  static bool update_zc_tracker(ZcTracker& z, float v, float dt);

  static void step_sogi(Sogi& s, float omega, float dt,
                        float phi_lead_rad,
                        float& sin_lead_out, float& amp_out);
};

#endif
