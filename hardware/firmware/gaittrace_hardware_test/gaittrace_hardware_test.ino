void setup() {
  Serial.begin(115200);
  pinMode(LED_BUILTIN, OUTPUT);
}

void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  Serial.println("GaitTrace V1: Online");
  delay(1000);

  digitalWrite(LED_BUILTIN, LOW);
  delay(1000);
}