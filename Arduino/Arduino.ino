int pir1 = 2;
int pir2 = 3;
int pir3 = 4;

int led1a = 5;
int led1b = 6;

int led2a = 7;
int led2b = 8;

int led3a = 9;
int led3b = 10;

int lastPir1 = LOW;
int lastPir2 = LOW;
int lastPir3 = LOW;

bool manual1 = false;
bool manual2 = false;
bool manual3 = false;

bool ledState1 = false;
bool ledState2 = false;
bool ledState3 = false;

void setup() {
  Serial.begin(9600);

  pinMode(pir1, INPUT);
  pinMode(pir2, INPUT);
  pinMode(pir3, INPUT);

  pinMode(led1a, OUTPUT);
  pinMode(led1b, OUTPUT);
  pinMode(led2a, OUTPUT);
  pinMode(led2b, OUTPUT);
  pinMode(led3a, OUTPUT);
  pinMode(led3b, OUTPUT);
}

void loop() {
  readSerialCommands();

  int state1 = digitalRead(pir1);
  int state2 = digitalRead(pir2);
  int state3 = digitalRead(pir3);

  handleSensor(1, state1, lastPir1, led1a, led1b, manual1, ledState1);
  handleSensor(2, state2, lastPir2, led2a, led2b, manual2, ledState2);
  handleSensor(3, state3, lastPir3, led3a, led3b, manual3, ledState3);

  lastPir1 = state1;
  lastPir2 = state2;
  lastPir3 = state3;

  delay(100);
}

void handleSensor(int id, int state, int lastState, int ledA, int ledB, bool manualMode, bool manualLedState) {
  if (manualMode == false) {
    if (state == HIGH) {
      digitalWrite(ledA, HIGH);
      digitalWrite(ledB, HIGH);
    } else {
      digitalWrite(ledA, LOW);
      digitalWrite(ledB, LOW);
    }
  } else {
    digitalWrite(ledA, manualLedState);
    digitalWrite(ledB, manualLedState);
  }

  if (state == HIGH && lastState == LOW) {
    Serial.print("COUNT:");
    Serial.println(id);
  }
}

void readSerialCommands() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();

    if (cmd == "AUTO:1") {
      manual1 = false;
    } 
    else if (cmd == "AUTO:2") {
      manual2 = false;
    } 
    else if (cmd == "AUTO:3") {
      manual3 = false;
    }

    else if (cmd == "ON:1") {
      manual1 = true;
      ledState1 = true;
    } 
    else if (cmd == "ON:2") {
      manual2 = true;
      ledState2 = true;
    } 
    else if (cmd == "ON:3") {
      manual3 = true;
      ledState3 = true;
    }

    else if (cmd == "OFF:1") {
      manual1 = true;
      ledState1 = false;
    } 
    else if (cmd == "OFF:2") {
      manual2 = true;
      ledState2 = false;
    } 
    else if (cmd == "OFF:3") {
      manual3 = true;
      ledState3 = false;
    }
  }
}