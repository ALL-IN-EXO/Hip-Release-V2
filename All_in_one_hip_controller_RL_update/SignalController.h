#ifndef CONTROLLER_TEST_H
#define CONTROLLER_TEST_H

#include "Controller.h"

class SignalController : public Controller {
public:
  SignalController()
    : amplitude_(0.0f), waveform_(0), freq_hz_(1.0f), phase_(0.0f) {}

  void compute(const ControlInput& in, ControlOutput& out) override {
    float torque = 0.0f;
    if (waveform_ == 0) {
      torque = amplitude_;
    } else {

      phase_ += 2.0f * 3.14159265f * freq_hz_ * in.Ts;
      if (phase_ > 6.2831853f) phase_ -= 6.2831853f;
      torque = amplitude_ * sinf(phase_);
    }
    out.tau_L = torque;
    out.tau_R = torque;
  }

  void parse_params(const DownlinkFrame& dl) override {
    amplitude_ = dl.test_torque_Nm;
    if (amplitude_ > 15.0f)  amplitude_ = 15.0f;
    if (amplitude_ < -15.0f) amplitude_ = -15.0f;

    uint8_t new_waveform = dl.test_waveform;
    if (new_waveform != waveform_) {
      phase_ = 0.0f;
    }
    waveform_ = new_waveform;

    freq_hz_ = dl.test_freq_hz;
    if (freq_hz_ < 0.1f) freq_hz_ = 0.1f;
    if (freq_hz_ > 10.0f) freq_hz_ = 10.0f;
  }

  void reset() override {
    amplitude_ = 0.0f;
    phase_ = 0.0f;
    waveform_ = 0;
  }

  const char* name() const override { return "Signal"; }
  AlgoID id() const override { return ALGO_SIGNAL; }

private:
  float   amplitude_;
  uint8_t waveform_;     // 0=constant, 1=sin
  float   freq_hz_;
  float   phase_;
};

#endif
