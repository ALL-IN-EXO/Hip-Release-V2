
#include <Arduino.h>
#include <math.h>
#include <cstring>
#include <FlexCAN_T4.h>
#include "ImuBundle.h"
#include "SdFat.h"
#include "RingBuf.h"
#include "filelogger.h"

#include "MotorIO.h"
#include "BleFrame.h"
#include "Controller.h"
#include "AssistController.h"
#include "BasicController.h"
#include "PolicyController.h"
#include "SignalController.h"
#include "OscillatorController.h"
#include "AutonomousController.h"

#define GUI_WRITE_ENABLE 1

static char logtag[11] = {0};
static bool logtag_valid = false;
static bool logtag_persist = false;

const unsigned long PRINT_INTERVAL_US = 100000; // 10 Hz
static unsigned long prev_print_us = 0;

static uint8_t imu_status_bits = 0;

static unsigned long previous_time_ado_us = 0;

static inline bool is_inactive(float v) {
  return fabsf(v + 97.0f) < 0.5f;
}

FlexCAN_T4<CAN3, RX_SIZE_256, TX_SIZE_16> Can3;

FileLogger logger(BUILTIN_SDCARD, F("walking_log_"), F(".csv"));
uint16_t g_init_status = 0;

double cyclespersec_ctrl = 100;
double cyclespersec_ble  = 20;
unsigned long Tinterval_ctrl_micros = (unsigned long)(1000000.0 / cyclespersec_ctrl);
unsigned long Tinterval_ble_micros  = (unsigned long)(1000000.0 / cyclespersec_ble);

static MotorIO_Sig    sig_L(1, 9.76f);
static MotorIO_Sig    sig_R(2, 9.76f);

static MotorIO_Tmotor tm_L(0x001, 104, 0.5701f);
static MotorIO_Tmotor tm_R(0x002, 105, 0.5701f);

MotorIO* motor_L = &tm_L;
MotorIO* motor_R = &tm_R;
uint8_t current_brand = BRAND_TMOTOR;
bool motor_brand_switch_pending = false;
uint8_t pending_brand = BRAND_NONE;

static AssistController      ctrl_assist;
static BasicController  ctrl_basic;
static PolicyController       ctrl_policy;
static SignalController     ctrl_signal;
static OscillatorController     ctrl_osc;
static AutonomousController     ctrl_auto;

Controller* active_ctrl_ptr = &ctrl_assist;
uint8_t active_algo_id = ALGO_ASSIST;

ImuBundle imu;

uint8_t data_ble[BLE_FRAME_LEN] = {0};
uint8_t data_rs232_rx[BLE_PAYLOAD_LEN] = {0};

volatile uint8_t imu_init_ok = 0;
int l_ctl_dir = 1;
int r_ctl_dir = 1;

float  M1_torque_meas = 0.0f, M2_torque_meas = 0.0f;
double M1_torque_command = 0.0, M2_torque_command = 0.0;
static const float TORQUE_SLEW_RATE_NM_S = 300.0f;
static float torque_slew_cmd_L = 0.0f;
static float torque_slew_cmd_R = 0.0f;

double LTx_filtered = 0, LTx_filtered_last = 0;
double RTx_filtered = 0, RTx_filtered_last = 0;
double RLTx_filtered = 0;

float  gait_freq_hz = 0;
float  max_torque_cfg = 0.0f;

float  input_filter_fc_hz      = 5.0f;
float  input_filter_alpha      = 0.20f;
bool   input_filter_enable     = false;
bool   input_filter_butter     = true;   // true=Butterworth(fc), false=LPF(alpha)

float  torque_filter_fc_hz     = 5.0f;
float  torque_filter_alpha     = 0.20f;
bool   torque_filter_enable    = true;
bool   torque_filter_butter    = true;   // true=Butterworth(fc), false=LPF(alpha)
static uint8_t gait_inited = 0;

struct SignalFilter {
  bool   butter_mode = true;

  float b0=1,b1=0,b2=0, a1=0,a2=0;
  float x1=0,x2=0, y1=0,y2=0;

  float fo_alpha=0.2f, fo_y=0;

  void setup_butter(float fc_hz, float fs_hz) {
    butter_mode = true;
    reset();
    if (!(fc_hz > 0.0f)) return;
    float nyq = 0.5f * fs_hz;
    if (fc_hz < 0.3f)         fc_hz = 0.3f;
    if (fc_hz > nyq - 0.5f)   fc_hz = nyq - 0.5f;
    const float q     = 0.70710678f;
    const float omega = 2.0f * PI * fc_hz / fs_hz;
    const float sn    = sinf(omega);
    const float cs    = cosf(omega);
    const float alpha = sn / (2.0f * q);
    const float aa0   = 1.0f + alpha;
    b0 = (1.0f - cs) * 0.5f / aa0;
    b1 = (1.0f - cs)        / aa0;
    b2 = (1.0f - cs) * 0.5f / aa0;
    a1 = -2.0f * cs          / aa0;
    a2 = (1.0f - alpha)     / aa0;
  }

  void setup_lpf_alpha(float alpha) {
    butter_mode = false;
    reset();
    if (!(alpha > 0.0f)) alpha = 0.01f;
    if (alpha > 1.0f) alpha = 1.0f;
    fo_alpha = alpha;
  }

  float process(float x) {
    if (butter_mode) {
      float y = b0*x + b1*x1 + b2*x2 - a1*y1 - a2*y2;
      x2=x1; x1=x; y2=y1; y1=y;
      return y;
    } else {
      fo_y += fo_alpha * (x - fo_y);
      return fo_y;
    }
  }

  void reset() { x1=x2=y1=y2=fo_y=0.0f; }
};

static SignalFilter ang_filt_L, ang_filt_R;
static SignalFilter vel_filt_L, vel_filt_R;
static SignalFilter tau_filt_L, tau_filt_R;
static float input_filter_fc_prev      = -1.0f;
static float input_filter_alpha_prev   = -1.0f;
static bool  input_filter_type_prev    = true;
static float torque_filter_fc_prev     = -1.0f;
static float torque_filter_alpha_prev  = -1.0f;
static bool  torque_filter_type_prev   = true;

static uint8_t rpi_uplink_buf[40] = {0};
static uint8_t rpi_downlink_buf[40] = {0};

