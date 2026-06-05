#include <Wire.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <Adafruit_VL53L1X.h>

// WIFI
const char* ssid = "raahnuma";
const char* password = "raahnuma123";

// UDP
WiFiUDP udp;
const char* udpAddress = "10.42.0.1";
const int udpPort = 12345;

// I2C
#define SDA_PIN 8
#define SCL_PIN 9

// XSHUT
#define XSHUT1 6
#define XSHUT2 7

// ADDRESSES
#define TOF1_ADDR 0x30
#define TOF2_ADDR 0x31

Adafruit_VL53L1X tof1;
Adafruit_VL53L1X tof2;

void setup() {
  Serial.begin(115200);
  delay(2000);

  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(100000);

  pinMode(XSHUT1, OUTPUT);
  pinMode(XSHUT2, OUTPUT);

  // Turn OFF both
  digitalWrite(XSHUT1, LOW);
  digitalWrite(XSHUT2, LOW);
  delay(100);

  //TOF1
  digitalWrite(XSHUT1, HIGH);
  delay(100);

  if (!tof1.begin(TOF1_ADDR, &Wire)) {
    Serial.println(" TOF1 FAIL");
    while (1);
  }

  tof1.startRanging();
  Serial.println("TOF1 OK");

  //TOF2
  digitalWrite(XSHUT2, HIGH);
  delay(100);

  if (!tof2.begin(TOF2_ADDR, &Wire)) {
    Serial.println(" TOF2 FAIL");
    while (1);
  }

  tof2.startRanging();
  Serial.println(" TOF2 OK");

  Serial.println(" BOTH READY");

  // WIFI
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
  }
}

int d1 = -1;
int d2 = -1;

// store last valid values
static int last_d1 = -1;
static int last_d2 = -1;

void loop() {

  if (tof1.dataReady()) {
    int val = tof1.distance();
    if (val > 0) last_d1 = val;
    tof1.clearInterrupt();
  }

  if (tof2.dataReady()) {
    int val = tof2.distance();
    if (val > 0) last_d2 = val;
    tof2.clearInterrupt();
  }

  d1 = last_d1;
  d2 = last_d2;

  // LOCAL TIMESTAMP  
  unsigned long ts = millis();

  //   SERIAL DEBUG  
  Serial.print("TS: ");
  Serial.print(ts);

  Serial.print(" | ToF1: ");
  Serial.print(d1);

  Serial.print(" | ToF2: ");
  Serial.println(d2);

  //   UDP FORMAT  
  // Format:
  // timestamp,left,right
  // Example:
  // 123456,842,1675

  char msg[64];

  snprintf(
    msg,
    sizeof(msg),
    "%lu,%d,%d",
    ts,
    d1,
    d2
  );

  udp.beginPacket(udpAddress, udpPort);
  udp.write((uint8_t*)msg, strlen(msg));
  udp.endPacket();

  //   LOOP RATE  
  delay(60);   //~16–17 Hz
}
