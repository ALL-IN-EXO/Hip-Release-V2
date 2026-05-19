#ifndef CONTROLLER_RL_H
#define CONTROLLER_RL_H

// =====================================================================

//

// =====================================================================
#ifndef DBG_PHASE1
#define DBG_PHASE1 1
#endif

#include "Controller.h"

#define PI_TORQUE_SIZE 26
#define PI_STATUS_SIZE 42
#define PI_SYNC_SIZE   42

class PolicyController : public Controller {
public:
  PolicyController();

  void compute(const ControlInput& in, ControlOutput& out) override;
  void parse_params(const DownlinkFrame& dl) override;
  void reset() override;
  const char* name() const override { return "Policy"; }
  AlgoID id() const override { return ALGO_POLICY; }

  void init_serial();

  float tau_pi_Lp, tau_pi_Rp;
  float tau_pi_Ld, tau_pi_Rd;

  char logtag[11];

  uint8_t rpi_status_buf[40];
  bool    rpi_status_valid;

  bool     sync_valid;
  bool     sync_from_pi;
  uint8_t  sync_flags;
  uint16_t sync_sample_id;
  int16_t  sync_ang_L100;
  int16_t  sync_ang_R100;
  int16_t  sync_vel_L10;
  int16_t  sync_vel_R10;
  int16_t  sync_ctrl_pwr_L100;
  int16_t  sync_ctrl_pwr_R100;

  uint32_t bad_sync_frames;

  uint32_t bad_status_frames;

  bool is_pi_connected() const { return pi_connected_; }
  uint32_t dbg_torque_frames_ok = 0;
  uint32_t dbg_status_frames_ok = 0;
  uint32_t dbg_sync_frames_ok   = 0;
  uint32_t dbg_pi_disconnects   = 0;

private:
  float tau_pi_L_;
  float tau_pi_R_;
  bool  pi_connected_;
  uint32_t last_rx_ms_;

  void send_imu_to_pi(uint16_t t_cs, float Lpos_rad, float Rpos_rad,
                       float Lvel, float Rvel);
  bool read_torque_from_pi();
public:

  void send_motor_telemetry_to_pi(uint16_t t_cs,
                                   float pos_L_deg, float pos_R_deg,
                                   float rpm_L,     float rpm_R,
                                   float cur_L_A,   float cur_R_A,
                                   uint8_t flags);

  void send_state_to_pi(uint16_t t_cs,
                        float L_ang_deg,  float R_ang_deg,
                        float L_vel_dps,  float R_vel_dps,
                        float motor_pos_L_deg, float motor_pos_R_deg,
                        float motor_rpm_L, float motor_rpm_R,
                        float motor_cur_L_A, float motor_cur_R_A,
                        float raw_tau_L_Nm,  float raw_tau_R_Nm,
                        float filt_tau_L_Nm, float filt_tau_R_Nm,
                        float final_tau_L_Nm, float final_tau_R_Nm,
                        float gait_freq_hz_Hz, float max_torque_Nm,
                        uint8_t active_algo_id, uint8_t flags);

private:
  static uint8_t cksum8(const uint8_t* p, size_t n);

  enum RxState { WAIT_HEADER1, WAIT_HEADER2, WAIT_TYPE, READING_TORQUE, READING_STATUS, READING_SYNC };
  RxState rx_state_;
  uint8_t rx_torque_buf_[PI_TORQUE_SIZE];
  uint8_t rx_status_buf_[PI_STATUS_SIZE];
  uint8_t rx_sync_buf_[PI_SYNC_SIZE];
  int rx_idx_;
  uint8_t rx_pkt_type_;
};

#endif
