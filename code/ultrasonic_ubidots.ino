/*
 * WasteFlow - Waste counter with Ubidots (ESP32)
 *
 * Three ultrasonic sensors (one per bin) detect waste entering the bin.
 * Each detection increases that bin's counter, and the totals are sent to
 * Ubidots every 30 seconds.
 *
 * Setup: fill in the three placeholders below (Wi-Fi name, password, Ubidots
 * token). Never commit your real values to a public repository.
 * Note: these pins overlap with servo_control.ino, so the two sketches are
 * meant for two separate ESP32 boards.
 */
#include <WiFi.h>
#include <HTTPClient.h>

// --- Credentials (replace the placeholders, do not commit real values) ---
const char* WIFI_SSID     = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* UBIDOTS_TOKEN = "YOUR_UBIDOTS_TOKEN";

// --- Ubidots ---
const char* DEVICE_LABEL = "RGF_BAKSO";
const char* UBIDOTS_BASE_URL = "http://industrial.api.ubidots.com/api/v1.6/devices/";
const unsigned long SEND_INTERVAL_MS = 30000;

// --- Detection ---
const float DETECT_DISTANCE_CM = 10.0;       // closer than this = waste detected
const unsigned long ECHO_TIMEOUT_US = 30000; // 30 ms
const unsigned long ANTI_DOUBLE_COUNT_MS = 1000;

struct Bin {
  const char* name;
  int trigPin;
  int echoPin;
  int count;
};

Bin bins[3] = {
  {"Organik",   14, 27, 0},
  {"Anorganik", 13, 12, 0},
  {"B3",        23, 22, 0}
};
const int BIN_COUNT = 3;

// Measures distance in cm. Returns 0 if no echo was received.
float getDistance(int trigPin, int echoPin) {
  digitalWrite(trigPin, LOW);
  delayMicroseconds(2);
  digitalWrite(trigPin, HIGH);
  delayMicroseconds(10);
  digitalWrite(trigPin, LOW);

  long duration = pulseIn(echoPin, HIGH, ECHO_TIMEOUT_US);
  return duration * 0.034 / 2;
}

void sendToUbidots() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected");
    return;
  }

  HTTPClient http;
  http.begin(String(UBIDOTS_BASE_URL) + DEVICE_LABEL);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Auth-Token", UBIDOTS_TOKEN);

  String json = "{\"sampah_organik\": " + String(bins[0].count) +
                ", \"sampah_anorganik\": " + String(bins[1].count) +
                ", \"sampah_b3\": " + String(bins[2].count) + "}";

  int responseCode = http.POST(json);
  Serial.println("Data sent: " + json + " (HTTP " + String(responseCode) + ")");
  http.end();
}

void setup() {
  Serial.begin(115200);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  for (int i = 0; i < BIN_COUNT; i++) {
    pinMode(bins[i].trigPin, OUTPUT);
    pinMode(bins[i].echoPin, INPUT);
  }

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("Connected to WiFi!");
}

void loop() {
  float distances[BIN_COUNT];
  for (int i = 0; i < BIN_COUNT; i++) {
    distances[i] = getDistance(bins[i].trigPin, bins[i].echoPin);
  }

  for (int i = 0; i < BIN_COUNT; i++) {
    if (distances[i] > 0 && distances[i] < DETECT_DISTANCE_CM) {
      bins[i].count++;
      Serial.println(String("Waste detected: ") + bins[i].name);
      delay(ANTI_DOUBLE_COUNT_MS);
    }
  }

  static unsigned long lastSend = 0;
  if (millis() - lastSend > SEND_INTERVAL_MS) {
    sendToUbidots();
    lastSend = millis();
  }
}
