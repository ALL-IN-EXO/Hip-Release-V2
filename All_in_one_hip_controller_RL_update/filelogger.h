#pragma once
#include <Arduino.h>
#include <SD.h>

class FileLogger {
public:
  FileLogger(uint8_t csPin,
           const __FlashStringHelper* baseName,
           const __FlashStringHelper* ext,
           uint16_t maxIndex = 999);

  bool   begin();
  void   print  (const char* s)              { if (file) file.print(s); }
  void   println(const char* s)              { if (file) file.println(s); }
  void   print  (const __FlashStringHelper* s) { if (file) file.print(s); }
  void   println(const __FlashStringHelper* s) { if (file) file.println(s); }
  void   printf (const char* fmt, ...);

  void   print  (char c)                        { if (file) file.print(c); }
  void   print  (int v)                         { if (file) file.print(v); }
  void   print  (unsigned v)                    { if (file) file.print(v); }
  void   print  (long v)                        { if (file) file.print(v); }
  void   print  (unsigned long v)               { if (file) file.print(v); }
  void   print  (float v, int digits=2)         { if (file) file.print(v, digits); }
  void   print  (double v, int digits=2)        { if (file) file.print(v, digits); }

  void   println()                              { if (file) { file.write("\r\n", 2); } }

  void   flush()                             { if (file) file.flush(); }
  bool isOpen() { return file; }
  const  char* filename() const              { return fname; }

private:
  uint8_t cs;
  const __FlashStringHelper* base;
  const __FlashStringHelper* ext;
  uint16_t maxIdx;
  File file;
  char fname[32];

  bool   openUnique_();
};

// #include <Arduino.h>
// #include "FileLogger.h"

// #include "filelogger.h"

// void setup() {
//   Serial.begin(115200);

//   if (logger.begin()) {

//     Serial.println(logger.filename());

//     logger.flush();
//   } else {

//   }
// }

// void loop() {
//   if (!logger.isOpen()) return;

//   logger.printf("%lu,%.2f,%.2f,%.2f,%.2f\n",

// }
