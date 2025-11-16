#include <ESP32Servo.h>

Servo servo1;
Servo servo2;

const int pot1Pin = 34;
const int pot2Pin = 35;
const int servo1Pin = 18;
const int servo2Pin = 19;

const int analogMin = 0;
const int analogMax = 4095;
const int servoMinAngle = 0;
const int servoMaxAngle = 270;
float angle1  = 30;
float angle2 = 30;

void setup() {
  Serial.begin(115200);
  servo1.attach(servo1Pin);
  servo2.attach(servo2Pin);
}

void loop() {
  angle1++;
  angle2++;

  int angle1 = map(angle1, analogMin, analogMax, servoMinAngle, servoMaxAngle);
  int angle2 = map(angle2, analogMin, analogMax, servoMinAngle, servoMaxAngle);

  angle1 = constrain(angle1, servoMinAngle, servoMaxAngle);
  angle2 = constrain(angle2, servoMinAngle, servoMaxAngle);

  servo1.write(angle1);
  servo2.write(angle2);

  Serial.printf("Servo1: %d°, Servo2: %d°\n", angle1, angle2);
  delay(5000);
}
