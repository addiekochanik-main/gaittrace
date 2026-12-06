#include <Adafruit_TinyUSB.h>

void setup() {
  Serial.begin(115200);
  pinMode(LED_BUILTIN, OUTPUT);
}

void loop() {
  digitalWrite(LED_BUILTIN, LOW);
  Serial.println("GaitTrace V2: Online");
  delay(1000);

  digitalWrite(LED_BUILTIN, HIGH);
  delay(1000);
}