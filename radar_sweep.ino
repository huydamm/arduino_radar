#include <Servo.h>

const int TRIG_PIN = 7;
const int ECHO_PIN = 8;
const int SERVO_PIN = 9;

Servo s;

long readDistanceCm() {
  // Trigger pulse
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  // Read echo time (timeout 25ms ~ 4m)
  long duration = pulseIn(ECHO_PIN, HIGH, 25000);
  if (duration == 0) return -1; // no echo / out of range

  // speed of sound: 0.034 cm/us, divide by 2 for round-trip
  long cm = (long)(duration * 0.034 / 2.0);
  return cm;
}

void setup() {
  Serial.begin(115200);

  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);

  s.attach(SERVO_PIN);
}

void loop() {
  // sweep 0 -> 180
  for (int ang = 0; ang <= 180; ang += 2) {
    s.write(ang);
    delay(15); 

    long d = readDistanceCm();
    Serial.print(ang);
    Serial.print(",");
    Serial.println(d);
  }

  // sweep 180 -> 0
  for (int ang = 180; ang >= 0; ang -= 2) {
    s.write(ang);
    delay(15);

    long d = readDistanceCm();
    Serial.print(ang);
    Serial.print(",");
    Serial.println(d);
  }
}