static uint8_t BLE_SERIAL_RX_EXTRA[512];

static uint32_t dbg_ble_algo_frames   = 0;
static uint32_t dbg_ble_logtag_frames = 0;
static uint32_t dbg_ble_total_bytes   = 0;

unsigned long t_0 = 0;
unsigned long current_time = 0;
unsigned long previous_time = 0;
unsigned long previous_time_ble = 0;

void initial_CAN();
void receive_motor_feedback();
void Receive_ble_Data();
void Transmit_ble_Data();
float estimateFreqFromRLTx(float signal, unsigned long nowMicros);
void forward_rpi_passthrough_to_pi(const uint8_t* data, uint8_t len);

bool imu_reinit_pending = false;
bool motor_reinit_pending = false;

static inline float clampf(float x, float lo, float hi) {
  if (x < lo) return lo;
  if (x > hi) return hi;
  return x;
}

static void reset_torque_slew_state() {
  torque_slew_cmd_L = 0.0f;
  torque_slew_cmd_R = 0.0f;
}

static float slew_limit_torque(float target, float previous, float dt_s) {
  if (!isfinite(target)) target = 0.0f;
  if (!isfinite(previous)) previous = 0.0f;
  if (!(dt_s > 0.0f) || !(TORQUE_SLEW_RATE_NM_S > 0.0f)) return target;
  const float max_step = TORQUE_SLEW_RATE_NM_S * dt_s;
  const float delta = clampf(target - previous, -max_step, max_step);
  return previous + delta;
}

static void update_input_filters_if_needed() {
  bool changed = (fabsf(input_filter_fc_hz - input_filter_fc_prev) > 1e-3f) ||
                 (fabsf(input_filter_alpha - input_filter_alpha_prev) > 1e-3f) ||
                 (input_filter_butter != input_filter_type_prev);
  if (!changed) return;
  input_filter_fc_prev = input_filter_fc_hz;
  input_filter_alpha_prev = input_filter_alpha;
  input_filter_type_prev = input_filter_butter;
  const float fs = 100.0f;
  if (input_filter_butter) {
    ang_filt_L.setup_butter(input_filter_fc_hz, fs);
    ang_filt_R.setup_butter(input_filter_fc_hz, fs);
    vel_filt_L.setup_butter(input_filter_fc_hz, fs);
    vel_filt_R.setup_butter(input_filter_fc_hz, fs);
  } else {
    ang_filt_L.setup_lpf_alpha(input_filter_alpha);
    ang_filt_R.setup_lpf_alpha(input_filter_alpha);
    vel_filt_L.setup_lpf_alpha(input_filter_alpha);
    vel_filt_R.setup_lpf_alpha(input_filter_alpha);
  }
}

static void update_torque_filter_if_needed() {
  bool changed = (fabsf(torque_filter_fc_hz - torque_filter_fc_prev) > 1e-3f) ||
                 (fabsf(torque_filter_alpha - torque_filter_alpha_prev) > 1e-3f) ||
                 (torque_filter_butter != torque_filter_type_prev);
  if (!changed) return;
  torque_filter_fc_prev = torque_filter_fc_hz;
  torque_filter_alpha_prev = torque_filter_alpha;
  torque_filter_type_prev = torque_filter_butter;
  const float fs = 100.0f;
  if (torque_filter_butter) {
    tau_filt_L.setup_butter(torque_filter_fc_hz, fs);
    tau_filt_R.setup_butter(torque_filter_fc_hz, fs);
  } else {
    tau_filt_L.setup_lpf_alpha(torque_filter_alpha);
    tau_filt_R.setup_lpf_alpha(torque_filter_alpha);
  }
}

static void reset_input_filter_states() {
  ang_filt_L.reset(); ang_filt_R.reset();
  vel_filt_L.reset(); vel_filt_R.reset();
}

static void reset_torque_filter_state() {
  tau_filt_L.reset(); tau_filt_R.reset();
}

static uint8_t rpi_cksum8(const uint8_t* p, size_t n) {
  uint8_t s = 0;
  while (n--) s += *p++;
  return s;
}

void forward_rpi_passthrough_to_pi(const uint8_t* data, uint8_t len) {
  if (!data) return;
  if (len > 40) len = 40;
  if (len == 0) return;

  uint8_t pkt[45];
  pkt[0] = 0xA5;
  pkt[1] = 0x5A;
  pkt[2] = (uint8_t)(1 + len);
  pkt[3] = 0x02;
  memcpy(&pkt[4], data, len);
  pkt[4 + len] = rpi_cksum8(&pkt[3], (size_t)(1 + len));

  Serial8.write(pkt, (size_t)(5 + len - 0));
}

void switch_motor_brand(uint8_t new_brand) {
  if (new_brand == current_brand || new_brand == BRAND_NONE) return;

  Serial.printf("[MOTOR] Switching from %s to %s\n",
    motor_L->brand_name(),
    (new_brand == BRAND_SIG) ? "SIG" : "TMOTOR");

  motor_L->stop();
  motor_R->stop();
  delay(50);

  CAN_message_t tmp;
  while (Can3.read(tmp)) {}

  switch (new_brand) {
    case BRAND_SIG:
      motor_L = &sig_L;
      motor_R = &sig_R;
      break;
    case BRAND_TMOTOR:
      motor_L = &tm_L;
      motor_R = &tm_R;
      break;
    default:
      Serial.println("[MOTOR] Unknown brand, abort");
      return;
  }

  initial_CAN();
  motor_L->init();
  motor_R->init();

  M1_torque_command = 0.0f;
  M2_torque_command = 0.0f;
  reset_input_filter_states();
  reset_torque_filter_state();
  reset_torque_slew_state();

  current_brand = new_brand;
  Serial.printf("[MOTOR] Switch done. Brand=%s\n", motor_L->brand_name());
}

