#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <WiFi.h>

#define SDA_PIN 21
#define SCL_PIN 22
#define PCA_ADDRESS 0x40

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver(PCA_ADDRESS);

#define SERVO_MIN 120
#define SERVO_MAX 500

const char *ssid = "MINI_PROJECT";
const char *password = "MINI_PROJECT_PASSWORD";
const char *serverIP = "192.168.137.1";
const int serverPort = 5000;

WiFiClient client;
float received[12] = {0,90,70, 0,90,70, 0,90,70, 0,90,70}; // safe default

int angleToPulse(float angle) {
  return map((int)angle, 0, 180, SERVO_MIN, SERVO_MAX);
}

void connectToServer() {
  while (!client.connect(serverIP, serverPort)) {
    Serial.println("Server connection failed, retrying in 1s...");
    delay(1000);
  }
  Serial.println("Connected to server!");
}
void setJointsAngles(float* angles){
  // front left
  pwm.setPWM(0, 0, angleToPulse(constrain(180 - angles[3] - 10, 60, 160)));
  pwm.setPWM(1, 0, angleToPulse(constrain(angles[4], 10, 170)));
  pwm.setPWM(2, 0, angleToPulse(constrain(180 - angles[5] + 17, 47, 127)));
  // front right
  pwm.setPWM(4, 0, angleToPulse(constrain(angles[0] + 61, 61, 161)));
  pwm.setPWM(5, 0, angleToPulse(constrain(angles[1], 10, 170)));
  pwm.setPWM(6, 0, angleToPulse(constrain(angles[2] - 15, 55, 135)));
  // back right
  pwm.setPWM(8, 0, angleToPulse(constrain(190 - angles[6], 80, 180)));
  pwm.setPWM(9, 0, angleToPulse(constrain(angles[7], 10, 170)));
  pwm.setPWM(10, 0, angleToPulse(constrain(180 - angles[8] + 27, 57, 137)));
  // back left
  pwm.setPWM(12, 0, angleToPulse(constrain(angles[9] - 5, 5, 105)));
  pwm.setPWM(13, 0, angleToPulse(constrain(angles[10], 10, 170)));
  pwm.setPWM(14, 0, angleToPulse(constrain(angles[11] - 5, 65, 145)));
}
void ensureConnected() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi lost, reconnecting...");
    WiFi.disconnect();
    WiFi.begin(ssid, password);
    while (WiFi.status() != WL_CONNECTED) {
      delay(500);
      Serial.print(".");
    }
    Serial.println("\nWiFi reconnected");
  }

  if (!client.connected()) {
    Serial.println("TCP lost, reconnecting...");
    client.stop();
    connectToServer();
  }
}

void setup() {
  Serial.begin(115200);
  delay(2000);

  Wire.begin(SDA_PIN, SCL_PIN);
  pwm.begin();
  pwm.setPWMFreq(50);
  delay(10);

  Serial.println("PCA9685 Ready");
  setJointsAngles(received);

  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected");

  connectToServer();
}

void loop() {
  ensureConnected();  

  if (client.available() >= (int)sizeof(received)) {
    client.readBytes((char*)received, sizeof(received));

    Serial.print("Received: ");
    for (int i = 0; i < 12; i++) {
      Serial.print(received[i], 2);
      Serial.print(" ");
    }
    Serial.println();
  }

  setJointsAngles(received);
  delay(1);
}