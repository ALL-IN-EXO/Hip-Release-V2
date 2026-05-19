#ifndef CONTROLLER_H
#define CONTROLLER_H

#include <Arduino.h>
#include "BleFrame.h"

struct ControlInput {
  float LTx;
  float RTx;
  float LTAVx;
  float RTAVx;
  float motor_vel_L;
  float motor_vel_R;
  float LTx_filtered;
  float RTx_filtered;
  float LTx_filtered_last;
  float RTx_filtered_last;
  float gait_freq_hz;
  uint8_t gait_inited;
  float Ts;
  float max_torque_cfg;
  int8_t l_ctl_dir;
  int8_t r_ctl_dir;
  unsigned long current_time_us;
};

struct ControlOutput {
  float tau_L;
  float tau_R;
};

class Controller {
public:
  virtual ~Controller() {}

  virtual void compute(const ControlInput& in, ControlOutput& out) = 0;

  virtual void parse_params(const DownlinkFrame& dl) = 0;

  virtual void reset() = 0;

  virtual const char* name() const = 0;

  virtual AlgoID id() const = 0;
};

#endif
