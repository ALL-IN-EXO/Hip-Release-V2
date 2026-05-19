
#pragma once

#include "imu_proto.h"

float deriv(float cur, float dt = 0.01f);

class ImuBundle {
public:
    
    float LTx=0, RTx=0;
    float LTAVx=0, RTAVx=0;
    float TX1=0, TX2=0, TX3=0, TX4=0;
    float VTX1=0, VTX2=0, VTX3=0, VTX4=0;
    uint8_t BattL=255, BattR=255, Batt1=255, Batt2=255, Batt3=255, Batt4=255;
    
    void INIT();
    void INIT_MEAN();
    void READ();

    void REZERO_LR(uint16_t warmup_ms = 400, uint16_t N = 200);

    bool ZeroToReference(float refL_deg, float refR_deg, float ref1_deg, float ref2_deg, float ref3_deg, float ref4_deg,
        uint16_t N, uint32_t warmup_ms, uint32_t timeout_ms);
    
private:
    
    void pollOneByte(HardwareSerial& port, uint8_t (&pktFunc)(uint8_t));
    void queryBatteryRoundRobin();
    float offL = 0, offR = 0;
    float off1 = 0, off2 = 0;
    float off3 = 0, off4 = 0;
    bool offset_locked = false;
    uint32_t batt_query_last_ms = 0;
    uint8_t  batt_query_idx = 0;

};
