#ifndef MOTOR_DRIVER_H
#define MOTOR_DRIVER_H

#include <Arduino.h>
#include <FlexCAN_T4.h>
#include <math.h>
#include "LowLevelSig.h"
#include "LowLevelTmotor.h"

enum MotorVendor : uint8_t {
  BRAND_NONE   = 0,
  BRAND_SIG    = 1,
  BRAND_TMOTOR = 2,

};

class MotorIO {
public:
  virtual ~MotorIO() {}

  virtual void init()  = 0;
  virtual void stop()  = 0;

  virtual void send_torque_Nm(float tau_output) = 0;

  virtual float clamp_command_torque_Nm(float tau_output) const {
    return tau_output;
  }

  virtual bool parse_feedback(const CAN_message_t &msg) = 0;

  virtual void request_feedback() {}

  virtual float  get_torque_meas()  const = 0;
  virtual float  get_pos_deg()      const = 0;
  virtual float  get_vel_deg_s()    const = 0;
  virtual float  get_temp_C()       const { return NAN; }
  virtual uint32_t get_error()      const { return 0; }

  virtual float  get_motor_current_A() const { return NAN; }
  virtual float  get_motor_speed_rpm() const { return NAN; }

  virtual MotorVendor  brand()      const = 0;
  virtual const char* brand_name() const = 0;
};

class MotorIO_Sig : public MotorIO {
  LowLevelSig hw_;
  float gear_ratio_;
  float initial_pos_rev_ = 0.0f;

public:

  MotorIO_Sig(uint8_t node_id, float gear_ratio = 9.76f)
    : hw_(node_id), gear_ratio_(gear_ratio) {}

  void init() override {

    hw_.initial_CAN();

    hw_.clear_errors();
    delay(50);
    hw_.set_controller_mode(1, 1);
    delay(50);
    hw_.set_axis_state(8);           // closed-loop
    delay(200);

    hw_.request_encoder_estimates();
    delay(20);
    CAN_message_t msg;
    uint32_t t0 = millis();
    while (millis() - t0 < 500) {
      while (hw_.Can3.read(msg)) {
        hw_.unpack_can_message(msg);
      }
      if (hw_.seen_encoder) break;
      delay(5);
    }
    initial_pos_rev_ = isnan(hw_.pos_rev) ? 0.0f : hw_.pos_rev;

    hw_.send_torque_Nm(0.0f);
    delay(50);

    for (int i = 0; i < 200; i++) {
      while (hw_.Can3.read(msg)) hw_.unpack_can_message(msg);
    }
    delay(200);
  }

  void stop() override {
    hw_.send_torque_Nm(0.0f);
  }

  void send_torque_Nm(float tau_output) override {
    hw_.send_torque_Nm(tau_output / gear_ratio_);
  }

  bool parse_feedback(const CAN_message_t &msg) override {
    return hw_.unpack_can_message(msg);
  }

  void request_feedback() override {
    hw_.request_encoder_estimates();
    hw_.request_torques();
  }

  float get_torque_meas() const override {
    return isnan(hw_.torque_measured_Nm)
           ? 0.0f
           : hw_.torque_measured_Nm * gear_ratio_;
  }

  float get_pos_deg() const override {
    float rev = isnan(hw_.pos_rev) ? 0.0f : hw_.pos_rev;
    return (rev - initial_pos_rev_) * 360.0f;
  }

  float get_vel_deg_s() const override {

    if (isnan(hw_.vel_rev_s)) return 0.0f;
    float gr = (gear_ratio_ > 0.001f) ? gear_ratio_ : 1.0f;
    return hw_.vel_rev_s * 360.0f / gr;
  }

  float get_motor_current_A() const override {
    return NAN;
  }

  float get_motor_speed_rpm() const override {
    return isnan(hw_.vel_rev_s) ? NAN : hw_.vel_rev_s * 60.0f;
  }

  uint32_t get_error() const override {
    return hw_.axis_error;
  }

  MotorVendor  brand()      const override { return BRAND_SIG; }
  const char* brand_name() const override { return "SIG"; }
};

class MotorIO_Tmotor : public MotorIO {
  LowLevelTmotor hw_;
  float kt_output_;
  float gear_ratio_;
  float pole_pairs_;
  float initial_pos_deg_ = 0.0f;

public:

  //

  //

  //

  //

  MotorIO_Tmotor(uint8_t id, int drive_id, float kt_output = 0.5701f,
                     float gear_ratio = 9.0f, float pole_pairs = 21.0f)
    : hw_(id, drive_id), kt_output_(kt_output),
      gear_ratio_(gear_ratio), pole_pairs_(pole_pairs) {}

  void init() override {

    hw_.initial_CAN();

    hw_.send_current(0.0f);
    delay(20);

    CAN_message_t tmp;
    while (hw_.Can3.read(tmp)) {}

    hw_.send_current(0.0f);
    delay(20);

    uint32_t t0 = millis();
    bool got = false;
    while (millis() - t0 < 500) {
      CAN_message_t msg;
      while (hw_.Can3.read(msg)) {
        if (hw_.unpack_servo_telemetry(msg)) got = true;
      }
      if (got) break;
      delay(5);
    }
    initial_pos_deg_ = isnan(hw_.servo_pos_deg) ? 0.0f : hw_.servo_pos_deg;
  }

  void stop() override {
    hw_.send_current(0.0f);
  }

  float clamp_command_torque_Nm(float tau_output) const override {
    if (!isfinite(tau_output)) return 0.0f;
    return tau_output;
  }

  void send_torque_Nm(float tau_output) override {
    const float tau_limited = clamp_command_torque_Nm(tau_output);
    const float kt = (kt_output_ > 0.001f) ? kt_output_ : 0.001f;
    float iq = tau_limited / kt;
    hw_.send_current(iq);
  }

  bool parse_feedback(const CAN_message_t &msg) override {
    return hw_.unpack_servo_telemetry(msg);
  }

  float get_torque_meas() const override {

    return isnan(hw_.servo_cur_A) ? 0.0f : fabsf(hw_.servo_cur_A) * kt_output_;
  }

  float get_pos_deg() const override {
    return isnan(hw_.servo_pos_deg)
           ? 0.0f
           : hw_.servo_pos_deg - initial_pos_deg_;
  }

  float get_vel_deg_s() const override {

    if (isnan(hw_.servo_spd_rpm)) return 0.0f;
    float pp = (pole_pairs_ > 0.001f) ? pole_pairs_ : 1.0f;
    float gr = (gear_ratio_ > 0.001f) ? gear_ratio_ : 1.0f;
    return hw_.servo_spd_rpm * 6.0f / (pp * gr);
  }

  float get_motor_current_A() const override {
    return isnan(hw_.servo_cur_A) ? NAN : hw_.servo_cur_A;
  }

  float get_motor_speed_rpm() const override {
    return isnan(hw_.servo_spd_rpm) ? NAN : hw_.servo_spd_rpm;
  }

  float get_temp_C() const override {
    return isnan(hw_.servo_temp_C) ? NAN : hw_.servo_temp_C;
  }

  uint32_t get_error() const override {
    return isnan(hw_.servo_error) ? 0 : (uint32_t)hw_.servo_error;
  }

  MotorVendor  brand()      const override { return BRAND_TMOTOR; }
  const char* brand_name() const override { return "TMOTOR"; }
};

#endif
