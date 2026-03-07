#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <Wifi.h>

#define SDA_PIN 21
#define SCL_PIN 22

// Default PCA9685 address (change if scanner found different one)
#define PCA_ADDRESS 0x40

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver(PCA_ADDRESS);

// Servo pulse limits (you may calibrate later)
#define SERVO_MIN 120 // 0 degrees
#define SERVO_MAX 500 // 180 degrees
int angle = 20;
float t = 0;
float speed = 0.04;

const char *ssid = "BitBot_Hostspot";
const char *password = "BitbotBitBot";

WiFiClient client;

float received[12];

const char *serverIP = "192.168.137.1"; // Python PC IP
const int serverPort = 5000;

void setServoAngle(uint8_t channel, int angle)
{
  angle = constrain(angle, 0, 180);
  int pulse = map(angle, 0, 180, SERVO_MIN, SERVO_MAX);
  pwm.setPWM(channel, 0, pulse);
}
int angleToPulse(float angle)
{
  return map(angle, 0, 180, SERVO_MIN, SERVO_MAX);
}

void setup()
{
  Serial.begin(115200);
  delay(2000);

  Wire.begin(SDA_PIN, SCL_PIN);

  pwm.begin();
  pwm.setPWMFreq(50); // 50Hz for servos
  delay(10);

  Serial.println("PCA9685 Ready");

  WiFi.begin(ssid, password);

  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED)
  {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi connected");

  Serial.println("Connecting to Python server...");

  while (!client.connect(serverIP, serverPort))
  {
    Serial.println("Connection failed, retrying...");
    delay(1000);
  }

  Serial.println("Connected to server!");
}

void loop()
{
  if (client.available() >= sizeof(received)) {

    client.readBytes((char*)received, sizeof(received));

    Serial.println("Received:");

    for (int i = 0; i < 12; i++) {
      Serial.print(received[i], 2);
      Serial.print(" ");
    }

    Serial.println();
  }

  pwm.setPWM(0, 0, angleToPulse(constrain(received[2] - 10, 40, 130)));
  pwm.setPWM(1, 0, angleToPulse(constrain(received[1], 10, 160)));
  pwm.setPWM(2, 0, angleToPulse(constrain(received[0], 0, 80)));
  pwm.setPWM(3, 0, angleToPulse(constrain(received[5] + 10, 50, 140)));
  pwm.setPWM(4, 0, angleToPulse(constrain(160 - received[4], 10, 160)));
  pwm.setPWM(5, 0, angleToPulse(constrain(180 - received[3], 100, 180)));

  t += speed;
  delay(5);

}

// L1 : (40,130) / (10,160) / (0,80)
// L2 : (50,140) / (10,160) / (180,100)