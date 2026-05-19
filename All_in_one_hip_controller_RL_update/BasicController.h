#ifndef CONTROLLER_SAMSUNG_H
#define CONTROLLER_SAMSUNG_H

#include "Controller.h"
#include "DelayOptimizer.h"

#define SAM_DELAY_BUF 200

class BasicController : public Controller {
public:
  BasicController();

  void compute(const ControlInput& in, ControlOutput& out) override;
  void parse_params(const DownlinkFrame& dl) override;
  void reset() override;
  const char* name() const override { return "Basic"; }
  AlgoID id() const override { return ALGO_BASIC; }

  void tick_auto_delay(unsigned long now_us, float gait_freq_hz_hz);

  void fill_ble_status(uint8_t* buf40) const;

  bool legacy_internal_lpf_enabled() const { return true; }

  float get_delay_ms_L() const { return ado_.delay_ms_L; }
  float get_delay_ms_R() const { return ado_.delay_ms_R; }

  DelayOptimizer ado_;

private:
  float   k_gain_;
  float   base_delay_ms_;

  float LTx_filt_;
  float RTx_filt_;
  bool  filt_inited_;

  float delay_buf_[SAM_DELAY_BUF];
  int   buf_idx_;
};

#endif
