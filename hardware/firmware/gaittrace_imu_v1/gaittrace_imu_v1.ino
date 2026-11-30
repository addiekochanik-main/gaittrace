#include <Arduino_Modulino.h>

ModulinoMovement movement;

void setup() {
  Serial.begin(115200);
  delay(2000);

  Modulino.begin();

  if (!movement.begin()) {
    while (true) {
      Serial.println("ERROR: Sensor not detected");
      delay(1000);
    }
  }

  Serial.println("timestamp_ms,ax,ay,az,gx,gy,gz");
}

void loop() {
  if (movement.update()) {
    Serial.print(millis());
    Serial.print(",");
    Serial.print(movement.getX(), 4);
    Serial.print(",");
    Serial.print(movement.getY(), 4);
    Serial.print(",");
    Serial.print(movement.getZ(), 4);
    Serial.print(",");
    Serial.print(movement.getRoll(), 4);
    Serial.print(",");
    Serial.print(movement.getPitch(), 4);
    Serial.print(",");
    Serial.println(movement.getYaw(), 4);
  }

  delay(20);
}
