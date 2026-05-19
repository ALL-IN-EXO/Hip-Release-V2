#include "imu_proto.h"

U8 targetDeviceAddress=255;

U8 CalcSum1(U8 *Buf, int Len)
{
    U8 Sum = 0;
    while (Len-- > 0)
    {
        Sum += Buf[Len];
    }
    return Sum;
}
void *Memcpy(void *s1, const void *s2, unsigned int n)
{
    char *p1 = (char*)s1;
    const char *p2 = (char*)s2;
    if (n)
    {
        n++;
        while (--n > 0)
        {
            *p1++ = *p2++;
        }
    }
    return s1;
}
#ifdef __Debug
void myPrintf(const char *fmt, ... )
{
    static char buf[256];
    va_list args;
    va_start (args, fmt);
    vsnprintf(buf, 256, fmt, args);
    va_end (args);
    Serial.print(buf);
}
void Dbp_U8_buf(const char *sBeginInfo, const char *sEndInfo,
                const char *sFormat,
                const U8 *Buf, U32 Len)
{
    U32 i;
    if (sBeginInfo)
    {
        Dbp("%s", sBeginInfo);
    }
    for (i = 0; i < Len; i++)
    {
        Dbp(sFormat, Buf[i]);
    }
    if (sEndInfo)
    {
        Dbp("%s", sEndInfo);
    }
}
#endif

static void Cmd_Write(U8 *pBuf, int Len);  
static void Cmd_RxUnpack(U8 *buf, U8 DLen);  
static void Cmd_RxUnpack_Left(U8 *buf, U8 DLen);   
static void Cmd_RxUnpack_Right(U8 *buf, U8 DLen);   

int Cmd_PackAndTx(U8 *pDat, U8 DLen)
{
    U8 buf[50 + 5 + CmdPacketMaxDatSizeTx] =
        {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0x00, 0xff};

    if((DLen == 0) || (DLen > CmdPacketMaxDatSizeTx) || (pDat==NULL))
    {
        return -1;
    }

    buf[50] = CmdPacket_Begin;
    buf[51] = targetDeviceAddress;
    buf[52] = DLen;
    Memcpy(&buf[53], pDat, DLen);
    buf[53+DLen] = CalcSum1(&buf[51], DLen+2);
    buf[54+DLen] = CmdPacket_End;

    Cmd_Write(buf, DLen+55);
    return 0;
}

int Cmd_PackAndTx_Left(U8 *pDat, U8 DLen)
{
    U8 buf[50 + 5 + CmdPacketMaxDatSizeTx] =
        {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0x00, 0xff};

    if((DLen == 0) || (DLen > CmdPacketMaxDatSizeTx) || (pDat==NULL))
    {
        return -1;
    }

    buf[50] = CmdPacket_Begin;
    buf[51] = targetDeviceAddress;
    buf[52] = DLen;
    Memcpy(&buf[53], pDat, DLen);
    buf[53+DLen] = CalcSum1(&buf[51], DLen+2);
    buf[54+DLen] = CmdPacket_End;

    Cmd_Write_Left(buf, DLen+55);
    return 0;
}

int Cmd_PackAndTx_Right(U8 *pDat, U8 DLen)
{
    U8 buf[50 + 5 + CmdPacketMaxDatSizeTx] =
        {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0x00, 0xff};

    if((DLen == 0) || (DLen > CmdPacketMaxDatSizeTx) || (pDat==NULL))
    {
        return -1;
    }

    buf[50] = CmdPacket_Begin;
    buf[51] = targetDeviceAddress;
    buf[52] = DLen;
    Memcpy(&buf[53], pDat, DLen);
    buf[53+DLen] = CalcSum1(&buf[51], DLen+2);
    buf[54+DLen] = CmdPacket_End;

    Cmd_Write_Right(buf, DLen+55);
    return 0;
}
int Cmd_PackAndTx_1(U8 *pDat, U8 DLen)
{
    U8 buf[50 + 5 + CmdPacketMaxDatSizeTx] =
        {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0x00, 0xff};

    if((DLen == 0) || (DLen > CmdPacketMaxDatSizeTx) || (pDat==NULL))
    {
        return -1;
    }

    buf[50] = CmdPacket_Begin;
    buf[51] = targetDeviceAddress;
    buf[52] = DLen;
    Memcpy(&buf[53], pDat, DLen);
    buf[53+DLen] = CalcSum1(&buf[51], DLen+2);
    buf[54+DLen] = CmdPacket_End;

    Cmd_Write_1(buf, DLen+55);
    return 0;
}

int Cmd_PackAndTx_2(U8 *pDat, U8 DLen)
{
    U8 buf[50 + 5 + CmdPacketMaxDatSizeTx] =
        {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0x00, 0xff};

    if((DLen == 0) || (DLen > CmdPacketMaxDatSizeTx) || (pDat==NULL))
    {
        return -1;
    }

    buf[50] = CmdPacket_Begin;
    buf[51] = targetDeviceAddress;
    buf[52] = DLen;
    Memcpy(&buf[53], pDat, DLen);
    buf[53+DLen] = CalcSum1(&buf[51], DLen+2);
    buf[54+DLen] = CmdPacket_End;

    Cmd_Write_2(buf, DLen+55);
    return 0;
}

int Cmd_PackAndTx_3(U8 *pDat, U8 DLen)
{
    U8 buf[50 + 5 + CmdPacketMaxDatSizeTx] =
        {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0x00, 0xff};

    if((DLen == 0) || (DLen > CmdPacketMaxDatSizeTx) || (pDat==NULL))
    {
        return -1;
    }

    buf[50] = CmdPacket_Begin;
    buf[51] = targetDeviceAddress;
    buf[52] = DLen;
    Memcpy(&buf[53], pDat, DLen);
    buf[53+DLen] = CalcSum1(&buf[51], DLen+2);
    buf[54+DLen] = CmdPacket_End;

    Cmd_Write_3(buf, DLen+55);
    return 0;
}

int Cmd_PackAndTx_4(U8 *pDat, U8 DLen)
{
    U8 buf[50 + 5 + CmdPacketMaxDatSizeTx] =
        {0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
         0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0x00, 0xff};

    if((DLen == 0) || (DLen > CmdPacketMaxDatSizeTx) || (pDat==NULL))
    {
        return -1;
    }

    buf[50] = CmdPacket_Begin;
    buf[51] = targetDeviceAddress;
    buf[52] = DLen;
    Memcpy(&buf[53], pDat, DLen);
    buf[53+DLen] = CalcSum1(&buf[51], DLen+2);
    buf[54+DLen] = CmdPacket_End;

    Cmd_Write_4(buf, DLen+55);
    return 0;
}

U8 Cmd_GetPkt(U8 byte)
{
    static U8 CS=0;
    static U8 i=0;
    static U8 RxIndex=0;

    static U8 buf[5+CmdPacketMaxDatSizeRx];
    #define cmdBegin    buf[0]
    #define cmdAddress  buf[1]
    #define cmdLen      buf[2]
    #define cmdDat     &buf[3]
    #define cmdCS       buf[3+cmdLen]
    #define cmdEnd      buf[4+cmdLen]

    CS += byte;
    switch (RxIndex)
    {
    case 0:
        if (byte == CmdPacket_Begin)
        {
            i = 0;
            buf[i++] = CmdPacket_Begin;
            CS = 0;
            RxIndex = 1;
        }
        break;
    case 1:
        buf[i++] = byte;
        if (byte == 255)
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 2:
        buf[i++] = byte;
        if ((byte > CmdPacketMaxDatSizeRx) || (byte == 0))
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 3:
        buf[i++] = byte;
        if (i >= cmdLen+3)
        {
            RxIndex++;
        }
        break;
    case 4:
        CS -= byte;
        if (CS == byte)
        {
            buf[i++] = byte;
            RxIndex++;
        }
        else
        {
            RxIndex = 0;
        }
        break;
    case 5:
        RxIndex = 0;
        if (byte == CmdPacket_End)
        {
            buf[i++] = byte;

            if ((targetDeviceAddress == cmdAddress) || (targetDeviceAddress == 255))
            {
                Dbp_U8_buf("rx: ", "\r\n",
                           "%02X ",
                           buf, i);
                Cmd_RxUnpack(&buf[3], i-5);
                return 1;
            }
        }
        break;
    default:
        RxIndex = 0;
        break;
    }

    return 0;
}

U8 Cmd_GetPkt_Left(U8 byte)   
{
    static U8 CS=0;
    static U8 i=0;
    static U8 RxIndex=0;

    static U8 buf[5+CmdPacketMaxDatSizeRx];
    #define cmdBegin    buf[0]
    #define cmdAddress  buf[1]
    #define cmdLen      buf[2]
    #define cmdDat     &buf[3]
    #define cmdCS       buf[3+cmdLen]
    #define cmdEnd      buf[4+cmdLen]

    CS += byte;
    switch (RxIndex)
    {
    case 0:
        if (byte == CmdPacket_Begin)
        {
            i = 0;
            buf[i++] = CmdPacket_Begin;
            CS = 0;
            RxIndex = 1;
        }
        break;
    case 1:
        buf[i++] = byte;
        if (byte == 255)
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 2:
        buf[i++] = byte;
        if ((byte > CmdPacketMaxDatSizeRx) || (byte == 0))
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 3:
        buf[i++] = byte;
        if (i >= cmdLen+3)
        {
            RxIndex++;
        }
        break;
    case 4:
        CS -= byte;
        if (CS == byte)
        {
            buf[i++] = byte;
            RxIndex++;
        }
        else
        {
            RxIndex = 0;
        }
        break;
    case 5:
        RxIndex = 0;
        if (byte == CmdPacket_End)
        {
            buf[i++] = byte;

            if ((targetDeviceAddress == cmdAddress) || (targetDeviceAddress == 255))
            {
                Dbp_U8_buf("rx: ", "\r\n",
                           "%02X ",
                           buf, i);
                Cmd_RxUnpack_Left(&buf[3], i-5);
                return 1;
            }
        }
        break;
    default:
        RxIndex = 0;
        break;
    }

    return 0;
}

U8 Cmd_GetPkt_Right(U8 byte)   
{
    static U8 CS=0;
    static U8 i=0;
    static U8 RxIndex=0;

    static U8 buf[5+CmdPacketMaxDatSizeRx];
    #define cmdBegin    buf[0]
    #define cmdAddress  buf[1]
    #define cmdLen      buf[2]
    #define cmdDat     &buf[3]
    #define cmdCS       buf[3+cmdLen]
    #define cmdEnd      buf[4+cmdLen]

    CS += byte;
    switch (RxIndex)
    {
    case 0:
        if (byte == CmdPacket_Begin)
        {
            i = 0;
            buf[i++] = CmdPacket_Begin;
            CS = 0;
            RxIndex = 1;
        }
        break;
    case 1:
        buf[i++] = byte;
        if (byte == 255)
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 2:
        buf[i++] = byte;
        if ((byte > CmdPacketMaxDatSizeRx) || (byte == 0))
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 3:
        buf[i++] = byte;
        if (i >= cmdLen+3)
        {
            RxIndex++;
        }
        break;
    case 4:
        CS -= byte;
        if (CS == byte)
        {
            buf[i++] = byte;
            RxIndex++;
        }
        else
        {
            RxIndex = 0;
        }
        break;
    case 5:
        RxIndex = 0;
        if (byte == CmdPacket_End)
        {
            buf[i++] = byte;

            if ((targetDeviceAddress == cmdAddress) || (targetDeviceAddress == 255))
            {
                Dbp_U8_buf("rx: ", "\r\n",
                           "%02X ",
                           buf, i);
                Cmd_RxUnpack_Right(&buf[3], i-5);
                return 1; 
            }
        }
        break;
    default:
        RxIndex = 0;
        break;
    }

    return 0;
}

 U8 Cmd_GetPkt_1(U8 byte)   
 {
     static U8 CS=0;
     static U8 i=0;
     static U8 RxIndex=0;
 
     static U8 buf[5+CmdPacketMaxDatSizeRx];
     #define cmdBegin    buf[0]
     #define cmdAddress  buf[1]
     #define cmdLen      buf[2]
     #define cmdDat     &buf[3]
     #define cmdCS       buf[3+cmdLen]
     #define cmdEnd      buf[4+cmdLen]
 
     CS += byte;
     switch (RxIndex)
     {
     case 0:
         if (byte == CmdPacket_Begin)
         {
             i = 0;
             buf[i++] = CmdPacket_Begin;
             CS = 0;
             RxIndex = 1;
         }
         break;
     case 1:
         buf[i++] = byte;
         if (byte == 255)
         {
             RxIndex = 0;
             break;
         }
         RxIndex++;
         break;
     case 2:
         buf[i++] = byte;
         if ((byte > CmdPacketMaxDatSizeRx) || (byte == 0))
         {
             RxIndex = 0;
             break;
         }
         RxIndex++;
         break;
     case 3:
         buf[i++] = byte;
         if (i >= cmdLen+3)
         {
             RxIndex++;
         }
         break;
     case 4:
         CS -= byte;
         if (CS == byte)
         {
             buf[i++] = byte;
             RxIndex++;
         }
         else
         {
             RxIndex = 0;
         }
         break;
     case 5:
         RxIndex = 0;
         if (byte == CmdPacket_End)
         {
             buf[i++] = byte;
 
             if ((targetDeviceAddress == cmdAddress) || (targetDeviceAddress == 255))
             {
                 Dbp_U8_buf("rx: ", "\r\n",
                            "%02X ",
                            buf, i);
                 Cmd_RxUnpack_1(&buf[3], i-5);
                 return 1; 
             }
         }
         break;
     default:
         RxIndex = 0;
         break;
     }
 
     return 0;
 }
 
