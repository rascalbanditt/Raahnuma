#include <Wire.h>

void setup() {
  Wire.begin(21, 22);
  Serial.begin(115200);
  Serial.println("Scanning...");
}

void loop() {
  byte error, address;

  for(address = 1; address < 127; address++) {
    Wire.beginTransmission(address);
    error = Wire.endTransmission();

    if (error == 0) {
      Serial.print("Found I2C device at: 0x");
      Serial.println(address, HEX);
    }
  }

  delay(5000);
}