void switch_algorithm(uint8_t new_algo) {
#if DBG_PHASE1

  Serial.printf("[ALGO] ENTER switch_algorithm: from_id=%u to_id=%u (active=%s)\r\n",
    active_algo_id, new_algo, active_ctrl_ptr ? active_ctrl_ptr->name() : "null");
#endif

  if (new_algo == active_algo_id) {
#if DBG_PHASE1
    Serial.printf("[ALGO] EXIT no-op (already on id=%u)\r\n", active_algo_id);
#endif
    return;
  }

  Controller* new_ctrl = nullptr;
  switch (new_algo) {
    case ALGO_ASSIST:      new_ctrl = &ctrl_assist;      break;
    case ALGO_BASIC: new_ctrl = &ctrl_basic;  break;
    case ALGO_POLICY:      new_ctrl = &ctrl_policy;       break;
    case ALGO_SIGNAL:    new_ctrl = &ctrl_signal;     break;
    case ALGO_OSC:    new_ctrl = &ctrl_osc;     break;
    case ALGO_AUTO:    new_ctrl = &ctrl_auto;     break;
    default:
      Serial.printf("[ALGO] Unknown algo ID: %d\n", new_algo);
      return;
  }

  motor_L->stop();
  motor_R->stop();
  M1_torque_command = 0.0f;
  M2_torque_command = 0.0f;
  reset_input_filter_states();
  reset_torque_filter_state();
  reset_torque_slew_state();

  Serial.printf("[ALGO] Switching from %s to %s\n",
    active_ctrl_ptr->name(), new_ctrl->name());

  new_ctrl->reset();
  active_ctrl_ptr = new_ctrl;
  active_algo_id = new_algo;
  previous_time_ado_us = micros();

#if DBG_PHASE1

  Serial.printf("[ALGO] EXIT switch_algorithm: active_id=%u name=%s\r\n",
    active_algo_id, active_ctrl_ptr->name());
#endif
}

void setup() {
  delay(3000);

  Serial.begin(115200);
  while (!Serial && millis() < 2000) {}

  Serial5.addMemoryForRead(BLE_SERIAL_RX_EXTRA, sizeof(BLE_SERIAL_RX_EXTRA));
  Serial5.begin(115200);

  Serial5.setTimeout(20);

  delay(300);

  initial_CAN();
  Serial.println("[OK] CAN bus setup");

  imu.INIT();
  delay(2000);
  imu.INIT_MEAN();
  Serial.println("[OK] IMU setup done");
  imu_init_ok = 1;

  ctrl_policy.init_serial();

  motor_L->init();
  motor_R->init();
  Serial.printf("[OK] Motor init done (brand=%s)\n", motor_L->brand_name());

  if (logger.begin()) {
    Serial.print(F("SD Logging file: "));
    Serial.println(logger.filename());
    logger.println(F(
      "Time_ms,teensy_t_cs_u16,teensy_t_s_unwrapped,"
      "imu_LTx,imu_RTx,imu_Lvel,imu_Rvel,"
      "filt_LTx,filt_RTx,filt_Lvel,filt_Rvel,"
      "gait_freq_hz_Hz,gait_period_ms,"
      "L_command_actuator,R_command_actuator,L_torque_meas,R_torque_meas,"
      "L_pwr_W,R_pwr_W,brand,algo,L_pos_deg,R_pos_deg,tag,"

      "motor_vel_L_dps,motor_vel_R_dps,"
      "imufree_gait_freq_hz_Hz,imufree_phi_L_deg,imufree_phi_R_deg,"
      "imufree_ratio_L,imufree_ratio_R,"
      "imufree_pos_per_s_L,imufree_pos_per_s_R,"
      "imufree_neg_per_s_L,imufree_neg_per_s_R,"
      "imufree_motion_valid_L,imufree_motion_valid_R,imufree_peak_vel"
    ));
    logger.flush();
    g_init_status = 1;
  } else {
    Serial.println(F("SD card init or file create failed!"));
  }

  update_input_filters_if_needed();
  update_torque_filter_if_needed();
  reset_input_filter_states();
  reset_torque_filter_state();
  reset_torque_slew_state();

  Serial.printf("[OK] Algorithm: %s\n", active_ctrl_ptr->name());
  t_0 = micros();
}

