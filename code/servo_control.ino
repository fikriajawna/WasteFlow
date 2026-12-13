/*
 * WasteFlow - Servo control (ESP32)
 *
 * Receives a command character over serial from detect_and_send.py and
 * opens the matching servo for a short time:
 *   '1' = organic, '2' = inorganic, '3' = hazardous (B3), '0' = nothing detected
 *
 * Library: ESP32Servo
 */
#include <ESP32Servo.h>

// --- Pins ---
const int PIN_ORGANIC   = 13;
const int PIN_INORGANIC = 12;
const int PIN_B3        = 14;

// --- Settings ---
const long BAUD_RATE = 9600;
const int ANGLE_CLOSED = 0;
const int ANGLE_OPEN = 75;
const unsigned long HOLD_DURATION_MS = 2000;  // how long a servo stays open

Servo servoOrganic;
Servo servoInorganic;
Servo servoB3;

unsigned long detectionTime = 0;
char lastCommand = '0';

// Returns the servo for a command, or nullptr if the command has none.
Servo* servoFor(char command) {
  switch (command) {
    case '1': return &servoOrganic;
    case '2': return &servoInorganic;
    case '3': return &servoB3;
    default:  return nullptr;
  }
}

void setup() {
  Serial.begin(BAUD_RATE);

  servoOrganic.attach(PIN_ORGANIC);
  servoInorganic.attach(PIN_INORGANIC);
  servoB3.attach(PIN_B3);

  servoOrganic.write(ANGLE_CLOSED);
  servoInorganic.write(ANGLE_CLOSED);
  servoB3.write(ANGLE_CLOSED);
}

void loop() {
  // Read a new command and open the matching servo.
  if (Serial.available()) {
    char command = Serial.read();
    lastCommand = command;
    detectionTime = millis();

    Servo* servo = servoFor(command);
    if (servo) servo->write(ANGLE_OPEN);
  }

  // Close the servo again after the hold time.
  if (millis() - detectionTime > HOLD_DURATION_MS) {
    Servo* servo = servoFor(lastCommand);
    if (servo) servo->write(ANGLE_CLOSED);
    lastCommand = '0';
  }
}
