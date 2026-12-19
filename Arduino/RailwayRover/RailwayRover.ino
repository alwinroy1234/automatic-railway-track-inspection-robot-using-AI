// Motor PWM Enable Pins
const int ENA = 10;
const int ENB = 11;

// Motor Direction Pins (L298N)
const int IN1 = 6;
const int IN2 = 9;
const int IN3 = 12;
const int IN4 = 13;

// Current speed (0-255), set via website
int motorSpeed   = 130;  // forward speed
int reverseSpeed = 255;  // backward speed (used during crack repositioning)

// Timing delays (ms), controllable from website
int backwardDelay = 600;   // how long to reverse after crack detection
int resumeDelay   = 1100;  // how long to drive forward before next scan

// Sensor Pins
const int echoR = 2; const int trigR = 3;
const int echoL = 4; const int trigL = 5;

// FRONT SENSOR
const int echoF = 7; const int trigF = 8;

// Flag for permanent stop
bool stopForever = true;

// Track previous obstacle state to avoid spamming serial
bool wasObstacle = false;

void setup() {
  Serial.begin(9600);

  // Motor setup
  pinMode(ENA, OUTPUT); pinMode(ENB, OUTPUT);
  pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);

  // Set initial speed from variables
  analogWrite(ENA, motorSpeed);
  analogWrite(ENB, motorSpeed);

  // Sensor setup
  pinMode(trigL, OUTPUT); pinMode(echoL, INPUT);
  pinMode(trigR, OUTPUT); pinMode(echoR, INPUT);
  pinMode(trigF, OUTPUT); pinMode(echoF, INPUT);
}

long getDistance(int trig, int echo) {
  digitalWrite(trig, LOW);
  delayMicroseconds(2);
  digitalWrite(trig, HIGH);
  delayMicroseconds(10);
  digitalWrite(trig, LOW);

  // Timeout = 30ms → max measurable ~500cm. Returns 0 on timeout.
  long duration = pulseIn(echo, HIGH, 30000);
  if (duration == 0) return -1;  // -1 = no echo / sensor error, treat as clear
  return duration * 0.034 / 2;
}

void moveForward() {
  analogWrite(ENA, motorSpeed);
  analogWrite(ENB, motorSpeed);
  digitalWrite(IN1, HIGH); digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH); digitalWrite(IN4, LOW);
}

void moveBackward() {
  analogWrite(ENA, reverseSpeed);
  analogWrite(ENB, reverseSpeed);
  digitalWrite(IN1, LOW); digitalWrite(IN2, HIGH);
  digitalWrite(IN3, LOW); digitalWrite(IN4, HIGH);
}

void stopRobot() {
  digitalWrite(IN1, LOW); digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW); digitalWrite(IN4, LOW);
}

void handleSerial() {
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "C" || cmd == "c") { stopRobot(); stopForever = true;  } // major crack stop
    if (cmd == "X" || cmd == "x") { stopRobot(); stopForever = true;  } // website stop button
    if (cmd == "S" || cmd == "s") { stopForever = false; wasObstacle = false; } // website start button

    // Speed command: "P0" to "P255"
    if (cmd.startsWith("P") || cmd.startsWith("p")) {
      int val = cmd.substring(1).toInt();
      if (val >= 0 && val <= 255) {
        motorSpeed = val;
        analogWrite(ENA, motorSpeed);
        analogWrite(ENB, motorSpeed);
      }
    }

    // Reverse speed command: "R0" to "R255"
    if (cmd.startsWith("R") || cmd.startsWith("r")) {
      int val = cmd.substring(1).toInt();
      if (val >= 0 && val <= 255) reverseSpeed = val;
    }

    // Backward delay command: "B700" sets backwardDelay to 700ms
    if (cmd.startsWith("B") || cmd.startsWith("b")) {
      int val = cmd.substring(1).toInt();
      if (val >= 0 && val <= 5000) backwardDelay = val;
    }

    // Resume forward delay command: "D600" sets resumeDelay to 600ms
    if (cmd.startsWith("D") || cmd.startsWith("d")) {
      int val = cmd.substring(1).toInt();
      if (val >= 0 && val <= 5000) resumeDelay = val;
    }
  }
}

void loop() {

  // -------- SERIAL COMMAND CHECK --------
  handleSerial();

  // If permanent stop activated, do nothing else
  if (stopForever) {
    delay(100); // stay idle
    return;
  }

  // -------- SENSOR READINGS --------
  long distR = getDistance(trigR, echoR);
  long distL = getDistance(trigL, echoL);
  long distF = getDistance(trigF, echoF);

  // -------- FRONT OBSTACLE --------
  // distF == -1 means sensor timeout (no echo) → treat as clear, NOT obstacle
  // Only trigger if we get a valid reading that is genuinely close
  if (distF != -1 && distF > 0 && distF < 30) {
    stopRobot();

    // Only send OBSTACLE once per detection event (not every loop tick)
    if (!wasObstacle) {
      Serial.println("OBSTACLE");
      wasObstacle = true;
      delay(500); // brief pause so Pi has time to read the single message
    }
  }

  // -------- CRACK DETECTION --------
  // distL/distR == -1 means sensor timeout → ignore (treat as no crack)
  else if ((distL != -1 && distL > 5) || (distR != -1 && distR > 5)) {
    wasObstacle = false;
    stopRobot();

    // Move backward slightly to adjust camera
    moveBackward();
    delay(backwardDelay);

    stopRobot();

    // Send serial indicators
    if (distL != -1 && distL > 5) Serial.println("a"); // left crack
    if (distR != -1 && distR > 5) Serial.println("b"); // right crack

    // Wait 10 seconds BUT keep checking for stop/start commands
    for (int i = 0; i < 100; i++) {
        handleSerial();
        if (stopForever) return;
        delay(100);
    }

    // Resume moving
    moveForward();
    delay(resumeDelay);
  }

  // -------- NORMAL MOVEMENT --------
  else {
    wasObstacle = false;
    moveForward();
  }

  delay(100);
}