void loop() {

  if (imu_reinit_pending) {
    imu_reinit_pending = false;
    Serial.println("[CMD] IMU reinit requested by GUI");
    imu.REZERO_LR(600, 200);
    Serial.println("[IMU] Reinitialization done");
    imu_init_ok = 1;
  }

  if (motor_reinit_pending) {
    motor_reinit_pending = false;
    Serial.println("[CMD] MOTOR reinit requested by GUI");
    motor_L->stop();
    motor_R->stop();
    delay(50);
    CAN_message_t tmp;
    while (Can3.read(tmp)) {}
    initial_CAN();
    motor_L->init();
    motor_R->init();
    M1_torque_command = 0.0f;
    M2_torque_command = 0.0f;
    reset_input_filter_states();
    reset_torque_filter_state();
    reset_torque_slew_state();
    Serial.println("[MOTOR] Reinitialization done");
  }

  if (motor_brand_switch_pending) {
    motor_brand_switch_pending = false;
    switch_motor_brand(pending_brand);
  }

  imu.READ();
  {
    uint8_t okL = (!is_inactive(imu.LTx)) ? 1 : 0;
    uint8_t okR = (!is_inactive(imu.RTx)) ? 1 : 0;
    uint8_t ok1 = (!is_inactive(imu.TX1)) ? 1 : 0;
    uint8_t ok2 = (!is_inactive(imu.TX2)) ? 1 : 0;
    uint8_t ok3 = (!is_inactive(imu.TX3)) ? 1 : 0;
    uint8_t ok4 = (!is_inactive(imu.TX4)) ? 1 : 0;
    imu_status_bits = (okL<<0) | (okR<<1) | (ok1<<2) | (ok2<<3) | (ok3<<4) | (ok4<<5);
  }

  current_time = micros();
  const float Ts = (float)Tinterval_ctrl_micros / 1e6f;

  if (fabs(imu.RTx) > 80.0f || fabs(imu.LTx) > 80.0f) {
    if (imu_init_ok) Serial.println("[WARN] IMU > 80 deg, disabling assist");
    imu_init_ok = 0;
  } else {
    if (!imu_init_ok) Serial.println("[OK] IMU back in safe range");
    imu_init_ok = 1;
  }

  if (current_time - previous_time >= Tinterval_ctrl_micros) {
    previous_time = current_time;

    receive_motor_feedback();

    Receive_ble_Data();

    const bool bypass_input_filter =
      (active_algo_id == ALGO_POLICY) ||
      (active_algo_id == ALGO_ASSIST && ctrl_assist.legacy_internal_lpf_enabled()) ||
      (active_algo_id == ALGO_BASIC && ctrl_basic.legacy_internal_lpf_enabled());
    const bool use_input_filter = input_filter_enable && !bypass_input_filter;
    static bool prev_use_input_filter = false;
    if (use_input_filter != prev_use_input_filter) {
      reset_input_filter_states();
      prev_use_input_filter = use_input_filter;
    }
    update_input_filters_if_needed();

    float LTx_in = imu.LTx;
    float RTx_in = imu.RTx;
    float Lvel_in = imu.LTAVx;
    float Rvel_in = imu.RTAVx;
    if (use_input_filter) {
      LTx_in  = ang_filt_L.process(LTx_in);
      RTx_in  = ang_filt_R.process(RTx_in);
      Lvel_in = vel_filt_L.process(Lvel_in);
      Rvel_in = vel_filt_R.process(Rvel_in);
    }

    LTx_filtered_last = LTx_filtered;
    LTx_filtered      = 0.9f * LTx_filtered_last + 0.1f * LTx_in;
    RTx_filtered_last = RTx_filtered;
    RTx_filtered      = 0.9f * RTx_filtered_last + 0.1f * RTx_in;
    RLTx_filtered     = RTx_filtered - LTx_filtered;

    gait_freq_hz = estimateFreqFromRLTx(RLTx_filtered, current_time);

    ControlInput cin;
    cin.LTx   = LTx_in;
    cin.RTx   = RTx_in;
    cin.LTAVx = Lvel_in;
    cin.RTAVx = Rvel_in;

    cin.motor_vel_L = motor_L->get_vel_deg_s();
    cin.motor_vel_R = motor_R->get_vel_deg_s();
    cin.LTx_filtered      = LTx_filtered;
    cin.RTx_filtered      = RTx_filtered;
    cin.LTx_filtered_last = LTx_filtered_last;
    cin.RTx_filtered_last = RTx_filtered_last;
    cin.gait_freq_hz    = gait_freq_hz;
    cin.gait_inited  = gait_inited;
    cin.Ts           = Ts;
    cin.max_torque_cfg = max_torque_cfg;
    cin.l_ctl_dir    = l_ctl_dir;
    cin.r_ctl_dir    = r_ctl_dir;
    cin.current_time_us = current_time;

    ControlOutput cout;
    cout.tau_L = 0.0f;
    cout.tau_R = 0.0f;

    if (active_algo_id == ALGO_POLICY) {
      active_ctrl_ptr->compute(cin, cout);
      if (!imu_init_ok) {
        cout.tau_L = 0.0f;
        cout.tau_R = 0.0f;
      }

      {
        uint16_t t_cs = (uint16_t)((current_time / 10000UL) & 0xFFFF);
        float pos_L  = motor_L->get_pos_deg();
        float pos_R  = motor_R->get_pos_deg();
        float rpm_L  = motor_L->get_motor_speed_rpm();
        float rpm_R  = motor_R->get_motor_speed_rpm();
        float cur_L  = motor_L->get_motor_current_A();
        float cur_R  = motor_R->get_motor_current_A();
        uint8_t mflags = 0;
        if (!isnan(pos_L) && !isnan(pos_R)) mflags |= 0x01;  // pos_valid
        if (!isnan(rpm_L) && !isnan(rpm_R)) mflags |= 0x02;  // rpm_valid
        if (!isnan(cur_L) && !isnan(cur_R)) mflags |= 0x04;
        ctrl_policy.send_motor_telemetry_to_pi(t_cs, pos_L, pos_R, rpm_L, rpm_R, cur_L, cur_R, mflags);
      }
    } else if (imu_init_ok || active_algo_id == ALGO_SIGNAL || active_algo_id == ALGO_AUTO) {

      active_ctrl_ptr->compute(cin, cout);
    }

    cout.tau_L *= (cin.l_ctl_dir >= 0) ? 1.0f : -1.0f;
    cout.tau_R *= (cin.r_ctl_dir >= 0) ? 1.0f : -1.0f;

    float pi_raw_tau_L = cout.tau_L;
    float pi_raw_tau_R = cout.tau_R;

    bool use_unified_prefilter = (active_algo_id != ALGO_POLICY);
    static bool prev_use_unified_prefilter = true;
    static bool prev_torque_filter_enable = true;
    if (use_unified_prefilter != prev_use_unified_prefilter) {

      reset_input_filter_states();
      reset_torque_filter_state();
      prev_use_unified_prefilter = use_unified_prefilter;
    }
    if (torque_filter_enable != prev_torque_filter_enable) {
      reset_torque_filter_state();
      prev_torque_filter_enable = torque_filter_enable;
    }
    if (use_unified_prefilter && torque_filter_enable) {
      update_torque_filter_if_needed();
      if (!imu_init_ok && active_algo_id != ALGO_SIGNAL) {
        tau_filt_L.reset(); tau_filt_R.reset();
        cout.tau_L = 0.0f;
        cout.tau_R = 0.0f;
      } else {
        cout.tau_L = tau_filt_L.process(cout.tau_L);
        cout.tau_R = tau_filt_R.process(cout.tau_R);
      }
    }

    float pi_filt_tau_L = cout.tau_L;
    float pi_filt_tau_R = cout.tau_R;

    {
      const float max_abs_cmd = fabsf(max_torque_cfg);
      if (cout.tau_L >  max_abs_cmd) cout.tau_L =  max_abs_cmd;
      if (cout.tau_L < -max_abs_cmd) cout.tau_L = -max_abs_cmd;
      if (cout.tau_R >  max_abs_cmd) cout.tau_R =  max_abs_cmd;
      if (cout.tau_R < -max_abs_cmd) cout.tau_R = -max_abs_cmd;
    }

    cout.tau_L = motor_L->clamp_command_torque_Nm(cout.tau_L);
    cout.tau_R = motor_R->clamp_command_torque_Nm(cout.tau_R);

    {
      const bool safety_zero_cmd =
          (max_torque_cfg <= 0.001f) ||
          (!imu_init_ok && active_algo_id != ALGO_SIGNAL) ||
          (active_algo_id == ALGO_POLICY && !ctrl_policy.is_pi_connected());

      if (safety_zero_cmd) {
        torque_slew_cmd_L = cout.tau_L;
        torque_slew_cmd_R = cout.tau_R;
      } else {
        torque_slew_cmd_L = slew_limit_torque(cout.tau_L, torque_slew_cmd_L, Ts);
        torque_slew_cmd_R = slew_limit_torque(cout.tau_R, torque_slew_cmd_R, Ts);
        cout.tau_L = torque_slew_cmd_L;
        cout.tau_R = torque_slew_cmd_R;
      }
    }

    M2_torque_command = cout.tau_L;
    M1_torque_command = cout.tau_R;

    if (active_algo_id != ALGO_POLICY) {
      uint16_t t_cs_pi = (uint16_t)((current_time / 10000UL) & 0xFFFF);
      float mpos_L = motor_L->get_pos_deg();
      float mpos_R = motor_R->get_pos_deg();
      float mrpm_L = motor_L->get_motor_speed_rpm();
      float mrpm_R = motor_R->get_motor_speed_rpm();
      float mcur_L = motor_L->get_motor_current_A();
      float mcur_R = motor_R->get_motor_current_A();
      uint8_t state_flags = 0;
      if (!isnan(mpos_L) && !isnan(mpos_R)) state_flags |= 0x01;  // pos_valid
      if (!isnan(mrpm_L) && !isnan(mrpm_R)) state_flags |= 0x02;  // rpm_valid
      if (!isnan(mcur_L) && !isnan(mcur_R)) state_flags |= 0x04;
      ctrl_policy.send_state_to_pi(
        t_cs_pi,
        imu.LTx,   imu.RTx,
        imu.LTAVx, imu.RTAVx,
        mpos_L, mpos_R,
        mrpm_L, mrpm_R,
        mcur_L, mcur_R,
        pi_raw_tau_L,  pi_raw_tau_R,
        pi_filt_tau_L, pi_filt_tau_R,
        (float)M2_torque_command, (float)M1_torque_command,
        gait_freq_hz, max_torque_cfg,
        active_algo_id, state_flags);
    }

    if (current_brand == BRAND_SIG) motor_L->request_feedback();
    motor_R->send_torque_Nm(M1_torque_command);
    motor_L->send_torque_Nm(M2_torque_command);

    if (logger.isOpen()) {
      uint16_t t_cs_u16 = (uint16_t)((current_time / 10000UL) & 0xFFFF);
      float t_s_unwrapped = current_time / 1000000.0f;
      float L_torque_meas = motor_L->get_torque_meas();
      float R_torque_meas = motor_R->get_torque_meas();
      float gait_period_ms = (gait_freq_hz > 0.01f) ? (1000.0f / gait_freq_hz) : 0.0f;

      float L_pwr_w = M2_torque_command * imu.LTAVx * (PI / 180.0f);
      float R_pwr_w = M1_torque_command * imu.RTAVx * (PI / 180.0f);

      logger.print(current_time / 1000UL); logger.print(',');
      logger.print(t_cs_u16);              logger.print(',');
      logger.print(t_s_unwrapped, 4);      logger.print(',');
      logger.print(imu.LTx, 4);            logger.print(',');
      logger.print(imu.RTx, 4);            logger.print(',');
      logger.print(imu.LTAVx, 4);          logger.print(',');
      logger.print(imu.RTAVx, 4);          logger.print(',');
      logger.print(LTx_in, 4);             logger.print(',');
      logger.print(RTx_in, 4);             logger.print(',');
      logger.print(Lvel_in, 4);            logger.print(',');
      logger.print(Rvel_in, 4);            logger.print(',');
      logger.print(gait_freq_hz, 4);          logger.print(',');
      logger.print(gait_period_ms, 2);     logger.print(',');
      logger.print(M2_torque_command, 4);  logger.print(',');
      logger.print(M1_torque_command, 4);  logger.print(',');
      logger.print(L_torque_meas, 4);      logger.print(',');
      logger.print(R_torque_meas, 4);      logger.print(',');
      logger.print(L_pwr_w, 4);            logger.print(',');
      logger.print(R_pwr_w, 4);            logger.print(',');
      logger.print(motor_L->brand_name());  logger.print(',');
      logger.print(active_ctrl_ptr->name());    logger.print(',');
      logger.print(motor_L->get_pos_deg(), 2); logger.print(',');
      logger.print(motor_R->get_pos_deg(), 2); logger.print(',');
      logger.print(logtag_valid ? logtag : ""); logger.print(',');

      logger.print(motor_L->get_vel_deg_s(), 3);            logger.print(',');
      logger.print(motor_R->get_vel_deg_s(), 3);            logger.print(',');
      logger.print(ctrl_auto.local_gait_freq_hz, 4);        logger.print(',');
      logger.print(ctrl_auto.phi_offset_L_rad * 57.29578f, 2); logger.print(',');
      logger.print(ctrl_auto.phi_offset_R_rad * 57.29578f, 2); logger.print(',');
      logger.print(ctrl_auto.cur_ratio_L, 4);             logger.print(',');
      logger.print(ctrl_auto.cur_ratio_R, 4);             logger.print(',');
      logger.print(ctrl_auto.cur_pos_per_s_L, 3);         logger.print(',');
      logger.print(ctrl_auto.cur_pos_per_s_R, 3);         logger.print(',');
      logger.print(ctrl_auto.cur_neg_per_s_L, 3);         logger.print(',');
      logger.print(ctrl_auto.cur_neg_per_s_R, 3);         logger.print(',');
      logger.print(ctrl_auto.motion_valid_L ? 1 : 0);     logger.print(',');
      logger.print(ctrl_auto.motion_valid_R ? 1 : 0);     logger.print(',');
      logger.print(ctrl_auto.local_peak_abs_vel, 3);
      logger.println();
      static int log_flush_count = 0;
      if (++log_flush_count >= 10) {
        logger.flush();
        log_flush_count = 0;
      }
    }
  }

  if (current_time - previous_time_ado_us >= 1000000UL) {
    previous_time_ado_us = current_time;
    if (active_algo_id == ALGO_BASIC) {
      ctrl_basic.tick_auto_delay(current_time, gait_freq_hz);
    } else if (active_algo_id == ALGO_ASSIST) {
      ctrl_assist.tick_auto_delay(current_time, gait_freq_hz);
    } else if (active_algo_id == ALGO_OSC) {
      ctrl_osc.tick_auto_delay(current_time, gait_freq_hz);
    } else if (active_algo_id == ALGO_AUTO) {
      ctrl_auto.tick_auto_phase(current_time, gait_freq_hz);
    }
  }

  if (current_time - previous_time_ble >= Tinterval_ble_micros) {
    previous_time_ble = current_time;
    Transmit_ble_Data();
  }

  if (current_time - prev_print_us >= PRINT_INTERVAL_US) {
    prev_print_us = current_time;
#if DBG_PHASE1

    float cur_L = motor_L->get_motor_current_A();
    float cur_R = motor_R->get_motor_current_A();
    Serial.printf(
      "[%s id=%u] brand=%s maxT=%.2f L_cmd=%.2f R_cmd=%.2f L_meas=%.2f R_meas=%.2f "
      "iqL=%.2f iqR=%.2f imu_ok=%d ble[algo=%lu lg=%lu B=%lu] rpi_conn=%d\r\n",
      active_ctrl_ptr->name(),
      (unsigned)active_algo_id,
      motor_L->brand_name(),
      (double)max_torque_cfg,
      (double)M2_torque_command,
      (double)M1_torque_command,
      (double)motor_L->get_torque_meas(),
      (double)motor_R->get_torque_meas(),
      (double)(isnan(cur_L) ? 0.0f : cur_L),
      (double)(isnan(cur_R) ? 0.0f : cur_R),
      imu_init_ok ? 1 : 0,
      (unsigned long)dbg_ble_algo_frames,
      (unsigned long)dbg_ble_logtag_frames,
      (unsigned long)dbg_ble_total_bytes,
      ctrl_policy.is_pi_connected() ? 1 : 0
    );
#else
    Serial.printf("[%s] brand=%s  L_cmd=%.2f  R_cmd=%.2f  L_meas=%.2f  R_meas=%.2f\r\n",
      active_ctrl_ptr->name(),
      motor_L->brand_name(),
      M2_torque_command,
      M1_torque_command,
      motor_L->get_torque_meas(),
      motor_R->get_torque_meas()
    );
#endif
  }
}