U8 Cmd_GetPkt_2(U8 byte)   
{
    static U8 CS=0;
    static U8 i=0;
    static U8 RxIndex=0;

    static U8 buf[5+CmdPacketMaxDatSizeRx];
    #define cmdBegin    buf[0]
    #define cmdAddress  buf[1]
    #define cmdLen      buf[2]
    #define cmdDat     &buf[3]
    #define cmdCS       buf[3+cmdLen]
    #define cmdEnd      buf[4+cmdLen]

    CS += byte;
    switch (RxIndex)
    {
    case 0:
        if (byte == CmdPacket_Begin)
        {
            i = 0;
            buf[i++] = CmdPacket_Begin;
            CS = 0;
            RxIndex = 1;
        }
        break;
    case 1:
        buf[i++] = byte;
        if (byte == 255)
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 2:
        buf[i++] = byte;
        if ((byte > CmdPacketMaxDatSizeRx) || (byte == 0))
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 3:
        buf[i++] = byte;
        if (i >= cmdLen+3)
        {
            RxIndex++;
        }
        break;
    case 4:
        CS -= byte;
        if (CS == byte)
        {
            buf[i++] = byte;
            RxIndex++;
        }
        else
        {
            RxIndex = 0;
        }
        break;
    case 5:
        RxIndex = 0;
        if (byte == CmdPacket_End)
        {
            buf[i++] = byte;

            if ((targetDeviceAddress == cmdAddress) || (targetDeviceAddress == 255))
            {
                Dbp_U8_buf("rx: ", "\r\n",
                           "%02X ",
                           buf, i);
                Cmd_RxUnpack_2(&buf[3], i-5);
                return 1; 
            }
        }
        break;
    default:
        RxIndex = 0;
        break;
    }

    return 0;
}

 U8 Cmd_GetPkt_3(U8 byte)   
 {
     static U8 CS=0;
     static U8 i=0;
     static U8 RxIndex=0;
 
     static U8 buf[5+CmdPacketMaxDatSizeRx];
     #define cmdBegin    buf[0]
     #define cmdAddress  buf[1]
     #define cmdLen      buf[2]
     #define cmdDat     &buf[3]
     #define cmdCS       buf[3+cmdLen]
     #define cmdEnd      buf[4+cmdLen]
 
     CS += byte;
     switch (RxIndex)
     {
     case 0:
         if (byte == CmdPacket_Begin)
         {
             i = 0;
             buf[i++] = CmdPacket_Begin;
             CS = 0;
             RxIndex = 1;
         }
         break;
     case 1:
         buf[i++] = byte;
         if (byte == 255)
         {
             RxIndex = 0;
             break;
         }
         RxIndex++;
         break;
     case 2:
         buf[i++] = byte;
         if ((byte > CmdPacketMaxDatSizeRx) || (byte == 0))
         {
             RxIndex = 0;
             break;
         }
         RxIndex++;
         break;
     case 3:
         buf[i++] = byte;
         if (i >= cmdLen+3)
         {
             RxIndex++;
         }
         break;
     case 4:
         CS -= byte;
         if (CS == byte)
         {
             buf[i++] = byte;
             RxIndex++;
         }
         else
         {
             RxIndex = 0;
         }
         break;
     case 5:
         RxIndex = 0;
         if (byte == CmdPacket_End)
         {
             buf[i++] = byte;
 
             if ((targetDeviceAddress == cmdAddress) || (targetDeviceAddress == 255))
             {
                 Dbp_U8_buf("rx: ", "\r\n",
                            "%02X ",
                            buf, i);
                 Cmd_RxUnpack_3(&buf[3], i-5);
                 return 1; 
             }
         }
         break;
     default:
         RxIndex = 0;
         break;
     }
 
     return 0;
 }
 
U8 Cmd_GetPkt_4(U8 byte)   
{
    static U8 CS=0;
    static U8 i=0;
    static U8 RxIndex=0;

    static U8 buf[5+CmdPacketMaxDatSizeRx];
    #define cmdBegin    buf[0]
    #define cmdAddress  buf[1]
    #define cmdLen      buf[2]
    #define cmdDat     &buf[3]
    #define cmdCS       buf[3+cmdLen]
    #define cmdEnd      buf[4+cmdLen]

    CS += byte;
    switch (RxIndex)
    {
    case 0:
        if (byte == CmdPacket_Begin)
        {
            i = 0;
            buf[i++] = CmdPacket_Begin;
            CS = 0;
            RxIndex = 1;
        }
        break;
    case 1:
        buf[i++] = byte;
        if (byte == 255)
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 2:
        buf[i++] = byte;
        if ((byte > CmdPacketMaxDatSizeRx) || (byte == 0))
        {
            RxIndex = 0;
            break;
        }
        RxIndex++;
        break;
    case 3:
        buf[i++] = byte;
        if (i >= cmdLen+3)
        {
            RxIndex++;
        }
        break;
    case 4:
        CS -= byte;
        if (CS == byte)
        {
            buf[i++] = byte;
            RxIndex++;
        }
        else
        {
            RxIndex = 0;
        }
        break;
    case 5:
        RxIndex = 0;
        if (byte == CmdPacket_End)
        {
            buf[i++] = byte;

            if ((targetDeviceAddress == cmdAddress) || (targetDeviceAddress == 255))
            {
                Dbp_U8_buf("rx: ", "\r\n",
                           "%02X ",
                           buf, i);
                Cmd_RxUnpack_4(&buf[3], i-5);
                return 1; 
            }
        }
        break;
    default:
        RxIndex = 0;
        break;
    }

    return 0;
}

