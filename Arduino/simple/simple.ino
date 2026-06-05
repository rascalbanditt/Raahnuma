#include <Wire.h>

void setup() {
  Serial.begin(115200);
  Wire.begin(8, 9);
  delay(1000);
  

  Serial.println("Scanning I2C...");

  for (byte address = 1; address < 127; address++) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      Serial.print("Found device at 0x");
      Serial.println(address, HEX);
    }
  }
}

void loop() {}