float estimateFreqFromRLTx(float signal, unsigned long nowMicros) {
  const float HYST_POS = +2.0f;
  const float HYST_NEG = -2.0f;
  const unsigned long MIN_DT_US = 250000;
  const unsigned long MAX_DT_US = 2000000;

  static bool armed = false;
  static unsigned long lastCross = 0;
  static float freqHz = 0.0f;

  if (!armed && signal <= HYST_NEG) armed = true;

  if (armed && signal >= HYST_POS) {
    unsigned long dt = nowMicros - lastCross;
    if (lastCross > 0 && dt >= MIN_DT_US && dt <= MAX_DT_US) {
      freqHz = 1.0e6f / (float)dt;
      gait_inited = 1;
    }
    lastCross = nowMicros;
    armed = false;
  }

  return freqHz;
}

void initial_CAN() {
  Can3.begin();
  Can3.setBaudRate(1000000);
  delay(400);
  Serial.println("CAN bus setup done...");
  delay(200);
}

void receive_motor_feedback() {
  CAN_message_t msg;
  while (Can3.read(msg)) {
    motor_L->parse_feedback(msg);
    motor_R->parse_feedback(msg);
  }
  M1_torque_meas = motor_R->get_torque_meas();
  M2_torque_meas = motor_L->get_torque_meas();
}

