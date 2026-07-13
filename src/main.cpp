#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <WiFi.h>
#include <WiFiUdp.h>

#define SDA_PIN 21
#define SCL_PIN 22
#define PCA_ADDRESS 0x40

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver(PCA_ADDRESS);

#define SERVO_MIN 120
#define SERVO_MAX 500

const char *ssid = "MINI_PROJECT";
const char *password = "MINI_PROJECT_PASSWORD";
const char *serverIP = "192.168.137.1";  // Python side's UDP receive address
const int serverPort = 5000;             // Python side's UDP receive port (heartbeats go here)
const int localPort  = 5001;             // this ESP32's own UDP receive port (pose packets arrive here)

WiFiUDP udp;

const float safeDefault[12] = {0,90,70, 0,90,70, 0,90,70, 0,90,70};
float received[12];

// Packet layout from the Python side: [seq:1 byte][12 floats, little-endian:48 bytes] = 49 bytes.
// Must match struct.pack('<B12f', seq, *values) in udp_socket_server.py exactly.
#define POSE_PACKET_SIZE (1 + 12 * sizeof(float))

const unsigned long HEARTBEAT_INTERVAL_MS = 300;
const unsigned long FAILSAFE_TIMEOUT_MS   = 500;  // no valid pose packet in this long -> ease to safe pose

unsigned long lastHeartbeatSent = 0;
unsigned long lastPacketReceived = 0;
uint8_t lastSeq = 0;
bool haveReceivedFirstPacket = false;
bool failsafeApplied = false;

int angleToPulse(float angle) {
  return map((int)angle, 0, 180, SERVO_MIN, SERVO_MAX);
}

void setJointsAngles(const float* angles) {
  // front right
  pwm.setPWM(0, 0, angleToPulse(constrain(180 - angles[3] - 10, 60, 160)));
  pwm.setPWM(1, 0, angleToPulse(constrain(180-angles[4], 10, 170)));
  pwm.setPWM(2, 0, angleToPulse(constrain(180 - angles[5] + 17, 47, 127)));
  // front left
  pwm.setPWM(4, 0, angleToPulse(constrain(angles[0] + 61, 61, 161)));
  pwm.setPWM(5, 0, angleToPulse(constrain(angles[1], 10, 170)));
  pwm.setPWM(6, 0, angleToPulse(constrain(angles[2] - 15, 55, 135)));
  // back right
  pwm.setPWM(8, 0, angleToPulse(constrain(190 - angles[6], 80, 180)));
  pwm.setPWM(9, 0, angleToPulse(constrain(180 -  angles[7], 10, 170)));
  pwm.setPWM(10, 0, angleToPulse(constrain(180 - angles[8] + 27, 57, 137)));
  // back left
  pwm.setPWM(12, 0, angleToPulse(constrain(angles[9] - 5, 5, 105)));
  pwm.setPWM(13, 0, angleToPulse(constrain(angles[10], 10, 170)));
  pwm.setPWM(14, 0, angleToPulse(constrain(angles[11] - 5, 65, 145)));
}

void ensureWifiConnected() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi lost, reconnecting...");
    WiFi.disconnect();
    WiFi.begin(ssid, password);
    while (WiFi.status() != WL_CONNECTED) {
      delay(500);
      Serial.print(".");
    }
    Serial.println("\nWiFi reconnected");
    udp.begin(localPort);  // re-bind the socket after a WiFi drop
  }
}

void sendHeartbeat() {
  // Contents don't matter -- the Python side only cares that a datagram
  // arrived, so it knows this ESP32's current address:port.
  udp.beginPacket(serverIP, serverPort);
  udp.write((uint8_t)0xAA);
  udp.endPacket();
}

// True if seqA is "newer than" seqB, correctly handling the uint8 wraparound
// at 255 -> 0 (e.g. isNewer(0, 255) is true).
bool isNewer(uint8_t seqA, uint8_t seqB) {
  uint8_t diff = seqA - seqB;
  return diff != 0 && diff < 128;
}

void setup() {
  Serial.begin(115200);
  delay(2000);

  Wire.begin(SDA_PIN, SCL_PIN);
  pwm.begin();
  pwm.setPWMFreq(50);
  delay(10);

  Serial.println("PCA9685 Ready");
  memcpy(received, safeDefault, sizeof(received));
  setJointsAngles(received);

  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected");

  udp.begin(localPort);
  lastPacketReceived = millis();
}

void loop() {
  ensureWifiConnected();

  unsigned long now = millis();

  if (now - lastHeartbeatSent >= HEARTBEAT_INTERVAL_MS) {
    sendHeartbeat();
    lastHeartbeatSent = now;
  }

  int packetSize = udp.parsePacket();
  if (packetSize == POSE_PACKET_SIZE) {
    uint8_t buffer[POSE_PACKET_SIZE];
    udp.read(buffer, POSE_PACKET_SIZE);

    uint8_t seq = buffer[0];
    if (!haveReceivedFirstPacket || isNewer(seq, lastSeq)) {
      memcpy(received, buffer + 1, sizeof(received));
      lastSeq = seq;
      haveReceivedFirstPacket = true;
      lastPacketReceived = now;
      failsafeApplied = false;
      setJointsAngles(received);
    }
    // else: an older/duplicate packet arrived out of order -- ignore it,
    // keep whatever newer pose we already applied. This is the whole
    // point of the sequence number: UDP doesn't guarantee order, this does.
  } else if (packetSize > 0) {
    // Some other datagram of the wrong size -- drain it and move on
    // rather than let it desync anything.
    uint8_t discard[64];
    udp.read(discard, min(packetSize, (int)sizeof(discard)));
  }

  if (!failsafeApplied && haveReceivedFirstPacket && (now - lastPacketReceived > FAILSAFE_TIMEOUT_MS)) {
    // Connection lost -- hold the last angles we received rather than
    // resetting to safeDefault. The PCA9685 keeps outputting whatever PWM
    // it was last told regardless, so simply not calling setJointsAngles()
    // again is enough to freeze the legs exactly where they are.
    //
    // Trade-off, worth knowing: if the link drops mid-swing (a leg lifted
    // off the ground mid-step), it stays lifted instead of settling to a
    // stable stance -- there's no failsafe protecting against that anymore.
    Serial.println("No pose packet recently -- holding last received angles");
    failsafeApplied = true;
  }

  delay(1);
}