#ifndef AUTO_DELAY_OPTIMIZER_H
#define AUTO_DELAY_OPTIMIZER_H

#include <Arduino.h>
#include <cstring>
#include <math.h>

// ============================================================

// ============================================================
static const int   ADO_BUF_LEN            = 1200;   // 12s @ 100Hz
static const float ADO_CTRL_HZ            = 100.0f;
static const float ADO_SCAN_HALF_MS       = 100.0f;
static const float ADO_SCAN_STEP_MS       = 10.0f;
static const float ADO_MAX_STEP_MS        = 20.0f;
static const float ADO_TARGET_RATIO       = 0.95f;
static const float ADO_DWELL_S            = 3.0f;
static const float ADO_UPDATE_S           = 1.0f;
static const float ADO_VALID_MIN_VEL_DPS  = 5.0f;
static const float ADO_VALID_MIN_ABS_PWR  = 0.1f;
static const float ADO_WINDOW_MIN_S       = 4.0f;
static const float ADO_WINDOW_MAX_S       = 12.0f;
static const float ADO_WINDOW_FALLBACK_S  = 8.0f;
static const float ADO_WINDOW_CYCLES      = 4.0f;
static const float ADO_MIN_DELAY_MS       = 0.0f;
static const float ADO_MAX_DELAY_MS       = 1500.0f;

static const uint8_t ADO_BLE_VERSION      = 0x03;

static const uint8_t ADO_BLE_SRC_TEENSY   = 0xFE;

// ============================================================

// ============================================================
static inline void ado_put_i16(uint8_t* buf, int off, float v, float scale) {
  int32_t iv = (int32_t)lrintf(v * scale);
  if (iv >  32767) iv =  32767;
  if (iv < -32768) iv = -32768;
  buf[off]   = (uint8_t)(iv & 0xFF);
  buf[off+1] = (uint8_t)((iv >> 8) & 0xFF);
}

// ============================================================

// ============================================================
class DelayOptimizer {
public:

  bool   enabled;
  float  delay_ms_L;
  float  delay_ms_R;
  float  best_delay_ms_L;
  float  best_delay_ms_R;
  float  cur_ratio_L;
  float  cur_ratio_R;
  float  cur_pos_per_s_L;
  float  cur_pos_per_s_R;
  float  cur_neg_per_s_L;
  float  cur_neg_per_s_R;
  bool   motion_valid_L;
  bool   motion_valid_R;

  DelayOptimizer();

  void reset(float base_delay_ms);

  void set_config(bool auto_en, float base_delay_ms);

  void push_sample(float tau_src_L, float tau_src_R,
                   float vel_L_dps, float vel_R_dps);

  void tick(unsigned long now_us, float gait_freq_hz_hz);

  void fill_ble_status(uint8_t* buf40, float runtime_scale = 1.0f) const;

private:

  float tau_src_L_[ADO_BUF_LEN];
  float tau_src_R_[ADO_BUF_LEN];
  float vel_L_[ADO_BUF_LEN];     // deg/s
  float vel_R_[ADO_BUF_LEN];
  int   buf_head_;
  int   buf_count_;

  unsigned long last_eval_us_;
  unsigned long last_change_us_L_;
  unsigned long last_change_us_R_;
  bool prev_enabled_;

  struct LegMetrics {
    float ratio;
    float pos_per_s;
    float neg_per_s;
    bool  valid;
  };

  LegMetrics compute_metrics(const float* tau_src, const float* vel,
                              int delay_frames, int window_frames) const;

  float scan_leg(const float* tau_src, const float* vel,
                 float cur_delay, int window_frames,
                 LegMetrics& out_metrics, float& out_best,
                 bool& out_motion_valid) const;

  inline int ring_idx(int from_head, int offset_back) const {
    int idx = from_head - offset_back - 1;
    if (idx < 0) idx += ADO_BUF_LEN;
    return idx;
  }
};

#endif