void Receive_ble_Data() {
  static uint8_t  hdr[3]                    = {0};
  static uint8_t  payload_buf[BLE_PAYLOAD_LEN];
  static uint16_t payload_count             = 0;
  static bool     collecting                = false;

  while (Serial5.available()) {
    uint8_t b = (uint8_t)Serial5.read();
    dbg_ble_total_bytes++;

    if (!collecting) {
      hdr[0] = hdr[1]; hdr[1] = hdr[2]; hdr[2] = b;
      if (hdr[0] == 0xA5 && hdr[1] == 0x5A && hdr[2] == BLE_FRAME_LEN) {
        collecting    = true;
        payload_count = 0;
      }
      continue;
    }

    payload_buf[payload_count++] = b;
    if (payload_count < BLE_PAYLOAD_LEN) continue;

    collecting    = false;
    payload_count = 0;
    memcpy(data_rs232_rx, payload_buf, BLE_PAYLOAD_LEN);

    if (data_rs232_rx[0] == 'L' && data_rs232_rx[1] == 'G') {
      uint8_t tlen = data_rs232_rx[2];
      if (tlen > 10) tlen = 10;
      memset(logtag, 0, sizeof(logtag));
      memcpy(logtag, &data_rs232_rx[3], tlen);
      logtag_valid = true;
      logtag_persist = (data_rs232_rx[13] & 0x01);
      dbg_ble_logtag_frames++;
      Serial.print("LOGTAG received: ");
      Serial.println(logtag);

      memcpy(ctrl_policy.logtag, logtag, 11);
      continue;
    }

    DownlinkFrame dl = parse_downlink(data_rs232_rx);

    dbg_ble_algo_frames++;
#if DBG_PHASE1

    {
      uint8_t f = 0;
      if (dl.imu_reinit)   f |= 0x01;
      if (dl.motor_reinit) f |= 0x02;
      f |= ((uint8_t)(dl.dir_bits & 0x03)) << 2;
      Serial.printf(
        "[BLE_RX #%lu] algo=%u maxT=%.2f rpi_data=%d brand_req=%u flags=0x%02X\r\n",
        (unsigned long)dbg_ble_algo_frames,
        (unsigned)dl.algo_select,
        (double)dl.max_torque_cfg,
        dl.has_rpi_data ? 1 : 0,
        (unsigned)dl.brand_request,
        (unsigned)f
      );
    }
#endif

#if GUI_WRITE_ENABLE

    max_torque_cfg = clampf(dl.max_torque_cfg, 0.0f, 30.0f);
    input_filter_fc_hz   = clampf(dl.filter_fc_hz, 0.3f, 49.9f);
    torque_filter_fc_hz  = clampf(dl.torque_filter_fc_hz, 0.3f, 49.9f);
    input_filter_alpha   = clampf(dl.input_filter_alpha, 0.01f, 1.0f);
    torque_filter_alpha  = clampf(dl.torque_filter_alpha, 0.01f, 1.0f);
    input_filter_enable  = (dl.filter_flags & 0x01) != 0;
    torque_filter_enable = (dl.filter_flags & 0x02) != 0;
    input_filter_butter  = (dl.filter_flags & 0x04) != 0;
    torque_filter_butter = (dl.filter_flags & 0x08) != 0;
    int prev_l_dir = l_ctl_dir;
    int prev_r_dir = r_ctl_dir;
    l_ctl_dir = (dl.dir_bits & 0x01) ? 1 : -1;
    r_ctl_dir = (dl.dir_bits & 0x02) ? 1 : -1;
    if (l_ctl_dir != prev_l_dir || r_ctl_dir != prev_r_dir) {
      Serial.printf("[DIR] L=%c R=%c (dir_bits=0x%02X)\n",
                    (l_ctl_dir > 0 ? '+' : '-'),
                    (r_ctl_dir > 0 ? '+' : '-'),
                    dl.dir_bits);
    }

    // IMU/Motor reinit
    if (dl.imu_reinit)   imu_reinit_pending = true;
    if (dl.motor_reinit) motor_reinit_pending = true;

    if (dl.brand_request == BRAND_SIG || dl.brand_request == BRAND_TMOTOR) {
      if (dl.brand_request != current_brand) {
        pending_brand = dl.brand_request;
        motor_brand_switch_pending = true;
      }
    }

    if (dl.algo_select != active_algo_id) {
      switch_algorithm(dl.algo_select);
    }

    active_ctrl_ptr->parse_params(dl);

    if (dl.has_rpi_data) {
      memcpy(rpi_downlink_buf, dl.rpi_passthru, 40);
      forward_rpi_passthrough_to_pi(rpi_downlink_buf, 40);
    }
#endif
  }
}

