#include <Wire.h>
#include <Adafruit_VL53L1X.h>

Adafruit_VL53L1X vl53 = Adafruit_VL53L1X();

#define SDA_PIN 8
#define SCL_PIN 9

void setup() {
  Serial.begin(115200);
  delay(3000);

  Serial.println("🚀 Starting VL53L1X...");

  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(100000);

  if (!vl53.begin(0x29, &Wire)) {
    Serial.println("❌ VL53L1X not detected");
    while (1);
  }

  Serial.println("✅ VL53L1X initialized");

  // Start ranging
  vl53.startRanging();
}

void loop() {

  if (vl53.dataReady()) {

    int distance = vl53.distance();

    if (distance < 0) {
      Serial.println("Error reading distance");
    } else {
      Serial.print("Distance: ");
      Serial.print(distance);
      Serial.println(" mm");
    }

    vl53.clearInterrupt();
  }

  delay(50);
}
