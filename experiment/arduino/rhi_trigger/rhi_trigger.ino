/*
  rhi_trigger.ino  --  Piezo touch detector + 8-bit TTL trigger box (Group 3, optional hardware)

  Function
    1. Piezo film on the tapping stick -> analog pin A0. When the signal crosses THRESHOLD
       (real stick contact), output code PIEZO_CODE (4) on the 8 data pins for PULSE_MS.
    2. Serial pass-through: a byte received from the PC (experiment/triggers.py SerialTrigger)
       is output on the 8 data pins for PULSE_MS. -> the PC does not need a parallel port.

  Wiring (VERIFY WITH THE TA before connecting to the amplifier!)
    D2..D9  -> trigger input bit0..bit7 of the EEG amplifier (TTL 5 V), GND -> trigger GND
    Piezo film: one lead -> A0, other lead -> GND, 1 MOhm resistor A0-GND (bleed), optional
                5.1 V zener A0-GND for protection.
    The piezo has no electrical contact with the participant -> no current loop into the EEG.

  Tuning: open Serial Monitor (115200), send 'c' to print raw A0 values; set THRESHOLD a bit
          above the noise level. REFRACTORY_MS avoids multiple triggers per touch.
*/
const int DATA_PINS[8] = {2, 3, 4, 5, 6, 7, 8, 9};
const int PIEZO_PIN = A0;
const int THRESHOLD = 120;        // 0..1023, tune on site
const int PIEZO_CODE = 4;
const unsigned long PULSE_MS = 10;
const unsigned long REFRACTORY_MS = 1500;   // one touch per 3-s press

unsigned long pulseStart = 0, lastPiezo = 0;
bool pulseOn = false, calib = false;

void writeCode(byte code) {
  for (int i = 0; i < 8; i++) digitalWrite(DATA_PINS[i], (code >> i) & 1);
}

void startPulse(byte code) {
  writeCode(code);
  pulseStart = millis();
  pulseOn = true;
}

void setup() {
  for (int i = 0; i < 8; i++) { pinMode(DATA_PINS[i], OUTPUT); digitalWrite(DATA_PINS[i], LOW); }
  Serial.begin(115200);
}

void loop() {
  unsigned long now = millis();
  if (pulseOn && now - pulseStart >= PULSE_MS) { writeCode(0); pulseOn = false; }

  if (Serial.available() > 0) {
    int b = Serial.read();
    if (b == 'c') calib = !calib;                 // toggle calibration print
    else if (!pulseOn) startPulse((byte)b);       // pass-through code from the PC
  }

  int v = analogRead(PIEZO_PIN);
  if (calib) { Serial.println(v); delay(5); }
  if (!pulseOn && v > THRESHOLD && now - lastPiezo > REFRACTORY_MS) {
    lastPiezo = now;
    startPulse(PIEZO_CODE);
  }
}
