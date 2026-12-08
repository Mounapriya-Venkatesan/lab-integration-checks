// UNVERIFIED: not compiled or run on hardware by the author of this package.
// Logs MAX6675 thermocouple readings as CSV (time_s,temp_C) at 1 Hz over USB serial,
// in the schema labcheck expects for temperature.csv.
// Library: "MAX6675 library" by Adafruit (Arduino Library Manager).
// Set the three pin numbers to match your wiring before uploading.

#include "max6675.h"

const int PIN_SO  = 4;   // MAX6675 SO  (data out)
const int PIN_CS  = 5;   // MAX6675 CS
const int PIN_SCK = 6;   // MAX6675 SCK

MAX6675 thermocouple(PIN_SCK, PIN_CS, PIN_SO);
unsigned long t0;

void setup() {
  Serial.begin(115200);
  delay(500);              // let the MAX6675 finish its first conversion
  Serial.println("time_s,temp_C");
  t0 = millis();
}

void loop() {
  float c = thermocouple.readCelsius();   // NaN if the thermocouple is open
  float t = (millis() - t0) / 1000.0;
  if (!isnan(c)) {
    Serial.print(t, 3);
    Serial.print(',');
    Serial.println(c, 2);
  }
  delay(1000);             // MAX6675 needs >= ~220 ms between reads
}
