#include <WiFi.h>
#include <WiFiUdp.h>
#include <Wire.h>
#include <Adafruit_BNO08x.h>

//  WIFI  
const char* ssid = "raahnuma";
const char* password = "raahnuma123";

//  UDP  
WiFiUDP udp;
const char* pi_ip = "10.42.0.1";
const int port = 5005;

//  BNO08x  
#define BNO08X_ADDR 0x4B  
#define SDA_PIN 8
#define SCL_PIN 9

Adafruit_BNO08x bno = Adafruit_BNO08x(55);
sh2_SensorValue_t sensorValue;

//  FUNCTIONS  
void connectWiFi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  Serial.println("\nConnecting to Pi Hotspot");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nConnected to Pi!");
  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  Serial.println("UDP ready: sending to Pi");
}

//  SETUP  
void setup() {

  Serial.begin(115200);
  delay(2000);

  Serial.println("Starting BNO08x...");

  //  I2C INIT  
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(100000);
  delay(200);

  //  SENSOR INIT  
  if (!bno.begin_I2C(BNO08X_ADDR)) {
    Serial.println("BNO08x not detected!");
    Serial.println("Check wiring, address, or power.");
    while (1);
  }

  Serial.println(" BNO08x initialized");
  
  //  ROTATION VECTOR  
  if (!bno.enableReport(SH2_ROTATION_VECTOR, 5000)) {
    Serial.println("Could not enable rotation vector");
    while (1);
  }

  Serial.println("Rotation vector enabled");

  delay(100);

  //  WIFI  
  connectWiFi();
}

//  LOOP  
void loop() {

  //  WIFI AUTO-RECONNECT  
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi disconnected. Reconnecting...");
    connectWiFi();
    return;
  }

  //  SENSOR READ  
  if (bno.getSensorEvent(&sensorValue)) {

    if (sensorValue.sensorId == SH2_ROTATION_VECTOR) {

      float qw = sensorValue.un.rotationVector.real;
      float qx = sensorValue.un.rotationVector.i;
      float qy = sensorValue.un.rotationVector.j;
      float qz = sensorValue.un.rotationVector.k;

      //  NORMALIZE QUATERNION  
      float norm = sqrt(qw * qw + qx * qx + qy * qy + qz * qz);

      if (norm == 0) return;

      qw /= norm;
      qx /= norm;
      qy /= norm;
      qz /= norm;

      //  DEBUG QUATERNION  
      Serial.print("Q: ");
      Serial.print(qw, 4); Serial.print(" ");
      Serial.print(qx, 4); Serial.print(" ");
      Serial.print(qy, 4); Serial.print(" ");
      Serial.println(qz, 4);

      //  QUATERNION → YPR  
      float yaw = atan2(
        2.0 * (qw * qz + qx * qy),
        1.0 - 2.0 * (qy * qy + qz * qz)
      );

      float pitch_input = 2.0 * (qw * qy - qz * qx);

      // Clamp for numerical safety
      if (pitch_input > 1.0) pitch_input = 1.0;
      if (pitch_input < -1.0) pitch_input = -1.0;

      float pitch = asin(pitch_input);

      float roll = atan2(
        2.0 * (qw * qx + qy * qz),
        1.0 - 2.0 * (qx * qx + qy * qy)
      );

      //  RADIANS → DEGREES  
      yaw   *= 180.0 / PI;
      pitch *= 180.0 / PI;
      roll  *= 180.0 / PI;

      //  DEBUG YPR  
      Serial.print("YPR: ");
      Serial.print(yaw, 2); Serial.print(", ");
      Serial.print(pitch, 2); Serial.print(", ");
      Serial.println(roll, 2);

      //  UDP SEND  
      char msg[96];

      unsigned long ts = millis();
      
      snprintf(
          msg,
          sizeof(msg),
          "%lu,%.2f,%.2f,%.2f",
          ts,
          yaw,
          pitch,
          roll
      );
      
      udp.beginPacket(pi_ip, port);
      udp.write((uint8_t*)msg, strlen(msg));
      udp.endPacket();
    }
  }

  // ~50 Hz update
  delay(20);
}