void Cmd_02(void)
{
    U8 buf[1] = {0x02};
    Dbp("\r\nsensor off--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_03(void)
{
    U8 buf[1] = {0x03};
    Dbp("\r\nsensor on--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_03_Left(void)
{
    U8 buf[1] = {0x03};
    Dbp("\r\nsensor on--\r\n");
    Cmd_PackAndTx_Left(buf, 1);  
}

void Cmd_03_Right(void)
{
    U8 buf[1] = {0x03};   
    Dbp("\r\nsensor on--\r\n");   
    Cmd_PackAndTx_Right(buf, 1);     
}

void Cmd_03_1(void)
{
    U8 buf[1] = {0x03};
    Dbp("\r\nsensor on--\r\n");
    Cmd_PackAndTx_1(buf, 1);  
}

void Cmd_03_2(void)
{
    U8 buf[1] = {0x03};
    Dbp("\r\nsensor on--\r\n");
    Cmd_PackAndTx_2(buf, 1);  
}

void Cmd_03_3(void)
{
    U8 buf[1] = {0x03};
    Dbp("\r\nsensor on--\r\n");
    Cmd_PackAndTx_3(buf, 1);  
}

void Cmd_03_4(void)
{
    U8 buf[1] = {0x03};
    Dbp("\r\nsensor on--\r\n");
    Cmd_PackAndTx_4(buf, 1);  
}

void Cmd_18(void)  
{
    U8 buf[1] = {0x18};
    Dbp("\r\nauto report off--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_19(void)
{
    U8 buf[1] = {0x19};
    Dbp("\r\nauto report on--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_19_Left(void)
{
    U8 buf[1] = {0x19};
    Dbp("\r\nauto report on--\r\n");
    Cmd_PackAndTx_Left(buf, 1);  
}

void Cmd_19_Right(void)
{
    U8 buf[1] = {0x19};
    Dbp("\r\nauto report on--\r\n");
    Cmd_PackAndTx_Right(buf, 1); 
}

void Cmd_19_1(void)
{
    U8 buf[1] = {0x19};
    Dbp("\r\nauto report on--\r\n");
    Cmd_PackAndTx_1(buf, 1);  
}
void Cmd_19_2(void)
{
    U8 buf[1] = {0x19};
    Dbp("\r\nauto report on--\r\n");
    Cmd_PackAndTx_2(buf, 1);  
}
void Cmd_19_3(void)
{
    U8 buf[1] = {0x19};
    Dbp("\r\nauto report on--\r\n");
    Cmd_PackAndTx_3(buf, 1);  
}
void Cmd_19_4(void)
{
    U8 buf[1] = {0x19};
    Dbp("\r\nauto report on--\r\n");
    Cmd_PackAndTx_4(buf, 1);  
}

void Cmd_11(void)
{
    U8 buf[1] = {0x11};
    Dbp("\r\nget report--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_10(void)
{
    U8 buf[1] = {0x10};
    Dbp("\r\nget report--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_10_Left(void)
{
    U8 buf[1] = {0x10};
    Dbp("\r\nget left status--\r\n");
    Cmd_PackAndTx_Left(buf, 1);
}
void Cmd_10_Right(void)
{
    U8 buf[1] = {0x10};
    Dbp("\r\nget right status--\r\n");
    Cmd_PackAndTx_Right(buf, 1);
}
void Cmd_10_1(void)
{
    U8 buf[1] = {0x10};
    Dbp("\r\nget imu1 status--\r\n");
    Cmd_PackAndTx_1(buf, 1);
}
void Cmd_10_2(void)
{
    U8 buf[1] = {0x10};
    Dbp("\r\nget imu2 status--\r\n");
    Cmd_PackAndTx_2(buf, 1);
}
void Cmd_10_3(void)
{
    U8 buf[1] = {0x10};
    Dbp("\r\nget imu3 status--\r\n");
    Cmd_PackAndTx_3(buf, 1);
}
void Cmd_10_4(void)
{
    U8 buf[1] = {0x10};
    Dbp("\r\nget imu4 status--\r\n");
    Cmd_PackAndTx_4(buf, 1);
}

void Cmd_12(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag)
{
    U8 buf[11] = {0x12};
    buf[1] = accStill;
    buf[2] = stillToZero;
    buf[3] = moveToZero;
    buf[4] = ((barometerFilter&3)<<1) | (isCompassOn&1);
    buf[5] = reportHz;
    buf[6] = gyroFilter;
    buf[7] = accFilter;
    buf[8] = compassFilter;
    buf[9] = Cmd_ReportTag&0xff;
    buf[10] = (Cmd_ReportTag>>8)&0xff;
    Dbp("\r\nset parameters--\r\n");
    Cmd_PackAndTx(buf, 11);
}

void Cmd_12_Left(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag)
{
    U8 buf[11] = {0x12};
    buf[1] = accStill;
    buf[2] = stillToZero;
    buf[3] = moveToZero;
    buf[4] = ((barometerFilter&3)<<1) | (isCompassOn&1);
    buf[5] = reportHz;
    buf[6] = gyroFilter;
    buf[7] = accFilter;
    buf[8] = compassFilter;
    buf[9] = Cmd_ReportTag&0xff;
    buf[10] = (Cmd_ReportTag>>8)&0xff;
    Dbp("\r\nset parameters--\r\n");
    Cmd_PackAndTx_Left(buf, 11);
}

void Cmd_12_Right(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag)
{
    U8 buf[11] = {0x12};
    buf[1] = accStill;
    buf[2] = stillToZero;
    buf[3] = moveToZero;
    buf[4] = ((barometerFilter&3)<<1) | (isCompassOn&1);
    buf[5] = reportHz;
    buf[6] = gyroFilter;
    buf[7] = accFilter;
    buf[8] = compassFilter;
    buf[9] = Cmd_ReportTag&0xff;
    buf[10] = (Cmd_ReportTag>>8)&0xff;
    Dbp("\r\nset parameters--\r\n");
    Cmd_PackAndTx_Right(buf, 11);
}

void Cmd_12_1(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag)
{
    U8 buf[11] = {0x12};
    buf[1] = accStill;
    buf[2] = stillToZero;
    buf[3] = moveToZero;
    buf[4] = ((barometerFilter&3)<<1) | (isCompassOn&1);
    buf[5] = reportHz;
    buf[6] = gyroFilter;
    buf[7] = accFilter;
    buf[8] = compassFilter;
    buf[9] = Cmd_ReportTag&0xff;
    buf[10] = (Cmd_ReportTag>>8)&0xff;
    Dbp("\r\nset parameters--\r\n");
    Cmd_PackAndTx_1(buf, 11);
}

void Cmd_12_2(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag)
{
    U8 buf[11] = {0x12};
    buf[1] = accStill;
    buf[2] = stillToZero;
    buf[3] = moveToZero;
    buf[4] = ((barometerFilter&3)<<1) | (isCompassOn&1);
    buf[5] = reportHz;
    buf[6] = gyroFilter;
    buf[7] = accFilter;
    buf[8] = compassFilter;
    buf[9] = Cmd_ReportTag&0xff;
    buf[10] = (Cmd_ReportTag>>8)&0xff;
    Dbp("\r\nset parameters--\r\n");
    Cmd_PackAndTx_2(buf, 11);
}

void Cmd_12_3(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag)
{
    U8 buf[11] = {0x12};
    buf[1] = accStill;
    buf[2] = stillToZero;
    buf[3] = moveToZero;
    buf[4] = ((barometerFilter&3)<<1) | (isCompassOn&1);
    buf[5] = reportHz;
    buf[6] = gyroFilter;
    buf[7] = accFilter;
    buf[8] = compassFilter;
    buf[9] = Cmd_ReportTag&0xff;
    buf[10] = (Cmd_ReportTag>>8)&0xff;
    Dbp("\r\nset parameters--\r\n");
    Cmd_PackAndTx_3(buf, 11);
}

void Cmd_12_4(U8 accStill, U8 stillToZero, U8 moveToZero,  U8 isCompassOn, U8 barometerFilter, U8 reportHz, U8 gyroFilter, U8 accFilter, U8 compassFilter, U16 Cmd_ReportTag)
{
    U8 buf[11] = {0x12};
    buf[1] = accStill;
    buf[2] = stillToZero;
    buf[3] = moveToZero;
    buf[4] = ((barometerFilter&3)<<1) | (isCompassOn&1);
    buf[5] = reportHz;
    buf[6] = gyroFilter;
    buf[7] = accFilter;
    buf[8] = compassFilter;
    buf[9] = Cmd_ReportTag&0xff;
    buf[10] = (Cmd_ReportTag>>8)&0xff;
    Dbp("\r\nset parameters--\r\n");
    Cmd_PackAndTx_4(buf, 11);
}

void Cmd_13(void)
{
    U8 buf[1] = {0x13};
    Dbp("\r\nclear INS position--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_16(void)
{
    U8 buf[1] = {0x16};
    Dbp("\r\nclear steps--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_14(void)
{
    U8 buf[1] = {0x14};
    Dbp("\r\nRestore calibration parameters from factory mode--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_15(void)
{
    U8 buf[3] = {0x15, 0x88, 0x99};
    Dbp("\r\nSave calibration parameters to factory mode--\r\n");
    Cmd_PackAndTx(buf, 3);
}

void Cmd_07(void)
{
    U8 buf[1] = {0x07};
    Dbp("\r\nacceleration calibration--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_17(U8 flag)
{
    U8 buf[2] = {0x17};
    buf[1] = flag;
    if (flag == 0)
    {
        Dbp("\r\ncalibration request start--\r\n");
    }
    else if (flag == 1)
    {
        Dbp("calibration request next point--\r\n");
    }
    else if (flag == 255)
    {
        Dbp("calibration request stop--\r\n");
    }
    else
    {
        return;
    }
    Cmd_PackAndTx(buf, 2);
}

void Cmd_32(void)
{
    U8 buf[1] = {0x32};
    Dbp("\r\ncompass calibrate begin--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_04(void)
{
    U8 buf[1] = {0x04};
    Dbp("\r\ncompass calibrate end--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_05(void)
{
    U8 buf[1] = {0x05};
    Dbp("\r\nz-axes to zero--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_06(void)
{
    U8 buf[1] = {0x06};
    Dbp("\r\nWorldXYZ-axes to zero--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_08(void)
{
    U8 buf[1] = {0x08};
    Dbp("\r\naxesZ WorldXYZ-axes to zero--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_20(S8 *accMatrix, S8 *comMatrix)
{
    U8 buf[19] = {0x20};
    Memcpy(&buf[1],  accMatrix, 9);
    Memcpy(&buf[10], comMatrix, 9);
    Dbp("\r\nz-axes to zero--\r\n");
    Cmd_PackAndTx(buf, 19);
}

void Cmd_21(void)
{
    U8 buf[1] = {0x21};
    Dbp("\r\nget PCB direction--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_22(const char *bleName)
{
    U8 buf[17] = {0x22};
    Memcpy(&buf[1],  bleName, 16);
    Dbp("\r\nset BLE name--\r\n");
    Cmd_PackAndTx(buf, 17);
}

void Cmd_23(void)
{
    U8 buf[1] = {0x23};
    Dbp("\r\nget BLE name--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_24(U8 PowerDownVoltageFlag, U8 charge_full_mV, U8 charge_full_mA, U8 charge_mA)
{
    U8 buf[5] = {0x24};
    buf[1] = (PowerDownVoltageFlag <= 1)? PowerDownVoltageFlag:1;
    buf[2] = (charge_full_mV <= 10)? charge_full_mV:10;
    buf[3] = (charge_full_mA <= 7)? charge_full_mA:7;
    buf[4] = (charge_mA <= 15)? charge_mA:15;
    Dbp("\r\nset PowerDownVoltage and charge parameters--\r\n");
    Cmd_PackAndTx(buf, 5);
}

void Cmd_25(void)
{
    U8 buf[1] = {0x25};
    Dbp("\r\nget PowerDownVoltage and charge parameters--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_26(void)
{
    U8 buf[1] = {0x26};
    Dbp("\r\nble disconnect--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_27(U8 M)
{
    U8 buf[2] = {0x27};
    buf[1] = (M<<4)&0xf0;
    Dbp("\r\nset gpio--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_2A(void)
{
    U8 buf[1] = {0x2A};
    Dbp("\r\nreset--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_2B(void)
{
    U8 buf[1] = {0x2B};
    Dbp("\r\npower off--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_2C(U8 idleToPowerOffTime)
{
    U8 buf[2] = {0x2C};
    buf[1] = idleToPowerOffTime;
    Dbp("\r\nset idleToPowerOffTime--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_2D(void)
{
    U8 buf[1] = {0x2D};
    Dbp("\r\nget idleToPowerOffTime--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_2E(U8 DisableBleSetNameAndCahrge)
{
    U8 buf[2] = {0x2E};
    buf[1] = (DisableBleSetNameAndCahrge <= 1)? DisableBleSetNameAndCahrge:1;
    Dbp("\r\nset FlagForDisableBleSetNameAndCahrge--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_2F(void)
{
    U8 buf[1] = {0x2F};
    Dbp("\r\nget FlagForDisableBleSetNameAndCahrge--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_30(U8 address)
{
    U8 buf[2] = {0x30};
    buf[1] = (address <= 254)? address:254;
    Dbp("\r\nset address--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_31(void)
{
    U8 buf[1] = {0x31};
    Dbp("\r\nget address--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_33(U8 AccRange, U8 GyroRange)
{
    U8 buf[3] = {0x33};
    buf[1] = (AccRange <= 3)? AccRange:3;
    buf[2] = (GyroRange <= 3)? GyroRange:3;
    Dbp("\r\nset accelRange and gyroRange--\r\n");
    Cmd_PackAndTx(buf, 3);
}

void Cmd_34(void)
{
    U8 buf[1] = {0x34};
    Dbp("\r\nget accelRange and gyroRange--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_35(U8 GyroAutoVal)
{
    U8 buf[2] = {0x35};
    buf[1] = GyroAutoVal;
    Dbp("\r\nset GyroAutoVal--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_36(void)
{
    U8 buf[1] = {0x36};
    Dbp("\r\nget GyroAutoVal--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_37(U8 EcoTime_10s)
{
    U8 buf[2] = {0x37};
    buf[1] = EcoTime_10s;
    Dbp("\r\nset EcoTime_10s--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_38(void)
{
    U8 buf[1] = {0x38};
    Dbp("\r\nget EcoTime_10s--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_28(S32 val)
{
    U8 buf[5] = {0x28};
    buf[1] = (U8)(val & 0xFF);
    buf[2] = (U8)((val >> 8) & 0xFF);
    buf[3] = (U8)((val >> 16) & 0xFF);
    buf[4] = (U8)((val >> 24) & 0xFF);
    Dbp("\r\nset AngleZ--\r\n");
    Cmd_PackAndTx(buf, 5);
}

void Cmd_40(U8 Flag)
{
    U8 buf[2] = {0x40};
    buf[1] = Flag;
    Dbp("\r\nset WorkMode--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_41(void)
{
    U8 buf[1] = {0x41};
    Dbp("\r\nget WorkMode--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_42(S32 val)
{
    U8 buf[5] = {0x42};
    buf[1] = (U8)(val & 0xFF);
    buf[2] = (U8)((val >> 8) & 0xFF);
    buf[3] = (U8)((val >> 16) & 0xFF);
    buf[4] = (U8)((val >> 24) & 0xFF);
    Dbp("\r\nset height--\r\n");
    Cmd_PackAndTx(buf, 5);
}

void Cmd_43(U8 OnOff)
{
    U8 buf[2] = {0x43};
    buf[1] = OnOff;
    Dbp("\r\nset HeightAutoFlag--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_44(void)
{
    U8 buf[1] = {0x44};
    Dbp("\r\nget HeightAutoFlag--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_47(U8 BaudRate)
{
    U8 buf[2] = {0x47};
    buf[1] = BaudRate;
    Dbp("\r\nset BaudRate--\r\n");
    Cmd_PackAndTx(buf, 2);
}

void Cmd_48(void)
{
    U8 buf[1] = {0x48};
    Dbp("\r\nget BaudRate--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_49(void)
{
    U8 buf[1] = {0x49};
    Dbp("\r\nLed blink--\r\n");
    Cmd_PackAndTx(buf, 1);
}

void Cmd_50(U8 *TxBuf, U8 TxLen)
{
    U8 buf[CmdPacketMaxDatSizeTx]={0x50};
    if (TxLen >= CmdPacketMaxDatSizeTx)
    {
        Dbp("\r\nErr:Cmd_50--\r\n");
        return;
    }
    Memcpy(&buf[1], TxBuf, TxLen);
    Cmd_PackAndTx(buf, TxLen + 1);
}

void Cmd_51(U8 isReportCycle)
{
    U8 buf[3] = {0x51};
    if (isReportCycle)
    {
        buf[1] = 0xAA; buf[2] = 0xBB;
        Dbp("\r\nis Report Cycle--\r\n");
    }
    else
    {
        buf[1] = 0; buf[2] = 0;
        Dbp("\r\nis Report Euler--\r\n");
    }
    Cmd_PackAndTx(buf, 3);
}

F32 AngleX,AngleY,AngleZ;
F32 AngleXLeft,AngleYLeft,AngleZLeft,AngleXRight,AngleYRight,AngleZRight;
F32 AngleX1,AngleY1,AngleZ1;
F32 AngleX2,AngleY2,AngleZ2;
F32 AngleX3,AngleY3,AngleZ3;
F32 AngleX4,AngleY4,AngleZ4;

F32 VelXLeft,VelYLeft,VelZLeft,VelXRight,VelYRight,VelZRight;   
F32 VelX1,VelY1,VelZ1,VelX2,VelY2,VelZ2;     
F32 VelX3,VelY3,VelZ3,VelX4,VelY4,VelZ4; 
U8 BattLeftPct = 255, BattRightPct = 255, Batt1Pct = 255, Batt2Pct = 255, Batt3Pct = 255, Batt4Pct = 255;

U8 isNewData=0;

static void Cmd_RxUnpack(U8 *buf, U8 DLen)
{
    U16 ctl;
    U8 L;
    U8 tmpU8;
    U16 tmpU16;
    U32 tmpU32;
    F32 tmpX, tmpY, tmpZ, tmpAbs;

    switch (buf[0])
    {
    case 0x02:
        Dbp("\t sensor off success\r\n");
        break;
    case 0x03:
        Dbp("\t sensor on success\r\n");
        break;
    case 0x32:
        Dbp("\t compass calibrate begin\r\n");
        break;
    case 0x04:
        Dbp("\t compass calibrate end\r\n");
        break;
    case 0x05:
        Dbp("\t z-axes to zero success\r\n");
        break;
    case 0x06:
        Dbp("\t WorldXYZ-axes to zero success\r\n");
        break;
    case 0x07:
        Dbp("\t acceleration calibration, Hold still for 9 seconds\r\n");
        break;
    case 0x08:
        Dbp("\t axesZ WorldXYZ-axes to zero success\r\n");
        break;
    case 0x10:
        Dbp("\t still limit: %u\r\n", buf[1]);
        Dbp("\t still to zero: %u\r\n", buf[2]);
        Dbp("\t move to zero: %u\r\n", buf[3]);
        Dbp("\t compass: %s\r\n", ((buf[4]>>0) & 0x01)? "on":"off" );
        Dbp("\t barometer filter: %u\r\n", (buf[4]>>1) & 0x03);
        Dbp("\t IMU: %s\r\n", ((buf[4]>>3) & 0x01)? "on":"off" );
        Dbp("\t auto report: %s\r\n", ((buf[4]>>4) & 0x01)? "on":"off" );
        Dbp("\t FPS: %u\r\n", buf[5]);
        Dbp("\t gyro filter: %u\r\n", buf[6]);
        Dbp("\t acc filter: %u\r\n", buf[7]);
        Dbp("\t compass filter: %u\r\n", buf[8]);
        Dbp("\t subscribe tag: 0x%04X\r\n", (U16)(((U16)buf[10]<<8) | buf[9]));
        Dbp("\t charged state: %u\r\n", buf[11]);
        Dbp("\t battery level: %u%%\r\n", buf[12]);
        Dbp("\t battery voltage: %u mv\r\n", (U16)(((U16)buf[14]<<8) | buf[13]));
        Dbp("\t Mac: %02X:%02X:%02X:%02X:%02X:%02X\r\n", buf[15],buf[16],buf[17],buf[18],buf[19],buf[20]);
        Dbp("\t version: %s\r\n", &buf[21]);
        Dbp("\t product model: %s\r\n", &buf[27]);
        break;
    case 0x11:
        ctl = ((U16)buf[2] << 8) | buf[1];
        Dbp("\t subscribe tag: 0x%04X\r\n", ctl);
        Dbp("\t ms: %lu\r\n", (U32)(((U32)buf[6]<<24) | ((U32)buf[5]<<16) | ((U32)buf[4]<<8) | ((U32)buf[3]<<0)));

        L =7;
        if ((ctl & 0x0001) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\ta_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0002) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tA_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0004) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tG_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0008) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tC_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0010) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleTemperature; L += 2; Dbp("\ttemperature: %ld\r\n", (S32)(tmpX*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpY = (S32)tmpU32 * scaleAirPressure; L += 3; Dbp("\tairPressure: %ld\r\n", (S32)(tmpY*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpZ = (S32)tmpU32 * scaleHeight; L += 3; Dbp("\theight: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0020) != 0)
        {
            tmpAbs = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tw: %ld\r\n", (S32)(tmpAbs*1000.0f));// w
            tmpX =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tx: %ld\r\n", (S32)(tmpX*1000.0f)); // x
            tmpY =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\ty: %ld\r\n", (S32)(tmpY*1000.0f)); // y
            tmpZ =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tz: %ld\r\n", (S32)(tmpZ*1000.0f)); // z
        }
        if ((ctl & 0x0040) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            AngleX = tmpX;
            AngleY = tmpY;
            AngleZ = tmpZ;
        }
        if ((ctl & 0x0080) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetZ: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0100) != 0)
        {
            tmpU32 = (U32)(((U32)buf[L+3]<<24) | ((U32)buf[L+2]<<16) | ((U32)buf[L+1]<<8) | ((U32)buf[L]<<0)); L += 4; Dbp("\tsteps: %lu\r\n", tmpU32);
            tmpU8 = buf[L]; L += 1;
            Dbp("\t walking: %s\r\n", (tmpU8 & 0x01)?  "yes" : "no");
            Dbp("\t running: %s\r\n", (tmpU8 & 0x02)?  "yes" : "no");
            Dbp("\t biking: %s\r\n",  (tmpU8 & 0x04)?  "yes" : "no");
            Dbp("\t driving: %s\r\n", (tmpU8 & 0x08)?  "yes" : "no");
        }
        if ((ctl & 0x0200) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tas_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0400) != 0)
        {
            tmpU16 = (U16)(((U16)buf[L+1]<<8) | ((U16)buf[L]<<0)); L += 2; Dbp("\tadc: %umv\r\n", tmpU16);
        }
        if ((ctl & 0x0800) != 0)
        {
            tmpU8 = buf[L]; L += 1;
            Dbp("\t GPIO1  M:%X, N:%X\r\n", (tmpU8>>4)&0x0f, (tmpU8)&0x0f);
        }
        isNewData = 1;
        break;
    case 0x12:
        Dbp("\t set parameters success\r\n");
        break;
    case 0x13:
        Dbp("\t clear INS position success\r\n");
        break;
    case 0x14:
        Dbp("\t Restore calibration parameters from factory mode success\r\n");
        break;
    case 0x15:
        Dbp("\t Save calibration parameters to factory mode success\r\n");
        break;
    case 0x16:
        Dbp("\t clear steps success\r\n");
        break;
    case 0x17:
        if (buf[1] == 255)
        {
            Dbp("\t calibration success, please wait 10 seconds\r\n");
        }
        else if (buf[1] == 254)
        {
            Dbp("\t calibration fail, gyro error\r\n");
        }
        else if (buf[1] == 253)
        {
            Dbp("\t calibration fail, accelerometer error\r\n");
        }
        else if (buf[1] == 252)
        {
            Dbp("\t calibration fail, compass error\r\n");
        }
        else if (buf[1] == 251)
        {
            Dbp("\t calibration fail, Hasn't started\r\n");
        }
        else if (buf[1] != 0)
        {
            Dbp("\t calibration, Points collected is %u\r\n", buf[1]);
        }
        else
        {
            Dbp("\t calibration is running\r\n");
        }
        break;
    case 0x18:
        Dbp("\t auto report off\r\n");
        break;
    case 0x19:
        Dbp("\t auto report on\r\n");
        break;
    case 0x20:
        Dbp("\t set PCB direction success\r\n");
        break;
    case 0x21:
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[1], 9);
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[10], 9);
        break;
    case 0x22:
        Dbp("\t set BLE name success\r\n");
        break;
    case 0x23:
        Dbp("\t get BLE name: %s\r\n", &buf[1]);
        break;
    case 0x24:
        Dbp("\t set PowerDownVoltage and charge parameters success\r\n");
        break;
    case 0x25:
        Dbp("\t PowerDownVoltageFlag: %u\r\n", buf[1]);
        Dbp("\t charge_full_mV: %u\r\n", buf[2]);
        Dbp("\t charge_full_mA: %u ma\r\n", buf[3]);
        Dbp("\t charge_mA: %u ma\r\n", buf[4]);
        break;
    case 0x27:
        Dbp("\t set gpio success\r\n");
        break;
    case 0x28:
        Dbp("\t set AngleZ success\r\n");
        break;
    case 0x2A:
        Dbp("\t will reset\r\n");
        break;
    case 0x2B:
        Dbp("\t will power off\r\n");
        break;
    case 0x2C:
        Dbp("\t set idleToPowerOffTime success\r\n");
        break;
    case 0x2D:
        Dbp("\t idleToPowerOffTime:%u minutes\r\n", buf[1]*10);
        break;
    case 0x2E:
        Dbp("\t set FlagForDisableBleSetNameAndCahrge success\r\n");
        break;
    case 0x2F:
        Dbp("\t FlagForDisableBleSetNameAndCahrge:%u\r\n", buf[1]);
        break;
    case 0x30:
        Dbp("\t set address success\r\n");
        break;
    case 0x31:
        Dbp("\t address:%u\r\n", buf[1]);
        break;
    case 0x33:
        Dbp("\t set accelRange and gyroRange success\r\n");
        break;
    case 0x34:
        Dbp("\t accelRange:%u gyroRange:%u\r\n", buf[1], buf[2]);
        break;
    case 0x35:
        Dbp("\t set GyroAutoVal success\r\n");
        break;
    case 0x36:
        Dbp("\t GyroAutoVal:%u\r\n", buf[1]);
        break;
    case 0x37:
        Dbp("\t set EcoTime success\r\n");
        break;
    case 0x38:
        Dbp("\t EcoTime:%u\r\n", buf[1]);
        break;
    case 0x40:
        Dbp("\t set WorkMode success\r\n");
        break;
    case 0x41:
        Dbp("\t WorkMode:%u\r\n", buf[1]);
        break;		
    case 0x42:
        Dbp("\t set Height success\r\n");
        break;
    case 0x43:
        Dbp("\t set HeightAutoFlag success\r\n");
        break;
    case 0x44:
        Dbp("\t HeightAutoFlag:%u\r\n", buf[1]);
        break;
    case 0x47:
        Dbp("\t set BaudRate success\r\n");
        break;
    case 0x48:
        Dbp("\t BaudRate:%u\r\n", buf[1]);
        break;
    case 0x50:
        Dbp_U8_buf("DTU: ", "\r\n",
           "%02X ",
           &buf[1], DLen-1);
        break;
    case 0x51:
        Dbp("\t set Cycle success\r\n");
        break;

    default:
        break;
    }
}

static void Cmd_RxUnpack_Left(U8 *buf, U8 DLen)
{
    U16 ctl;
    U8 L;
    U8 tmpU8;
    U16 tmpU16;
    U32 tmpU32;
    F32 tmpX, tmpY, tmpZ, tmpAbs;

    switch (buf[0])
    {
    case 0x02:
        Dbp("\t sensor off success\r\n");
        break;
    case 0x03:
        Dbp("\t sensor on success\r\n");
        break;
    case 0x32:
        Dbp("\t compass calibrate begin\r\n");
        break;
    case 0x04:
        Dbp("\t compass calibrate end\r\n");
        break;
    case 0x05:
        Dbp("\t z-axes to zero success\r\n");
        break;
    case 0x06:
        Dbp("\t WorldXYZ-axes to zero success\r\n");
        break;
    case 0x07:
        Dbp("\t acceleration calibration, Hold still for 9 seconds\r\n");
        break;
    case 0x08:
        Dbp("\t axesZ WorldXYZ-axes to zero success\r\n");
        break;
    case 0x10:
        Dbp("\t still limit: %u\r\n", buf[1]);
        Dbp("\t still to zero: %u\r\n", buf[2]);
        Dbp("\t move to zero: %u\r\n", buf[3]);
        Dbp("\t compass: %s\r\n", ((buf[4]>>0) & 0x01)? "on":"off" );
        Dbp("\t barometer filter: %u\r\n", (buf[4]>>1) & 0x03);
        Dbp("\t IMU: %s\r\n", ((buf[4]>>3) & 0x01)? "on":"off" );
        Dbp("\t auto report: %s\r\n", ((buf[4]>>4) & 0x01)? "on":"off" );
        Dbp("\t FPS: %u\r\n", buf[5]);
        Dbp("\t gyro filter: %u\r\n", buf[6]);
        Dbp("\t acc filter: %u\r\n", buf[7]);
        Dbp("\t compass filter: %u\r\n", buf[8]);
        Dbp("\t subscribe tag: 0x%04X\r\n", (U16)(((U16)buf[10]<<8) | buf[9]));
        Dbp("\t charged state: %u\r\n", buf[11]);
        Dbp("\t battery level: %u%%\r\n", buf[12]);
        BattLeftPct = buf[12];
        Dbp("\t battery voltage: %u mv\r\n", (U16)(((U16)buf[14]<<8) | buf[13]));
        Dbp("\t Mac: %02X:%02X:%02X:%02X:%02X:%02X\r\n", buf[15],buf[16],buf[17],buf[18],buf[19],buf[20]);
        Dbp("\t version: %s\r\n", &buf[21]);
        Dbp("\t product model: %s\r\n", &buf[27]);
        break;
    case 0x11:
        ctl = ((U16)buf[2] << 8) | buf[1];
        Dbp("\t subscribe tag: 0x%04X\r\n", ctl);
        Dbp("\t ms: %lu\r\n", (U32)(((U32)buf[6]<<24) | ((U32)buf[5]<<16) | ((U32)buf[4]<<8) | ((U32)buf[3]<<0)));

        L =7;
        if ((ctl & 0x0001) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\ta_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0002) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tA_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0004) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tG_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));

            VelXLeft = tmpX; 
            VelYLeft = tmpY; 
            VelZLeft = tmpZ; 
        }
        if ((ctl & 0x0008) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tC_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0010) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleTemperature; L += 2; Dbp("\ttemperature: %ld\r\n", (S32)(tmpX*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpY = (S32)tmpU32 * scaleAirPressure; L += 3; Dbp("\tairPressure: %ld\r\n", (S32)(tmpY*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpZ = (S32)tmpU32 * scaleHeight; L += 3; Dbp("\theight: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0020) != 0)
        {
            tmpAbs = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tw: %ld\r\n", (S32)(tmpAbs*1000.0f));// w
            tmpX =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tx: %ld\r\n", (S32)(tmpX*1000.0f)); // x
            tmpY =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\ty: %ld\r\n", (S32)(tmpY*1000.0f)); // y
            tmpZ =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tz: %ld\r\n", (S32)(tmpZ*1000.0f)); // z
        }
        if ((ctl & 0x0040) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            AngleXLeft = tmpX; 
            AngleYLeft = tmpY;
            AngleZLeft = tmpZ;
        }
        if ((ctl & 0x0080) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetZ: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0100) != 0)
        {
            tmpU32 = (U32)(((U32)buf[L+3]<<24) | ((U32)buf[L+2]<<16) | ((U32)buf[L+1]<<8) | ((U32)buf[L]<<0)); L += 4; Dbp("\tsteps: %lu\r\n", tmpU32);
            tmpU8 = buf[L]; L += 1;
            Dbp("\t walking: %s\r\n", (tmpU8 & 0x01)?  "yes" : "no");
            Dbp("\t running: %s\r\n", (tmpU8 & 0x02)?  "yes" : "no");
            Dbp("\t biking: %s\r\n",  (tmpU8 & 0x04)?  "yes" : "no");
            Dbp("\t driving: %s\r\n", (tmpU8 & 0x08)?  "yes" : "no");
        }
        if ((ctl & 0x0200) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tas_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0400) != 0)
        {
            tmpU16 = (U16)(((U16)buf[L+1]<<8) | ((U16)buf[L]<<0)); L += 2; Dbp("\tadc: %umv\r\n", tmpU16);
        }
        if ((ctl & 0x0800) != 0)
        {
            tmpU8 = buf[L]; L += 1;
            Dbp("\t GPIO1  M:%X, N:%X\r\n", (tmpU8>>4)&0x0f, (tmpU8)&0x0f);
        }
        isNewData = 1;
        break;
    case 0x12:
        Dbp("\t set parameters success\r\n");
        break;
    case 0x13:
        Dbp("\t clear INS position success\r\n");
        break;
    case 0x14:
        Dbp("\t Restore calibration parameters from factory mode success\r\n");
        break;
    case 0x15:
        Dbp("\t Save calibration parameters to factory mode success\r\n");
        break;
    case 0x16:
        Dbp("\t clear steps success\r\n");
        break;
    case 0x17:
        if (buf[1] == 255)
        {
            Dbp("\t calibration success, please wait 10 seconds\r\n");
        }
        else if (buf[1] == 254)
        {
            Dbp("\t calibration fail, gyro error\r\n");
        }
        else if (buf[1] == 253)
        {
            Dbp("\t calibration fail, accelerometer error\r\n");
        }
        else if (buf[1] == 252)
        {
            Dbp("\t calibration fail, compass error\r\n");
        }
        else if (buf[1] == 251)
        {
            Dbp("\t calibration fail, Hasn't started\r\n");
        }
        else if (buf[1] != 0)
        {
            Dbp("\t calibration, Points collected is %u\r\n", buf[1]);
        }
        else
        {
            Dbp("\t calibration is running\r\n");
        }
        break;
    case 0x18:
        Dbp("\t auto report off\r\n");
        break;
    case 0x19:
        Dbp("\t auto report on\r\n");
        break;
    case 0x20:
        Dbp("\t set PCB direction success\r\n");
        break;
    case 0x21:
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[1], 9);
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[10], 9);
        break;
    case 0x22:
        Dbp("\t set BLE name success\r\n");
        break;
    case 0x23:
        Dbp("\t get BLE name: %s\r\n", &buf[1]);
        break;
    case 0x24:
        Dbp("\t set PowerDownVoltage and charge parameters success\r\n");
        break;
    case 0x25:
        Dbp("\t PowerDownVoltageFlag: %u\r\n", buf[1]);
        Dbp("\t charge_full_mV: %u\r\n", buf[2]);
        Dbp("\t charge_full_mA: %u ma\r\n", buf[3]);
        Dbp("\t charge_mA: %u ma\r\n", buf[4]);
        break;
    case 0x27:
        Dbp("\t set gpio success\r\n");
        break;
    case 0x28:
        Dbp("\t set AngleZ success\r\n");
        break;
    case 0x2A:
        Dbp("\t will reset\r\n");
        break;
    case 0x2B:
        Dbp("\t will power off\r\n");
        break;
    case 0x2C:
        Dbp("\t set idleToPowerOffTime success\r\n");
        break;
    case 0x2D:
        Dbp("\t idleToPowerOffTime:%u minutes\r\n", buf[1]*10);
        break;
    case 0x2E:
        Dbp("\t set FlagForDisableBleSetNameAndCahrge success\r\n");
        break;
    case 0x2F:
        Dbp("\t FlagForDisableBleSetNameAndCahrge:%u\r\n", buf[1]);
        break;
    case 0x30:
        Dbp("\t set address success\r\n");
        break;
    case 0x31:
        Dbp("\t address:%u\r\n", buf[1]);
        break;
    case 0x33:
        Dbp("\t set accelRange and gyroRange success\r\n");
        break;
    case 0x34:
        Dbp("\t accelRange:%u gyroRange:%u\r\n", buf[1], buf[2]);
        break;
    case 0x35:
        Dbp("\t set GyroAutoVal success\r\n");
        break;
    case 0x36:
        Dbp("\t GyroAutoVal:%u\r\n", buf[1]);
        break;
    case 0x37:
        Dbp("\t set EcoTime success\r\n");
        break;
    case 0x38:
        Dbp("\t EcoTime:%u\r\n", buf[1]);
        break;
    case 0x40:
        Dbp("\t set WorkMode success\r\n");
        break;
    case 0x41:
        Dbp("\t WorkMode:%u\r\n", buf[1]);
        break;		
    case 0x42:
        Dbp("\t set Height success\r\n");
        break;
    case 0x43:
        Dbp("\t set HeightAutoFlag success\r\n");
        break;
    case 0x44:
        Dbp("\t HeightAutoFlag:%u\r\n", buf[1]);
        break;
    case 0x47:
        Dbp("\t set BaudRate success\r\n");
        break;
    case 0x48:
        Dbp("\t BaudRate:%u\r\n", buf[1]);
        break;
    case 0x50:
        Dbp_U8_buf("DTU: ", "\r\n",
           "%02X ",
           &buf[1], DLen-1);
        break;
    case 0x51:
        Dbp("\t set Cycle success\r\n");
        break;

    default:
        break;
    }
}

static void Cmd_RxUnpack_Right(U8 *buf, U8 DLen)
{
    U16 ctl;
    U8 L;
    U8 tmpU8;
    U16 tmpU16;
    U32 tmpU32;
    F32 tmpX, tmpY, tmpZ, tmpAbs;

    switch (buf[0])
    {
    case 0x02:
        Dbp("\t sensor off success\r\n");
        break;
    case 0x03:
        Dbp("\t sensor on success\r\n");
        break;
    case 0x32:
        Dbp("\t compass calibrate begin\r\n");
        break;
    case 0x04:
        Dbp("\t compass calibrate end\r\n");
        break;
    case 0x05:
        Dbp("\t z-axes to zero success\r\n");
        break;
    case 0x06:
        Dbp("\t WorldXYZ-axes to zero success\r\n");
        break;
    case 0x07:
        Dbp("\t acceleration calibration, Hold still for 9 seconds\r\n");
        break;
    case 0x08:
        Dbp("\t axesZ WorldXYZ-axes to zero success\r\n");
        break;
    case 0x10:
        Dbp("\t still limit: %u\r\n", buf[1]);
        Dbp("\t still to zero: %u\r\n", buf[2]);
        Dbp("\t move to zero: %u\r\n", buf[3]);
        Dbp("\t compass: %s\r\n", ((buf[4]>>0) & 0x01)? "on":"off" );
        Dbp("\t barometer filter: %u\r\n", (buf[4]>>1) & 0x03);
        Dbp("\t IMU: %s\r\n", ((buf[4]>>3) & 0x01)? "on":"off" );
        Dbp("\t auto report: %s\r\n", ((buf[4]>>4) & 0x01)? "on":"off" );
        Dbp("\t FPS: %u\r\n", buf[5]);
        Dbp("\t gyro filter: %u\r\n", buf[6]);
        Dbp("\t acc filter: %u\r\n", buf[7]);
        Dbp("\t compass filter: %u\r\n", buf[8]);
        Dbp("\t subscribe tag: 0x%04X\r\n", (U16)(((U16)buf[10]<<8) | buf[9]));
        Dbp("\t charged state: %u\r\n", buf[11]);
        Dbp("\t battery level: %u%%\r\n", buf[12]);
        BattRightPct = buf[12];
        Dbp("\t battery voltage: %u mv\r\n", (U16)(((U16)buf[14]<<8) | buf[13]));
        Dbp("\t Mac: %02X:%02X:%02X:%02X:%02X:%02X\r\n", buf[15],buf[16],buf[17],buf[18],buf[19],buf[20]);
        Dbp("\t version: %s\r\n", &buf[21]);
        Dbp("\t product model: %s\r\n", &buf[27]);
        break;
    case 0x11:
        ctl = ((U16)buf[2] << 8) | buf[1];
        Dbp("\t subscribe tag: 0x%04X\r\n", ctl);
        Dbp("\t ms: %lu\r\n", (U32)(((U32)buf[6]<<24) | ((U32)buf[5]<<16) | ((U32)buf[4]<<8) | ((U32)buf[3]<<0)));

        L =7;
        if ((ctl & 0x0001) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\ta_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0002) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tA_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0004) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tG_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
            VelXRight = tmpX; 
            VelYRight = tmpY; 
            VelZRight = tmpZ; 
        }
        if ((ctl & 0x0008) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tC_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0010) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleTemperature; L += 2; Dbp("\ttemperature: %ld\r\n", (S32)(tmpX*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpY = (S32)tmpU32 * scaleAirPressure; L += 3; Dbp("\tairPressure: %ld\r\n", (S32)(tmpY*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpZ = (S32)tmpU32 * scaleHeight; L += 3; Dbp("\theight: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0020) != 0)
        {
            tmpAbs = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tw: %ld\r\n", (S32)(tmpAbs*1000.0f));// w
            tmpX =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tx: %ld\r\n", (S32)(tmpX*1000.0f)); // x
            tmpY =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\ty: %ld\r\n", (S32)(tmpY*1000.0f)); // y
            tmpZ =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tz: %ld\r\n", (S32)(tmpZ*1000.0f)); // z
        }
        if ((ctl & 0x0040) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            AngleXRight = tmpX;  
            AngleYRight = tmpY;
            AngleZRight = tmpZ;
        }
        if ((ctl & 0x0080) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetZ: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0100) != 0)
        {
            tmpU32 = (U32)(((U32)buf[L+3]<<24) | ((U32)buf[L+2]<<16) | ((U32)buf[L+1]<<8) | ((U32)buf[L]<<0)); L += 4; Dbp("\tsteps: %lu\r\n", tmpU32);
            tmpU8 = buf[L]; L += 1;
            Dbp("\t walking: %s\r\n", (tmpU8 & 0x01)?  "yes" : "no");
            Dbp("\t running: %s\r\n", (tmpU8 & 0x02)?  "yes" : "no");
            Dbp("\t biking: %s\r\n",  (tmpU8 & 0x04)?  "yes" : "no");
            Dbp("\t driving: %s\r\n", (tmpU8 & 0x08)?  "yes" : "no");
        }
        if ((ctl & 0x0200) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tas_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0400) != 0)
        {
            tmpU16 = (U16)(((U16)buf[L+1]<<8) | ((U16)buf[L]<<0)); L += 2; Dbp("\tadc: %umv\r\n", tmpU16);
        }
        if ((ctl & 0x0800) != 0)
        {
            tmpU8 = buf[L]; L += 1;
            Dbp("\t GPIO1  M:%X, N:%X\r\n", (tmpU8>>4)&0x0f, (tmpU8)&0x0f);
        }
        isNewData = 1;
        break;
    case 0x12:
        Dbp("\t set parameters success\r\n");
        break;
    case 0x13:
        Dbp("\t clear INS position success\r\n");
        break;
    case 0x14:
        Dbp("\t Restore calibration parameters from factory mode success\r\n");
        break;
    case 0x15:
        Dbp("\t Save calibration parameters to factory mode success\r\n");
        break;
    case 0x16:
        Dbp("\t clear steps success\r\n");
        break;
    case 0x17:
        if (buf[1] == 255)
        {
            Dbp("\t calibration success, please wait 10 seconds\r\n");
        }
        else if (buf[1] == 254)
        {
            Dbp("\t calibration fail, gyro error\r\n");
        }
        else if (buf[1] == 253)
        {
            Dbp("\t calibration fail, accelerometer error\r\n");
        }
        else if (buf[1] == 252)
        {
            Dbp("\t calibration fail, compass error\r\n");
        }
        else if (buf[1] == 251)
        {
            Dbp("\t calibration fail, Hasn't started\r\n");
        }
        else if (buf[1] != 0)
        {
            Dbp("\t calibration, Points collected is %u\r\n", buf[1]);
        }
        else
        {
            Dbp("\t calibration is running\r\n");
        }
        break;
    case 0x18:
        Dbp("\t auto report off\r\n");
        break;
    case 0x19:
        Dbp("\t auto report on\r\n");
        break;
    case 0x20:
        Dbp("\t set PCB direction success\r\n");
        break;
    case 0x21:
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[1], 9);
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[10], 9);
        break;
    case 0x22:
        Dbp("\t set BLE name success\r\n");
        break;
    case 0x23:
        Dbp("\t get BLE name: %s\r\n", &buf[1]);
        break;
    case 0x24:
        Dbp("\t set PowerDownVoltage and charge parameters success\r\n");
        break;
    case 0x25:
        Dbp("\t PowerDownVoltageFlag: %u\r\n", buf[1]);
        Dbp("\t charge_full_mV: %u\r\n", buf[2]);
        Dbp("\t charge_full_mA: %u ma\r\n", buf[3]);
        Dbp("\t charge_mA: %u ma\r\n", buf[4]);
        break;
    case 0x27:
        Dbp("\t set gpio success\r\n");
        break;
    case 0x28:
        Dbp("\t set AngleZ success\r\n");
        break;
    case 0x2A:
        Dbp("\t will reset\r\n");
        break;
    case 0x2B:
        Dbp("\t will power off\r\n");
        break;
    case 0x2C:
        Dbp("\t set idleToPowerOffTime success\r\n");
        break;
    case 0x2D:
        Dbp("\t idleToPowerOffTime:%u minutes\r\n", buf[1]*10);
        break;
    case 0x2E:
        Dbp("\t set FlagForDisableBleSetNameAndCahrge success\r\n");
        break;
    case 0x2F:
        Dbp("\t FlagForDisableBleSetNameAndCahrge:%u\r\n", buf[1]);
        break;
    case 0x30:
        Dbp("\t set address success\r\n");
        break;
    case 0x31:
        Dbp("\t address:%u\r\n", buf[1]);
        break;
    case 0x33:
        Dbp("\t set accelRange and gyroRange success\r\n");
        break;
    case 0x34:
        Dbp("\t accelRange:%u gyroRange:%u\r\n", buf[1], buf[2]);
        break;
    case 0x35:
        Dbp("\t set GyroAutoVal success\r\n");
        break;
    case 0x36:
        Dbp("\t GyroAutoVal:%u\r\n", buf[1]);
        break;
    case 0x37:
        Dbp("\t set EcoTime success\r\n");
        break;
    case 0x38:
        Dbp("\t EcoTime:%u\r\n", buf[1]);
        break;
    case 0x40:
        Dbp("\t set WorkMode success\r\n");
        break;
    case 0x41:
        Dbp("\t WorkMode:%u\r\n", buf[1]);
        break;		
    case 0x42:
        Dbp("\t set Height success\r\n");
        break;
    case 0x43:
        Dbp("\t set HeightAutoFlag success\r\n");
        break;
    case 0x44:
        Dbp("\t HeightAutoFlag:%u\r\n", buf[1]);
        break;
    case 0x47:
        Dbp("\t set BaudRate success\r\n");
        break;
    case 0x48:
        Dbp("\t BaudRate:%u\r\n", buf[1]);
        break;
    case 0x50:
        Dbp_U8_buf("DTU: ", "\r\n",
           "%02X ",
           &buf[1], DLen-1);
        break;
    case 0x51:
        Dbp("\t set Cycle success\r\n");
        break;

    default:
        break;
    }
}

static void Cmd_RxUnpack_1(U8 *buf, U8 DLen)
{
    U16 ctl;
    U8 L;
    U8 tmpU8;
    U16 tmpU16;
    U32 tmpU32;
    F32 tmpX, tmpY, tmpZ, tmpAbs;

    switch (buf[0])
    {
    case 0x02:
        Dbp("\t sensor off success\r\n");
        break;
    case 0x03:
        Dbp("\t sensor on success\r\n");
        break;
    case 0x32:
        Dbp("\t compass calibrate begin\r\n");
        break;
    case 0x04:
        Dbp("\t compass calibrate end\r\n");
        break;
    case 0x05:
        Dbp("\t z-axes to zero success\r\n");
        break;
    case 0x06:
        Dbp("\t WorldXYZ-axes to zero success\r\n");
        break;
    case 0x07:
        Dbp("\t acceleration calibration, Hold still for 9 seconds\r\n");
        break;
    case 0x08:
        Dbp("\t axesZ WorldXYZ-axes to zero success\r\n");
        break;
    case 0x10:
        Dbp("\t still limit: %u\r\n", buf[1]);
        Dbp("\t still to zero: %u\r\n", buf[2]);
        Dbp("\t move to zero: %u\r\n", buf[3]);
        Dbp("\t compass: %s\r\n", ((buf[4]>>0) & 0x01)? "on":"off" );
        Dbp("\t barometer filter: %u\r\n", (buf[4]>>1) & 0x03);
        Dbp("\t IMU: %s\r\n", ((buf[4]>>3) & 0x01)? "on":"off" );
        Dbp("\t auto report: %s\r\n", ((buf[4]>>4) & 0x01)? "on":"off" );
        Dbp("\t FPS: %u\r\n", buf[5]);
        Dbp("\t gyro filter: %u\r\n", buf[6]);
        Dbp("\t acc filter: %u\r\n", buf[7]);
        Dbp("\t compass filter: %u\r\n", buf[8]);
        Dbp("\t subscribe tag: 0x%04X\r\n", (U16)(((U16)buf[10]<<8) | buf[9]));
        Dbp("\t charged state: %u\r\n", buf[11]);
        Dbp("\t battery level: %u%%\r\n", buf[12]);
        Batt1Pct = buf[12];
        Dbp("\t battery voltage: %u mv\r\n", (U16)(((U16)buf[14]<<8) | buf[13]));
        Dbp("\t Mac: %02X:%02X:%02X:%02X:%02X:%02X\r\n", buf[15],buf[16],buf[17],buf[18],buf[19],buf[20]);
        Dbp("\t version: %s\r\n", &buf[21]);
        Dbp("\t product model: %s\r\n", &buf[27]);
        break;
    case 0x11:
        ctl = ((U16)buf[2] << 8) | buf[1];
        Dbp("\t subscribe tag: 0x%04X\r\n", ctl);
        Dbp("\t ms: %lu\r\n", (U32)(((U32)buf[6]<<24) | ((U32)buf[5]<<16) | ((U32)buf[4]<<8) | ((U32)buf[3]<<0)));

        L =7;
        if ((ctl & 0x0001) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\ta_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0002) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tA_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0004) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tG_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
            VelX1 = tmpX; 
            VelY1 = tmpY; 
            VelZ1 = tmpZ; 
        }
        if ((ctl & 0x0008) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tC_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0010) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleTemperature; L += 2; Dbp("\ttemperature: %ld\r\n", (S32)(tmpX*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpY = (S32)tmpU32 * scaleAirPressure; L += 3; Dbp("\tairPressure: %ld\r\n", (S32)(tmpY*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpZ = (S32)tmpU32 * scaleHeight; L += 3; Dbp("\theight: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0020) != 0)
        {
            tmpAbs = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tw: %ld\r\n", (S32)(tmpAbs*1000.0f));// w
            tmpX =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tx: %ld\r\n", (S32)(tmpX*1000.0f)); // x
            tmpY =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\ty: %ld\r\n", (S32)(tmpY*1000.0f)); // y
            tmpZ =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tz: %ld\r\n", (S32)(tmpZ*1000.0f)); // z
        }
        if ((ctl & 0x0040) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            AngleX1 = tmpX;  
            AngleY1 = tmpY;
            AngleZ1 = tmpZ;
        }
        if ((ctl & 0x0080) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetZ: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0100) != 0)
        {
            tmpU32 = (U32)(((U32)buf[L+3]<<24) | ((U32)buf[L+2]<<16) | ((U32)buf[L+1]<<8) | ((U32)buf[L]<<0)); L += 4; Dbp("\tsteps: %lu\r\n", tmpU32);
            tmpU8 = buf[L]; L += 1;
            Dbp("\t walking: %s\r\n", (tmpU8 & 0x01)?  "yes" : "no");
            Dbp("\t running: %s\r\n", (tmpU8 & 0x02)?  "yes" : "no");
            Dbp("\t biking: %s\r\n",  (tmpU8 & 0x04)?  "yes" : "no");
            Dbp("\t driving: %s\r\n", (tmpU8 & 0x08)?  "yes" : "no");
        }
        if ((ctl & 0x0200) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tas_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0400) != 0)
        {
            tmpU16 = (U16)(((U16)buf[L+1]<<8) | ((U16)buf[L]<<0)); L += 2; Dbp("\tadc: %umv\r\n", tmpU16);
        }
        if ((ctl & 0x0800) != 0)
        {
            tmpU8 = buf[L]; L += 1;
            Dbp("\t GPIO1  M:%X, N:%X\r\n", (tmpU8>>4)&0x0f, (tmpU8)&0x0f);
        }
        isNewData = 1;
        break;
    case 0x12:
        Dbp("\t set parameters success\r\n");
        break;
    case 0x13:
        Dbp("\t clear INS position success\r\n");
        break;
    case 0x14:
        Dbp("\t Restore calibration parameters from factory mode success\r\n");
        break;
    case 0x15:
        Dbp("\t Save calibration parameters to factory mode success\r\n");
        break;
    case 0x16:
        Dbp("\t clear steps success\r\n");
        break;
    case 0x17:
        if (buf[1] == 255)
        {
            Dbp("\t calibration success, please wait 10 seconds\r\n");
        }
        else if (buf[1] == 254)
        {
            Dbp("\t calibration fail, gyro error\r\n");
        }
        else if (buf[1] == 253)
        {
            Dbp("\t calibration fail, accelerometer error\r\n");
        }
        else if (buf[1] == 252)
        {
            Dbp("\t calibration fail, compass error\r\n");
        }
        else if (buf[1] == 251)
        {
            Dbp("\t calibration fail, Hasn't started\r\n");
        }
        else if (buf[1] != 0)
        {
            Dbp("\t calibration, Points collected is %u\r\n", buf[1]);
        }
        else
        {
            Dbp("\t calibration is running\r\n");
        }
        break;
    case 0x18:
        Dbp("\t auto report off\r\n");
        break;
    case 0x19:
        Dbp("\t auto report on\r\n");
        break;
    case 0x20:
        Dbp("\t set PCB direction success\r\n");
        break;
    case 0x21:
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[1], 9);
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[10], 9);
        break;
    case 0x22:
        Dbp("\t set BLE name success\r\n");
        break;
    case 0x23:
        Dbp("\t get BLE name: %s\r\n", &buf[1]);
        break;
    case 0x24:
        Dbp("\t set PowerDownVoltage and charge parameters success\r\n");
        break;
    case 0x25:
        Dbp("\t PowerDownVoltageFlag: %u\r\n", buf[1]);
        Dbp("\t charge_full_mV: %u\r\n", buf[2]);
        Dbp("\t charge_full_mA: %u ma\r\n", buf[3]);
        Dbp("\t charge_mA: %u ma\r\n", buf[4]);
        break;
    case 0x27:
        Dbp("\t set gpio success\r\n");
        break;
    case 0x28:
        Dbp("\t set AngleZ success\r\n");
        break;
    case 0x2A:
        Dbp("\t will reset\r\n");
        break;
    case 0x2B:
        Dbp("\t will power off\r\n");
        break;
    case 0x2C:
        Dbp("\t set idleToPowerOffTime success\r\n");
        break;
    case 0x2D:
        Dbp("\t idleToPowerOffTime:%u minutes\r\n", buf[1]*10);
        break;
    case 0x2E:
        Dbp("\t set FlagForDisableBleSetNameAndCahrge success\r\n");
        break;
    case 0x2F:
        Dbp("\t FlagForDisableBleSetNameAndCahrge:%u\r\n", buf[1]);
        break;
    case 0x30:
        Dbp("\t set address success\r\n");
        break;
    case 0x31:
        Dbp("\t address:%u\r\n", buf[1]);
        break;
    case 0x33:
        Dbp("\t set accelRange and gyroRange success\r\n");
        break;
    case 0x34:
        Dbp("\t accelRange:%u gyroRange:%u\r\n", buf[1], buf[2]);
        break;
    case 0x35:
        Dbp("\t set GyroAutoVal success\r\n");
        break;
    case 0x36:
        Dbp("\t GyroAutoVal:%u\r\n", buf[1]);
        break;
    case 0x37:
        Dbp("\t set EcoTime success\r\n");
        break;
    case 0x38:
        Dbp("\t EcoTime:%u\r\n", buf[1]);
        break;
    case 0x40:
        Dbp("\t set WorkMode success\r\n");
        break;
    case 0x41:
        Dbp("\t WorkMode:%u\r\n", buf[1]);
        break;		
    case 0x42:
        Dbp("\t set Height success\r\n");
        break;
    case 0x43:
        Dbp("\t set HeightAutoFlag success\r\n");
        break;
    case 0x44:
        Dbp("\t HeightAutoFlag:%u\r\n", buf[1]);
        break;
    case 0x47:
        Dbp("\t set BaudRate success\r\n");
        break;
    case 0x48:
        Dbp("\t BaudRate:%u\r\n", buf[1]);
        break;
    case 0x50:
        Dbp_U8_buf("DTU: ", "\r\n",
           "%02X ",
           &buf[1], DLen-1);
        break;
    case 0x51:
        Dbp("\t set Cycle success\r\n");
        break;

    default:
        break;
    }
}

static void Cmd_RxUnpack_2(U8 *buf, U8 DLen)
{
    U16 ctl;
    U8 L;
    U8 tmpU8;
    U16 tmpU16;
    U32 tmpU32;
    F32 tmpX, tmpY, tmpZ, tmpAbs;

    switch (buf[0])
    {
    case 0x02:
        Dbp("\t sensor off success\r\n");
        break;
    case 0x03:
        Dbp("\t sensor on success\r\n");
        break;
    case 0x32:
        Dbp("\t compass calibrate begin\r\n");
        break;
    case 0x04:
        Dbp("\t compass calibrate end\r\n");
        break;
    case 0x05:
        Dbp("\t z-axes to zero success\r\n");
        break;
    case 0x06:
        Dbp("\t WorldXYZ-axes to zero success\r\n");
        break;
    case 0x07:
        Dbp("\t acceleration calibration, Hold still for 9 seconds\r\n");
        break;
    case 0x08:
        Dbp("\t axesZ WorldXYZ-axes to zero success\r\n");
        break;
    case 0x10:
        Dbp("\t still limit: %u\r\n", buf[1]);
        Dbp("\t still to zero: %u\r\n", buf[2]);
        Dbp("\t move to zero: %u\r\n", buf[3]);
        Dbp("\t compass: %s\r\n", ((buf[4]>>0) & 0x01)? "on":"off" );
        Dbp("\t barometer filter: %u\r\n", (buf[4]>>1) & 0x03);
        Dbp("\t IMU: %s\r\n", ((buf[4]>>3) & 0x01)? "on":"off" );
        Dbp("\t auto report: %s\r\n", ((buf[4]>>4) & 0x01)? "on":"off" );
        Dbp("\t FPS: %u\r\n", buf[5]);
        Dbp("\t gyro filter: %u\r\n", buf[6]);
        Dbp("\t acc filter: %u\r\n", buf[7]);
        Dbp("\t compass filter: %u\r\n", buf[8]);
        Dbp("\t subscribe tag: 0x%04X\r\n", (U16)(((U16)buf[10]<<8) | buf[9]));
        Dbp("\t charged state: %u\r\n", buf[11]);
        Dbp("\t battery level: %u%%\r\n", buf[12]);
        Batt2Pct = buf[12];
        Dbp("\t battery voltage: %u mv\r\n", (U16)(((U16)buf[14]<<8) | buf[13]));
        Dbp("\t Mac: %02X:%02X:%02X:%02X:%02X:%02X\r\n", buf[15],buf[16],buf[17],buf[18],buf[19],buf[20]);
        Dbp("\t version: %s\r\n", &buf[21]);
        Dbp("\t product model: %s\r\n", &buf[27]);
        break;
    case 0x11:
        ctl = ((U16)buf[2] << 8) | buf[1];
        Dbp("\t subscribe tag: 0x%04X\r\n", ctl);
        Dbp("\t ms: %lu\r\n", (U32)(((U32)buf[6]<<24) | ((U32)buf[5]<<16) | ((U32)buf[4]<<8) | ((U32)buf[3]<<0)));

        L =7;
        if ((ctl & 0x0001) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\ta_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0002) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tA_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0004) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tG_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
            VelX2 = tmpX; 
            VelY2 = tmpY; 
            VelZ2 = tmpZ; 
        }
        if ((ctl & 0x0008) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tC_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0010) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleTemperature; L += 2; Dbp("\ttemperature: %ld\r\n", (S32)(tmpX*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpY = (S32)tmpU32 * scaleAirPressure; L += 3; Dbp("\tairPressure: %ld\r\n", (S32)(tmpY*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpZ = (S32)tmpU32 * scaleHeight; L += 3; Dbp("\theight: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0020) != 0)
        {
            tmpAbs = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tw: %ld\r\n", (S32)(tmpAbs*1000.0f));// w
            tmpX =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tx: %ld\r\n", (S32)(tmpX*1000.0f)); // x
            tmpY =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\ty: %ld\r\n", (S32)(tmpY*1000.0f)); // y
            tmpZ =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tz: %ld\r\n", (S32)(tmpZ*1000.0f)); // z
        }
        if ((ctl & 0x0040) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            AngleX2 = tmpX;  
            AngleY2 = tmpY;
            AngleZ2 = tmpZ;
        }
        if ((ctl & 0x0080) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetZ: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0100) != 0)
        {
            tmpU32 = (U32)(((U32)buf[L+3]<<24) | ((U32)buf[L+2]<<16) | ((U32)buf[L+1]<<8) | ((U32)buf[L]<<0)); L += 4; Dbp("\tsteps: %lu\r\n", tmpU32);
            tmpU8 = buf[L]; L += 1;
            Dbp("\t walking: %s\r\n", (tmpU8 & 0x01)?  "yes" : "no");
            Dbp("\t running: %s\r\n", (tmpU8 & 0x02)?  "yes" : "no");
            Dbp("\t biking: %s\r\n",  (tmpU8 & 0x04)?  "yes" : "no");
            Dbp("\t driving: %s\r\n", (tmpU8 & 0x08)?  "yes" : "no");
        }
        if ((ctl & 0x0200) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tas_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0400) != 0)
        {
            tmpU16 = (U16)(((U16)buf[L+1]<<8) | ((U16)buf[L]<<0)); L += 2; Dbp("\tadc: %umv\r\n", tmpU16);
        }
        if ((ctl & 0x0800) != 0)
        {
            tmpU8 = buf[L]; L += 1;
            Dbp("\t GPIO1  M:%X, N:%X\r\n", (tmpU8>>4)&0x0f, (tmpU8)&0x0f);
        }
        isNewData = 1;
        break;
    case 0x12:
        Dbp("\t set parameters success\r\n");
        break;
    case 0x13:
        Dbp("\t clear INS position success\r\n");
        break;
    case 0x14:
        Dbp("\t Restore calibration parameters from factory mode success\r\n");
        break;
    case 0x15:
        Dbp("\t Save calibration parameters to factory mode success\r\n");
        break;
    case 0x16:
        Dbp("\t clear steps success\r\n");
        break;
    case 0x17:
        if (buf[1] == 255)
        {
            Dbp("\t calibration success, please wait 10 seconds\r\n");
        }
        else if (buf[1] == 254)
        {
            Dbp("\t calibration fail, gyro error\r\n");
        }
        else if (buf[1] == 253)
        {
            Dbp("\t calibration fail, accelerometer error\r\n");
        }
        else if (buf[1] == 252)
        {
            Dbp("\t calibration fail, compass error\r\n");
        }
        else if (buf[1] == 251)
        {
            Dbp("\t calibration fail, Hasn't started\r\n");
        }
        else if (buf[1] != 0)
        {
            Dbp("\t calibration, Points collected is %u\r\n", buf[1]);
        }
        else
        {
            Dbp("\t calibration is running\r\n");
        }
        break;
    case 0x18:
        Dbp("\t auto report off\r\n");
        break;
    case 0x19:
        Dbp("\t auto report on\r\n");
        break;
    case 0x20:
        Dbp("\t set PCB direction success\r\n");
        break;
    case 0x21:
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[1], 9);
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[10], 9);
        break;
    case 0x22:
        Dbp("\t set BLE name success\r\n");
        break;
    case 0x23:
        Dbp("\t get BLE name: %s\r\n", &buf[1]);
        break;
    case 0x24:
        Dbp("\t set PowerDownVoltage and charge parameters success\r\n");
        break;
    case 0x25:
        Dbp("\t PowerDownVoltageFlag: %u\r\n", buf[1]);
        Dbp("\t charge_full_mV: %u\r\n", buf[2]);
        Dbp("\t charge_full_mA: %u ma\r\n", buf[3]);
        Dbp("\t charge_mA: %u ma\r\n", buf[4]);
        break;
    case 0x27:
        Dbp("\t set gpio success\r\n");
        break;
    case 0x28:
        Dbp("\t set AngleZ success\r\n");
        break;
    case 0x2A:
        Dbp("\t will reset\r\n");
        break;
    case 0x2B:
        Dbp("\t will power off\r\n");
        break;
    case 0x2C:
        Dbp("\t set idleToPowerOffTime success\r\n");
        break;
    case 0x2D:
        Dbp("\t idleToPowerOffTime:%u minutes\r\n", buf[1]*10);
        break;
    case 0x2E:
        Dbp("\t set FlagForDisableBleSetNameAndCahrge success\r\n");
        break;
    case 0x2F:
        Dbp("\t FlagForDisableBleSetNameAndCahrge:%u\r\n", buf[1]);
        break;
    case 0x30:
        Dbp("\t set address success\r\n");
        break;
    case 0x31:
        Dbp("\t address:%u\r\n", buf[1]);
        break;
    case 0x33:
        Dbp("\t set accelRange and gyroRange success\r\n");
        break;
    case 0x34:
        Dbp("\t accelRange:%u gyroRange:%u\r\n", buf[1], buf[2]);
        break;
    case 0x35:
        Dbp("\t set GyroAutoVal success\r\n");
        break;
    case 0x36:
        Dbp("\t GyroAutoVal:%u\r\n", buf[1]);
        break;
    case 0x37:
        Dbp("\t set EcoTime success\r\n");
        break;
    case 0x38:
        Dbp("\t EcoTime:%u\r\n", buf[1]);
        break;
    case 0x40:
        Dbp("\t set WorkMode success\r\n");
        break;
    case 0x41:
        Dbp("\t WorkMode:%u\r\n", buf[1]);
        break;		
    case 0x42:
        Dbp("\t set Height success\r\n");
        break;
    case 0x43:
        Dbp("\t set HeightAutoFlag success\r\n");
        break;
    case 0x44:
        Dbp("\t HeightAutoFlag:%u\r\n", buf[1]);
        break;
    case 0x47:
        Dbp("\t set BaudRate success\r\n");
        break;
    case 0x48:
        Dbp("\t BaudRate:%u\r\n", buf[1]);
        break;
    case 0x50:
        Dbp_U8_buf("DTU: ", "\r\n",
           "%02X ",
           &buf[1], DLen-1);
        break;
    case 0x51:
        Dbp("\t set Cycle success\r\n");
        break;

    default:
        break;
    }
}

static void Cmd_RxUnpack_3(U8 *buf, U8 DLen)
{
    U16 ctl;
    U8 L;
    U8 tmpU8;
    U16 tmpU16;
    U32 tmpU32;
    F32 tmpX, tmpY, tmpZ, tmpAbs;

    switch (buf[0])
    {
    case 0x02:
        Dbp("\t sensor off success\r\n");
        break;
    case 0x03:
        Dbp("\t sensor on success\r\n");
        break;
    case 0x32:
        Dbp("\t compass calibrate begin\r\n");
        break;
    case 0x04:
        Dbp("\t compass calibrate end\r\n");
        break;
    case 0x05:
        Dbp("\t z-axes to zero success\r\n");
        break;
    case 0x06:
        Dbp("\t WorldXYZ-axes to zero success\r\n");
        break;
    case 0x07:
        Dbp("\t acceleration calibration, Hold still for 9 seconds\r\n");
        break;
    case 0x08:
        Dbp("\t axesZ WorldXYZ-axes to zero success\r\n");
        break;
    case 0x10:
        Dbp("\t still limit: %u\r\n", buf[1]);
        Dbp("\t still to zero: %u\r\n", buf[2]);
        Dbp("\t move to zero: %u\r\n", buf[3]);
        Dbp("\t compass: %s\r\n", ((buf[4]>>0) & 0x01)? "on":"off" );
        Dbp("\t barometer filter: %u\r\n", (buf[4]>>1) & 0x03);
        Dbp("\t IMU: %s\r\n", ((buf[4]>>3) & 0x01)? "on":"off" );
        Dbp("\t auto report: %s\r\n", ((buf[4]>>4) & 0x01)? "on":"off" );
        Dbp("\t FPS: %u\r\n", buf[5]);
        Dbp("\t gyro filter: %u\r\n", buf[6]);
        Dbp("\t acc filter: %u\r\n", buf[7]);
        Dbp("\t compass filter: %u\r\n", buf[8]);
        Dbp("\t subscribe tag: 0x%04X\r\n", (U16)(((U16)buf[10]<<8) | buf[9]));
        Dbp("\t charged state: %u\r\n", buf[11]);
        Dbp("\t battery level: %u%%\r\n", buf[12]);
        Batt3Pct = buf[12];
        Dbp("\t battery voltage: %u mv\r\n", (U16)(((U16)buf[14]<<8) | buf[13]));
        Dbp("\t Mac: %02X:%02X:%02X:%02X:%02X:%02X\r\n", buf[15],buf[16],buf[17],buf[18],buf[19],buf[20]);
        Dbp("\t version: %s\r\n", &buf[21]);
        Dbp("\t product model: %s\r\n", &buf[27]);
        break;
    case 0x11:
        ctl = ((U16)buf[2] << 8) | buf[1];
        Dbp("\t subscribe tag: 0x%04X\r\n", ctl);
        Dbp("\t ms: %lu\r\n", (U32)(((U32)buf[6]<<24) | ((U32)buf[5]<<16) | ((U32)buf[4]<<8) | ((U32)buf[3]<<0)));

        L =7;
        if ((ctl & 0x0001) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\ta_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0002) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tA_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0004) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tG_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
            VelX3 = tmpX; 
            VelY3 = tmpY; 
            VelZ3 = tmpZ; 
        }
        if ((ctl & 0x0008) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tC_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0010) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleTemperature; L += 2; Dbp("\ttemperature: %ld\r\n", (S32)(tmpX*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpY = (S32)tmpU32 * scaleAirPressure; L += 3; Dbp("\tairPressure: %ld\r\n", (S32)(tmpY*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpZ = (S32)tmpU32 * scaleHeight; L += 3; Dbp("\theight: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0020) != 0)
        {
            tmpAbs = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tw: %ld\r\n", (S32)(tmpAbs*1000.0f));// w
            tmpX =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tx: %ld\r\n", (S32)(tmpX*1000.0f)); // x
            tmpY =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\ty: %ld\r\n", (S32)(tmpY*1000.0f)); // y
            tmpZ =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tz: %ld\r\n", (S32)(tmpZ*1000.0f)); // z
        }
        if ((ctl & 0x0040) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            AngleX3 = tmpX;  
            AngleY3 = tmpY;
            AngleZ3 = tmpZ;
        }
        if ((ctl & 0x0080) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetZ: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0100) != 0)
        {
            tmpU32 = (U32)(((U32)buf[L+3]<<24) | ((U32)buf[L+2]<<16) | ((U32)buf[L+1]<<8) | ((U32)buf[L]<<0)); L += 4; Dbp("\tsteps: %lu\r\n", tmpU32);
            tmpU8 = buf[L]; L += 1;
            Dbp("\t walking: %s\r\n", (tmpU8 & 0x01)?  "yes" : "no");
            Dbp("\t running: %s\r\n", (tmpU8 & 0x02)?  "yes" : "no");
            Dbp("\t biking: %s\r\n",  (tmpU8 & 0x04)?  "yes" : "no");
            Dbp("\t driving: %s\r\n", (tmpU8 & 0x08)?  "yes" : "no");
        }
        if ((ctl & 0x0200) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tas_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0400) != 0)
        {
            tmpU16 = (U16)(((U16)buf[L+1]<<8) | ((U16)buf[L]<<0)); L += 2; Dbp("\tadc: %umv\r\n", tmpU16);
        }
        if ((ctl & 0x0800) != 0)
        {
            tmpU8 = buf[L]; L += 1;
            Dbp("\t GPIO1  M:%X, N:%X\r\n", (tmpU8>>4)&0x0f, (tmpU8)&0x0f);
        }
        isNewData = 1;
        break;
    case 0x12:
        Dbp("\t set parameters success\r\n");
        break;
    case 0x13:
        Dbp("\t clear INS position success\r\n");
        break;
    case 0x14:
        Dbp("\t Restore calibration parameters from factory mode success\r\n");
        break;
    case 0x15:
        Dbp("\t Save calibration parameters to factory mode success\r\n");
        break;
    case 0x16:
        Dbp("\t clear steps success\r\n");
        break;
    case 0x17:
        if (buf[1] == 255)
        {
            Dbp("\t calibration success, please wait 10 seconds\r\n");
        }
        else if (buf[1] == 254)
        {
            Dbp("\t calibration fail, gyro error\r\n");
        }
        else if (buf[1] == 253)
        {
            Dbp("\t calibration fail, accelerometer error\r\n");
        }
        else if (buf[1] == 252)
        {
            Dbp("\t calibration fail, compass error\r\n");
        }
        else if (buf[1] == 251)
        {
            Dbp("\t calibration fail, Hasn't started\r\n");
        }
        else if (buf[1] != 0)
        {
            Dbp("\t calibration, Points collected is %u\r\n", buf[1]);
        }
        else
        {
            Dbp("\t calibration is running\r\n");
        }
        break;
    case 0x18:
        Dbp("\t auto report off\r\n");
        break;
    case 0x19:
        Dbp("\t auto report on\r\n");
        break;
    case 0x20:
        Dbp("\t set PCB direction success\r\n");
        break;
    case 0x21:
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[1], 9);
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[10], 9);
        break;
    case 0x22:
        Dbp("\t set BLE name success\r\n");
        break;
    case 0x23:
        Dbp("\t get BLE name: %s\r\n", &buf[1]);
        break;
    case 0x24:
        Dbp("\t set PowerDownVoltage and charge parameters success\r\n");
        break;
    case 0x25:
        Dbp("\t PowerDownVoltageFlag: %u\r\n", buf[1]);
        Dbp("\t charge_full_mV: %u\r\n", buf[2]);
        Dbp("\t charge_full_mA: %u ma\r\n", buf[3]);
        Dbp("\t charge_mA: %u ma\r\n", buf[4]);
        break;
    case 0x27:
        Dbp("\t set gpio success\r\n");
        break;
    case 0x28:
        Dbp("\t set AngleZ success\r\n");
        break;
    case 0x2A:
        Dbp("\t will reset\r\n");
        break;
    case 0x2B:
        Dbp("\t will power off\r\n");
        break;
    case 0x2C:
        Dbp("\t set idleToPowerOffTime success\r\n");
        break;
    case 0x2D:
        Dbp("\t idleToPowerOffTime:%u minutes\r\n", buf[1]*10);
        break;
    case 0x2E:
        Dbp("\t set FlagForDisableBleSetNameAndCahrge success\r\n");
        break;
    case 0x2F:
        Dbp("\t FlagForDisableBleSetNameAndCahrge:%u\r\n", buf[1]);
        break;
    case 0x30:
        Dbp("\t set address success\r\n");
        break;
    case 0x31:
        Dbp("\t address:%u\r\n", buf[1]);
        break;
    case 0x33:
        Dbp("\t set accelRange and gyroRange success\r\n");
        break;
    case 0x34:
        Dbp("\t accelRange:%u gyroRange:%u\r\n", buf[1], buf[2]);
        break;
    case 0x35:
        Dbp("\t set GyroAutoVal success\r\n");
        break;
    case 0x36:
        Dbp("\t GyroAutoVal:%u\r\n", buf[1]);
        break;
    case 0x37:
        Dbp("\t set EcoTime success\r\n");
        break;
    case 0x38:
        Dbp("\t EcoTime:%u\r\n", buf[1]);
        break;
    case 0x40:
        Dbp("\t set WorkMode success\r\n");
        break;
    case 0x41:
        Dbp("\t WorkMode:%u\r\n", buf[1]);
        break;		
    case 0x42:
        Dbp("\t set Height success\r\n");
        break;
    case 0x43:
        Dbp("\t set HeightAutoFlag success\r\n");
        break;
    case 0x44:
        Dbp("\t HeightAutoFlag:%u\r\n", buf[1]);
        break;
    case 0x47:
        Dbp("\t set BaudRate success\r\n");
        break;
    case 0x48:
        Dbp("\t BaudRate:%u\r\n", buf[1]);
        break;
    case 0x50:
        Dbp_U8_buf("DTU: ", "\r\n",
           "%02X ",
           &buf[1], DLen-1);
        break;
    case 0x51:
        Dbp("\t set Cycle success\r\n");
        break;

    default:
        break;
    }
}

static void Cmd_RxUnpack_4(U8 *buf, U8 DLen)
{
    U16 ctl;
    U8 L;
    U8 tmpU8;
    U16 tmpU16;
    U32 tmpU32;
    F32 tmpX, tmpY, tmpZ, tmpAbs;

    switch (buf[0])
    {
    case 0x02:
        Dbp("\t sensor off success\r\n");
        break;
    case 0x03:
        Dbp("\t sensor on success\r\n");
        break;
    case 0x32:
        Dbp("\t compass calibrate begin\r\n");
        break;
    case 0x04:
        Dbp("\t compass calibrate end\r\n");
        break;
    case 0x05:
        Dbp("\t z-axes to zero success\r\n");
        break;
    case 0x06:
        Dbp("\t WorldXYZ-axes to zero success\r\n");
        break;
    case 0x07:
        Dbp("\t acceleration calibration, Hold still for 9 seconds\r\n");
        break;
    case 0x08:
        Dbp("\t axesZ WorldXYZ-axes to zero success\r\n");
        break;
    case 0x10:
        Dbp("\t still limit: %u\r\n", buf[1]);
        Dbp("\t still to zero: %u\r\n", buf[2]);
        Dbp("\t move to zero: %u\r\n", buf[3]);
        Dbp("\t compass: %s\r\n", ((buf[4]>>0) & 0x01)? "on":"off" );
        Dbp("\t barometer filter: %u\r\n", (buf[4]>>1) & 0x03);
        Dbp("\t IMU: %s\r\n", ((buf[4]>>3) & 0x01)? "on":"off" );
        Dbp("\t auto report: %s\r\n", ((buf[4]>>4) & 0x01)? "on":"off" );
        Dbp("\t FPS: %u\r\n", buf[5]);
        Dbp("\t gyro filter: %u\r\n", buf[6]);
        Dbp("\t acc filter: %u\r\n", buf[7]);
        Dbp("\t compass filter: %u\r\n", buf[8]);
        Dbp("\t subscribe tag: 0x%04X\r\n", (U16)(((U16)buf[10]<<8) | buf[9]));
        Dbp("\t charged state: %u\r\n", buf[11]);
        Dbp("\t battery level: %u%%\r\n", buf[12]);
        Batt4Pct = buf[12];
        Dbp("\t battery voltage: %u mv\r\n", (U16)(((U16)buf[14]<<8) | buf[13]));
        Dbp("\t Mac: %02X:%02X:%02X:%02X:%02X:%02X\r\n", buf[15],buf[16],buf[17],buf[18],buf[19],buf[20]);
        Dbp("\t version: %s\r\n", &buf[21]);
        Dbp("\t product model: %s\r\n", &buf[27]);
        break;
    case 0x11:
        ctl = ((U16)buf[2] << 8) | buf[1];
        Dbp("\t subscribe tag: 0x%04X\r\n", ctl);
        Dbp("\t ms: %lu\r\n", (U32)(((U32)buf[6]<<24) | ((U32)buf[5]<<16) | ((U32)buf[4]<<8) | ((U32)buf[3]<<0)));

        L =7;
        if ((ctl & 0x0001) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\taZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\ta_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0002) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tAZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tA_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0004) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngleSpeed; L += 2; Dbp("\tGZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tG_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
            VelX4 = tmpX; 
            VelY4 = tmpY; 
            VelZ4 = tmpZ; 
        }
        if ((ctl & 0x0008) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleMag; L += 2; Dbp("\tCZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tC_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0010) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleTemperature; L += 2; Dbp("\ttemperature: %ld\r\n", (S32)(tmpX*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpY = (S32)tmpU32 * scaleAirPressure; L += 3; Dbp("\tairPressure: %ld\r\n", (S32)(tmpY*1000.0f));

            tmpU32 = (U32)(((U32)buf[L+2] << 16) | ((U32)buf[L+1] << 8) | (U32)buf[L]);
            tmpU32 = ((tmpU32 & 0x800000) == 0x800000)? (tmpU32 | 0xff000000) : tmpU32;
            tmpZ = (S32)tmpU32 * scaleHeight; L += 3; Dbp("\theight: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0020) != 0)
        {
            tmpAbs = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tw: %ld\r\n", (S32)(tmpAbs*1000.0f));// w
            tmpX =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tx: %ld\r\n", (S32)(tmpX*1000.0f)); // x
            tmpY =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\ty: %ld\r\n", (S32)(tmpY*1000.0f)); // y
            tmpZ =   (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleQuat; L += 2; Dbp("\tz: %ld\r\n", (S32)(tmpZ*1000.0f)); // z
        }
        if ((ctl & 0x0040) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAngle; L += 2; Dbp("\tangleZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            AngleX4 = tmpX;  
            AngleY4 = tmpY;
            AngleZ4 = tmpZ;
        }
        if ((ctl & 0x0080) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) / 1000.0f; L += 2; Dbp("\toffsetZ: %ld\r\n", (S32)(tmpZ*1000.0f));
        }
        if ((ctl & 0x0100) != 0)
        {
            tmpU32 = (U32)(((U32)buf[L+3]<<24) | ((U32)buf[L+2]<<16) | ((U32)buf[L+1]<<8) | ((U32)buf[L]<<0)); L += 4; Dbp("\tsteps: %lu\r\n", tmpU32);
            tmpU8 = buf[L]; L += 1;
            Dbp("\t walking: %s\r\n", (tmpU8 & 0x01)?  "yes" : "no");
            Dbp("\t running: %s\r\n", (tmpU8 & 0x02)?  "yes" : "no");
            Dbp("\t biking: %s\r\n",  (tmpU8 & 0x04)?  "yes" : "no");
            Dbp("\t driving: %s\r\n", (tmpU8 & 0x08)?  "yes" : "no");
        }
        if ((ctl & 0x0200) != 0)
        {
            tmpX = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasX: %ld\r\n", (S32)(tmpX*1000.0f));
            tmpY = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasY: %ld\r\n", (S32)(tmpY*1000.0f));
            tmpZ = (S16)(((S16)buf[L+1]<<8) | buf[L]) * scaleAccel; L += 2; Dbp("\tasZ: %ld\r\n", (S32)(tmpZ*1000.0f));
            tmpAbs = sqrt(pow2(tmpX) + pow2(tmpY) + pow2(tmpZ)); Dbp("\tas_abs: %ld\r\n", (S32)(tmpAbs*1000.0f));
        }
        if ((ctl & 0x0400) != 0)
        {
            tmpU16 = (U16)(((U16)buf[L+1]<<8) | ((U16)buf[L]<<0)); L += 2; Dbp("\tadc: %umv\r\n", tmpU16);
        }
        if ((ctl & 0x0800) != 0)
        {
            tmpU8 = buf[L]; L += 1;
            Dbp("\t GPIO1  M:%X, N:%X\r\n", (tmpU8>>4)&0x0f, (tmpU8)&0x0f);
        }
        isNewData = 1;
        break;
    case 0x12:
        Dbp("\t set parameters success\r\n");
        break;
    case 0x13:
        Dbp("\t clear INS position success\r\n");
        break;
    case 0x14:
        Dbp("\t Restore calibration parameters from factory mode success\r\n");
        break;
    case 0x15:
        Dbp("\t Save calibration parameters to factory mode success\r\n");
        break;
    case 0x16:
        Dbp("\t clear steps success\r\n");
        break;
    case 0x17:
        if (buf[1] == 255)
        {
            Dbp("\t calibration success, please wait 10 seconds\r\n");
        }
        else if (buf[1] == 254)
        {
            Dbp("\t calibration fail, gyro error\r\n");
        }
        else if (buf[1] == 253)
        {
            Dbp("\t calibration fail, accelerometer error\r\n");
        }
        else if (buf[1] == 252)
        {
            Dbp("\t calibration fail, compass error\r\n");
        }
        else if (buf[1] == 251)
        {
            Dbp("\t calibration fail, Hasn't started\r\n");
        }
        else if (buf[1] != 0)
        {
            Dbp("\t calibration, Points collected is %u\r\n", buf[1]);
        }
        else
        {
            Dbp("\t calibration is running\r\n");
        }
        break;
    case 0x18:
        Dbp("\t auto report off\r\n");
        break;
    case 0x19:
        Dbp("\t auto report on\r\n");
        break;
    case 0x20:
        Dbp("\t set PCB direction success\r\n");
        break;
    case 0x21:
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[1], 9);
        Dbp_U8_buf("\t get PCB direction: 0x[", "]\r\n",
                   "%02x ",
                   &buf[10], 9);
        break;
    case 0x22:
        Dbp("\t set BLE name success\r\n");
        break;
    case 0x23:
        Dbp("\t get BLE name: %s\r\n", &buf[1]);
        break;
    case 0x24:
        Dbp("\t set PowerDownVoltage and charge parameters success\r\n");
        break;
    case 0x25:
        Dbp("\t PowerDownVoltageFlag: %u\r\n", buf[1]);
        Dbp("\t charge_full_mV: %u\r\n", buf[2]);
        Dbp("\t charge_full_mA: %u ma\r\n", buf[3]);
        Dbp("\t charge_mA: %u ma\r\n", buf[4]);
        break;
    case 0x27:
        Dbp("\t set gpio success\r\n");
        break;
    case 0x28:
        Dbp("\t set AngleZ success\r\n");
        break;
    case 0x2A:
        Dbp("\t will reset\r\n");
        break;
    case 0x2B:
        Dbp("\t will power off\r\n");
        break;
    case 0x2C:
        Dbp("\t set idleToPowerOffTime success\r\n");
        break;
    case 0x2D:
        Dbp("\t idleToPowerOffTime:%u minutes\r\n", buf[1]*10);
        break;
    case 0x2E:
        Dbp("\t set FlagForDisableBleSetNameAndCahrge success\r\n");
        break;
    case 0x2F:
        Dbp("\t FlagForDisableBleSetNameAndCahrge:%u\r\n", buf[1]);
        break;
    case 0x30:
        Dbp("\t set address success\r\n");
        break;
    case 0x31:
        Dbp("\t address:%u\r\n", buf[1]);
        break;
    case 0x33:
        Dbp("\t set accelRange and gyroRange success\r\n");
        break;
    case 0x34:
        Dbp("\t accelRange:%u gyroRange:%u\r\n", buf[1], buf[2]);
        break;
    case 0x35:
        Dbp("\t set GyroAutoVal success\r\n");
        break;
    case 0x36:
        Dbp("\t GyroAutoVal:%u\r\n", buf[1]);
        break;
    case 0x37:
        Dbp("\t set EcoTime success\r\n");
        break;
    case 0x38:
        Dbp("\t EcoTime:%u\r\n", buf[1]);
        break;
    case 0x40:
        Dbp("\t set WorkMode success\r\n");
        break;
    case 0x41:
        Dbp("\t WorkMode:%u\r\n", buf[1]);
        break;		
    case 0x42:
        Dbp("\t set Height success\r\n");
        break;
    case 0x43:
        Dbp("\t set HeightAutoFlag success\r\n");
        break;
    case 0x44:
        Dbp("\t HeightAutoFlag:%u\r\n", buf[1]);
        break;
    case 0x47:
        Dbp("\t set BaudRate success\r\n");
        break;
    case 0x48:
        Dbp("\t BaudRate:%u\r\n", buf[1]);
        break;
    case 0x50:
        Dbp_U8_buf("DTU: ", "\r\n",
           "%02X ",
           &buf[1], DLen-1);
        break;
    case 0x51:
        Dbp("\t set Cycle success\r\n");
        break;

    default:
        break;
    }
}

static void Cmd_Write(U8 *pBuf, int Len)
{
    SerialImuLeft.write(pBuf, Len);

    Dbp_U8_buf("tx: ", "\r\n",
               "%02X ",
               pBuf, Len);
}

static void Cmd_Write_Left(U8 *pBuf, int Len)
{
    SerialImuLeft.write(pBuf, Len);

    Dbp_U8_buf("tx: ", "\r\n",
               "%02X ",
               pBuf, Len);
}

static void Cmd_Write_Right(U8 *pBuf, int Len)
{
    SerialImuRight.write(pBuf, Len);

    Dbp_U8_buf("tx: ", "\r\n",
               "%02X ",
               pBuf, Len);
}

static void Cmd_Write_1(U8 *pBuf, int Len)
{
    SerialImuP1.write(pBuf, Len);

    Dbp_U8_buf("tx: ", "\r\n",
               "%02X ",
               pBuf, Len);
}
static void Cmd_Write_2(U8 *pBuf, int Len)
{
    SerialImuP2.write(pBuf, Len);

    Dbp_U8_buf("tx: ", "\r\n",
               "%02X ",
               pBuf, Len);
}
static void Cmd_Write_3(U8 *pBuf, int Len)
{
    SerialImuP3.write(pBuf, Len);

    Dbp_U8_buf("tx: ", "\r\n",
               "%02X ",
               pBuf, Len);
}
static void Cmd_Write_4(U8 *pBuf, int Len)
{
    SerialImuP4.write(pBuf, Len);

    Dbp_U8_buf("tx: ", "\r\n",
               "%02X ",
               pBuf, Len);
}

U8 imu_ctl = 0;
void imu_test(void)
{
    U8 ctl = imu_ctl;
    if (imu_ctl)
    {
        imu_ctl = 0;
    }

    switch (ctl)
    {
    case '1':
        Cmd_02();
        break;
    case '2':
        Cmd_03();
        break;

    case '3':
        Cmd_18();
        break;
    case '4':
        Cmd_19();
        break;

    case '5':
        Cmd_11();
        break;

    case '6':
        Cmd_10();
        break;
    case '7':
        
        Cmd_12(5, 255, 0,  1, 3, 2, 2, 4, 9, 0xFFFF);
        break;
    case '8':
        Cmd_12(8,   6, 5,  0, 1,30, 1, 2, 7, 0x0002);
        break;

    case '9':
        Cmd_13();
        break;
    case 'a':
        Cmd_16();
        break;

    case 'b':
        Cmd_14();
        break;
    case 'c':
        Cmd_15();
        break;

    case 'd':
        Cmd_07();
        break;

    case 'e':
        
        Cmd_17(0);
        break;
    case 'f':
        
        Cmd_17(1);
        break;
    case 'g':
        
        Cmd_17(255);
        break;
    case 'H':
        Cmd_32();
    case 'h':
        Cmd_04();
        break;
    case 'i':
        Cmd_05();
        break;
    case 'j':
        Cmd_06();
        break;
    case 'k':
        Cmd_08();
        break;

    case 'l':
        {
            S8 accMatrix[9] =
            {
                1, 0, 0,
                0, 1, 0,
                0, 0, 1
            };
            S8 comMatrix[9] =
            {
                1, 0, 0,
                0,-1, 0,
                0, 0,-1
            };
            Cmd_20(accMatrix, comMatrix);
        }
        break;
    case 'm':
        {
            S8 accMatrix[9] =
            {
                1, 0, 0,
                0, 0,-1,
                0, 1, 0
            };
            S8 comMatrix[9] =
            {
                1, 0, 0,
                0, 0, 1,
                0,-1, 0
            };
            Cmd_20(accMatrix, comMatrix);
        }
        break;
    case 'n':
        Cmd_21();
        break;

    case 'o':
        Cmd_22("im948");
        break;
    case 'p':
        Cmd_22("helloBle");
        break;
    case 'q':
        Cmd_23();
        break;

    case 'r':
        Cmd_24(  1,                   6,                 3,              3);
        break;
    case 's':
        Cmd_24(  0,                   6,                 4,              14);
        break;
    case 't':
        Cmd_25();
        break;

    case 'u':
        Cmd_26();
        break;

    case 'v':
        Cmd_27(1);
        break;
    case 'w':
        Cmd_27(2);
        break;

    case 'x':
        Cmd_2A();
        break;
    case 'y':
        Cmd_2B();
        break;

    case 'z':
        Cmd_2C(0);
        break;
    case 'A':
        Cmd_2C(144);
        break;
    case 'B':
        Cmd_2D();
        break;

    case 'C':
        Cmd_2E(0);
        break;
    case 'D':
        Cmd_2E(1);
        break;
    case 'E':
        Cmd_2F();
        break;

    case 'F':
        Cmd_30(0);
        break;
    case 'G':
        Cmd_30(1);
        break;
    case 'I':
        Cmd_31();
        break;

    case 'J':
       
        Cmd_33(3, 3);
        break;
    case 'K':
        Cmd_33(1, 2);
        break;
    case 'L':
        Cmd_34();
        break;

    case 'M':
        Cmd_35(1);
        break;
    case 'N':
        Cmd_35(4);
        break;
    case 'O':
        Cmd_36();
        break;

    case 'P':
        Cmd_37(0);
        break;
    case 'Q':
        Cmd_37(6*5);
        break;
    case 'R':
        Cmd_38();
        break;

    }
}
