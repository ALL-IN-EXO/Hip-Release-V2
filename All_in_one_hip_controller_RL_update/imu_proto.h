#ifndef _imu_proto_h
#define _imu_proto_h

#include "Arduino.h"
#include <stdio.h>
#include <stdarg.h>
#include <math.h>

typedef signed char            S8;
typedef unsigned char          U8;
typedef signed short           S16;
typedef unsigned short         U16;
typedef signed long            S32;
typedef unsigned long          U32;
typedef float                  F32;
#define pow2(x) ((x)*(x))

#define scaleAccel       0.00478515625f
#define scaleQuat        0.000030517578125f
#define scaleAngle       0.0054931640625f
#define scaleAngleSpeed  0.06103515625f
#define scaleMag         0.15106201171875f
#define scaleTemperature 0.01f
#define scaleAirPressure 0.0002384185791f
#define scaleHeight      0.0010728836f

#define CmdPacket_Begin  0x49
#define CmdPacket_End    0x4D
#define CmdPacketMaxDatSizeRx 73
#define CmdPacketMaxDatSizeTx 31

#define SerialImuLeft  Serial7
#define SerialImuRight  Serial6
#define SerialImuP1  Serial1
#define SerialImuP2  Serial2
#define SerialImuP3  Serial3
#define SerialImuP4  Serial4

#ifdef __Debug
    extern void myPrintf(const char *fmt, ...);
    #define Dbp(fmt, args...)  myPrintf(fmt, ##args)
    extern void Dbp_U8_buf(const char *sBeginInfo, const char *sEndInfo, char *sFormat, const U8 *Buf, U32 Len);
#else
    #define Dbp(fmt, args...)
    #define Dbp_U8_buf(sBeginInfo, sEndInfo, sFormat, Buf, Len)
#endif

extern U8 Cmd_GetPkt(U8 byte);      
extern U8 Cmd_GetPkt_Left(U8 byte);       
extern U8 Cmd_GetPkt_Right(U8 byte);         
extern U8 Cmd_GetPkt_1(U8 byte);      
extern U8 Cmd_GetPkt_2(U8 byte);      
extern U8 Cmd_GetPkt_3(U8 byte);      
extern U8 Cmd_GetPkt_4(U8 byte);      

extern F32 AngleX,AngleY,AngleZ;
extern F32 AngleXLeft,AngleYLeft,AngleZLeft,AngleXRight,AngleYRight,AngleZRight;     
extern F32 AngleX1,AngleY1,AngleZ1;
extern F32 AngleX2,AngleY2,AngleZ2;
extern F32 AngleX3,AngleY3,AngleZ3;
extern F32 AngleX4,AngleY4,AngleZ4;

extern F32 VelXLeft,VelYLeft,VelZLeft,VelXRight,VelYRight,VelZRight;     
extern F32 VelX1,VelY1,VelZ1,VelX2,VelY2,VelZ2;     
extern F32 VelX3,VelY3,VelZ3,VelX4,VelY4,VelZ4;     
extern U8 BattLeftPct, BattRightPct, Batt1Pct, Batt2Pct, Batt3Pct, Batt4Pct;

extern U8 isNewData;

extern void imu_test(void);
extern U8 imu_ctl;

extern U8 targetDeviceAddress;
extern void Cmd_02(void);
extern void Cmd_03(void);
extern void Cmd_03_Left(void);
extern void Cmd_03_Right(void);
extern void Cmd_03_1(void);
extern void Cmd_03_2(void);
extern void Cmd_03_3(void);
extern void Cmd_03_4(void);

extern void Cmd_18(void);
extern void Cmd_19(void);
extern void Cmd_19_Left(void);
extern void Cmd_19_Right(void);
extern void Cmd_19_1(void);
extern void Cmd_19_2(void);
extern void Cmd_19_3(void);
extern void Cmd_19_4(void);
extern void Cmd_11(void);
extern void Cmd_10(void);
extern void Cmd_10_Left(void);
extern void Cmd_10_Right(void);
extern void Cmd_10_1(void);
extern void Cmd_10_2(void);
extern void Cmd_10_3(void);
extern void Cmd_10_4(void);

extern void Cmd_12(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag);
extern void Cmd_12_Left(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag);
extern void Cmd_12_Right(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag);
extern void Cmd_12_1(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag);
extern void Cmd_12_2(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag);
extern void Cmd_12_3(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag);
extern void Cmd_12_4(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag);

extern void Cmd_13(void);
extern void Cmd_16(void);
extern void Cmd_14(void);
extern void Cmd_15(void);
extern void Cmd_07(void);

extern void Cmd_17(U8 flag);

extern void Cmd_32(void);
extern void Cmd_04(void);
extern void Cmd_05(void);

extern void Cmd_28(S32 val);
extern void Cmd_06(void);
extern void Cmd_08(void);

extern void Cmd_20(S8 *accMatrix, S8 *comMatrix);
extern void Cmd_21(void);

extern void Cmd_22(const char *bleName);
extern void Cmd_23(void);

extern void Cmd_24(U8 PowerDownVoltageFlag, U8 charge_full_mV, U8 charge_full_mA, U8 charge_mA);
extern void Cmd_25(void);
extern void Cmd_26(void);

extern void Cmd_27(U8 M);
extern void Cmd_2A(void);
extern void Cmd_2B(void);

extern void Cmd_2C(U8 idleToPowerOffTime);
extern void Cmd_2D(void);

extern void Cmd_2E(U8 DisableBleSetNameAndCahrge);
extern void Cmd_2F(void);

extern void Cmd_30(U8 address);
extern void Cmd_31(void);

extern void Cmd_33(U8 AccRange, U8 GyroRange);
extern void Cmd_34(void);

extern void Cmd_35(U8 GyroAutoVal);
extern void Cmd_36(void);

extern void Cmd_37(U8 EcoTime_10s);
extern void Cmd_38(void);

extern void Cmd_40(U8 Flag);

extern void Cmd_41(void);

extern void Cmd_42(S32 val);

extern void Cmd_43(U8 OnOff);

extern void Cmd_44(void);

extern void Cmd_47(U8 BaudRate);

extern void Cmd_48(void);

extern void Cmd_49(void);

extern void Cmd_50(U8 *TxBuf, U8 TxLen);

extern void Cmd_51(U8 isReportCycle);

#endif