void Transmit_ble_Data() {
  memset(data_ble, 0, BLE_FRAME_LEN);
  auto sat_i16 = [](float v) -> int16_t {
    if (v > 32767.0f) return 32767;
    if (v < -32768.0f) return -32768;
    return (int16_t)roundf(v);
  };
  auto sat_i8 = [](float v) -> int8_t {
    if (v > 127.0f) return 127;
    if (v < -127.0f) return -127;
    return (int8_t)lroundf(v);
  };

  UplinkFrame ud;
  ud.t_cs         = (uint16_t)((millis() / 10) & 0xFFFF);
  ud.L_ang100     = (int16_t)roundf(imu.LTx * 100.0f);
  ud.R_ang100     = (int16_t)roundf(imu.RTx * 100.0f);
  ud.L_tau100     = (int16_t)roundf(motor_L->get_torque_meas() * 100.0f);
  ud.R_tau100     = (int16_t)roundf(motor_R->get_torque_meas() * 100.0f);

  {
    const float dir_L_undo = (l_ctl_dir >= 0) ? 1.0f : -1.0f;
    const float dir_R_undo = (r_ctl_dir >= 0) ? 1.0f : -1.0f;
    ud.L_cmd100   = (int16_t)roundf(M2_torque_command * dir_L_undo * 100.0f);
    ud.R_cmd100   = (int16_t)roundf(M1_torque_command * dir_R_undo * 100.0f);
  }

  ud.status0 = 0;
  if (imu_init_ok)   ud.status0 |= 0x01;
  if (g_init_status) ud.status0 |= 0x02;
  if (logtag_valid)  ud.status0 |= 0x04;
  ud.status0 |= (uint8_t)((current_brand & 0x03u) << 3);
  ud.status0 |= (uint8_t)((active_algo_id & 0x07u) << 5);
  ud.mt100        = (int16_t)roundf(max_torque_cfg * 100.0f);
  ud.gf100        = (int16_t)roundf(gait_freq_hz * 100.0f);
  ud.logtag_char  = logtag[0];
  ud.imu_status_bits  = imu_status_bits;

  float tL = motor_L->get_temp_C();
  float tR = motor_R->get_temp_C();
  ud.temp_L       = isnan(tL) ? 0 : (int8_t)tL;
  ud.temp_R       = isnan(tR) ? 0 : (int8_t)tR;

  const float motor_cur_L_A = motor_L->get_motor_current_A();
  const float motor_cur_R_A = motor_R->get_motor_current_A();
  const float motor_rpm_L   = motor_L->get_motor_speed_rpm();
  const float motor_rpm_R   = motor_R->get_motor_speed_rpm();
  const float motor_pos_L_deg = motor_L->get_pos_deg();
  const float motor_pos_R_deg = motor_R->get_pos_deg();
  const bool cur_L_v = isfinite(motor_cur_L_A);
  const bool cur_R_v = isfinite(motor_cur_R_A);
  const bool rpm_L_v = isfinite(motor_rpm_L);
  const bool rpm_R_v = isfinite(motor_rpm_R);
  const bool pos_L_v = isfinite(motor_pos_L_deg);
  const bool pos_R_v = isfinite(motor_pos_R_deg);
  ud.motor_cur_L_q = cur_L_v ? sat_i8(motor_cur_L_A * 2.0f) : 0;
  ud.motor_cur_R_q = cur_R_v ? sat_i8(motor_cur_R_A * 2.0f) : 0;
  ud.motor_rpm_L_q = rpm_L_v ? sat_i8(motor_rpm_L / 50.0f) : 0;
  ud.motor_rpm_R_q = rpm_R_v ? sat_i8(motor_rpm_R / 50.0f) : 0;
  ud.motor_rpm_L_q16 = rpm_L_v ? sat_i16(motor_rpm_L) : 0;
  ud.motor_rpm_R_q16 = rpm_R_v ? sat_i16(motor_rpm_R) : 0;
  ud.motor_pos_L_q = pos_L_v ? sat_i16(motor_pos_L_deg * 10.0f) : 0;
  ud.motor_pos_R_q = pos_R_v ? sat_i16(motor_pos_R_deg * 10.0f) : 0;
  ud.motor_telem_flags = 0;
  if (cur_L_v || cur_R_v || rpm_L_v || rpm_R_v || pos_L_v || pos_R_v) ud.motor_telem_flags |= 0x01;
  if (cur_L_v || cur_R_v) ud.motor_telem_flags |= 0x02;
  if (rpm_L_v || rpm_R_v) ud.motor_telem_flags |= 0x04;
  if (pos_L_v || pos_R_v) ud.motor_telem_flags |= 0x08;
  if (rpm_L_v || rpm_R_v) ud.motor_telem_flags |= 0x10;

  // IMU 1-4 angles
  ud.TX1_100 = (int16_t)roundf(imu.TX1 * 100.0f);
  ud.TX2_100 = (int16_t)roundf(imu.TX2 * 100.0f);
  ud.TX3_100 = (int16_t)roundf(imu.TX3 * 100.0f);
  ud.TX4_100 = (int16_t)roundf(imu.TX4 * 100.0f);

  ud.LTAVx_10 = (int16_t)roundf(imu.LTAVx * 10.0f);
  ud.RTAVx_10 = (int16_t)roundf(imu.RTAVx * 10.0f);
  ud.battL_pct = imu.BattL;
  ud.battR_pct = imu.BattR;
  ud.batt1_pct = imu.Batt1;
  ud.batt2_pct = imu.Batt2;
  ud.batt3_pct = imu.Batt3;
  ud.batt4_pct = imu.Batt4;

  pack_uplink(data_ble, ud);

  if (active_algo_id == ALGO_POLICY) {
    if (ctrl_policy.rpi_status_valid) {
      memcpy(rpi_uplink_buf, ctrl_policy.rpi_status_buf, 40);
    }
  } else if (active_algo_id == ALGO_BASIC) {
    ctrl_basic.fill_ble_status(rpi_uplink_buf);
  } else if (active_algo_id == ALGO_ASSIST) {
    ctrl_assist.fill_ble_status(rpi_uplink_buf);
  } else if (active_algo_id == ALGO_OSC) {

    ctrl_osc.fill_ble_status(rpi_uplink_buf);
  } else if (active_algo_id == ALGO_AUTO) {

    ctrl_auto.fill_ble_status(rpi_uplink_buf);
  } else {
    memset(rpi_uplink_buf, 0, 40);
  }
  ble_pack_rpi_uplink(data_ble, rpi_uplink_buf, 40);

  const uint8_t TELE_FLAG_VALID      = 0x01;
  const uint8_t TELE_FLAG_PHYS_VALID = 0x02;
  const uint8_t TELE_FLAG_CTRL_VALID = 0x04;
  const uint8_t TELE_FLAG_SYNC_VALID = 0x08;
  const uint8_t TELE_FLAG_SYNC_FROM_PI = 0x10;

  const float dir_L_pwr = (l_ctl_dir >= 0) ? 1.0f : -1.0f;
  const float dir_R_pwr = (r_ctl_dir >= 0) ? 1.0f : -1.0f;
  float phys_pwr_L = (M2_torque_command * dir_L_pwr) * imu.LTAVx * (PI / 180.0f);
  float phys_pwr_R = (M1_torque_command * dir_R_pwr) * imu.RTAVx * (PI / 180.0f);

  int16_t sync_ang_L100 = ud.L_ang100;
  int16_t sync_ang_R100 = ud.R_ang100;
  int16_t sync_vel_L10  = ud.LTAVx_10;
  int16_t sync_vel_R10  = ud.RTAVx_10;
  int16_t sync_cmd_L100 = ud.L_cmd100;
  int16_t sync_cmd_R100 = ud.R_cmd100;
  int16_t ctrl_pwr_L100 = sat_i16((sync_cmd_L100 / 100.0f) * (sync_vel_L10 / 10.0f) * (PI / 180.0f) * 100.0f);
  int16_t ctrl_pwr_R100 = sat_i16((sync_cmd_R100 / 100.0f) * (sync_vel_R10 / 10.0f) * (PI / 180.0f) * 100.0f);
  uint16_t sync_sample_id = 0;
  uint8_t ext_flags = TELE_FLAG_VALID | TELE_FLAG_PHYS_VALID | TELE_FLAG_CTRL_VALID;
  uint8_t ext_age_ms_10 = 0xFF;

  if (active_algo_id == ALGO_POLICY && ctrl_policy.sync_valid && ctrl_policy.sync_from_pi) {
    sync_sample_id = ctrl_policy.sync_sample_id;
    sync_ang_L100 = ctrl_policy.sync_ang_L100;
    sync_ang_R100 = ctrl_policy.sync_ang_R100;
    sync_vel_L10 = ctrl_policy.sync_vel_L10;
    sync_vel_R10 = ctrl_policy.sync_vel_R10;
    ctrl_pwr_L100 = ctrl_policy.sync_ctrl_pwr_L100;
    ctrl_pwr_R100 = ctrl_policy.sync_ctrl_pwr_R100;
    ext_flags |= (TELE_FLAG_SYNC_VALID | TELE_FLAG_SYNC_FROM_PI);
    ext_age_ms_10 = 0;
  } else {

    ext_flags |= TELE_FLAG_SYNC_VALID;
    ext_age_ms_10 = 0xFF;
  }

  TelemetryExt te;
  te.flags = ext_flags;
  te.sample_id = sync_sample_id;
  te.phys_pwr_L100 = sat_i16(phys_pwr_L * 100.0f);
  te.phys_pwr_R100 = sat_i16(phys_pwr_R * 100.0f);
  te.sync_ang_L100 = sync_ang_L100;
  te.sync_ang_R100 = sync_ang_R100;
  te.sync_vel_L10 = sync_vel_L10;
  te.sync_vel_R10 = sync_vel_R10;
  te.sync_cmd_L100 = sync_cmd_L100;
  te.sync_cmd_R100 = sync_cmd_R100;
  te.ctrl_pwr_L100 = ctrl_pwr_L100;
  te.ctrl_pwr_R100 = ctrl_pwr_R100;
  te.age_ms_10 = ext_age_ms_10;
  ble_pack_telem_ext(data_ble, te);

  Serial5.write(data_ble, BLE_FRAME_LEN);
}
