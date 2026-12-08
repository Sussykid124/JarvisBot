# 🤖 JarvisBot

JarvisBot is a physical robot assistant built on top of **JarvisPipeline**.  
It adds motors, an OLED face, and USB serial communication so the robot can **move**, **express emotion**, and **respond intelligently**.

JarvisBot listens using JarvisPipeline, communicates with an Arduino-powered robot, and reacts both verbally and physically.

---


## Controller mode (Xbox and other mapped gamepads)

Connect a gamepad directly to the computer that runs JarvisBot. You do not need an iPad, Wi-Fi, or an internet connection to drive the robot.

Bluetooth-capable Xbox Wireless controllers, PlayStation controllers, and other SDL-mapped gamepads can work if the host operating system supports them. Use a USB data cable for controllers without compatible Bluetooth support.

### First setup

1. Stop `jarvis.py`. Do not run the voice assistant and controller mode at the same time. Both use the Arduino serial port.
2. Upload the updated `jarvis.ino` firmware with the Arduino IDE.
3. Install the controller dependencies in the Python environment on the robot's computer:

   ```sh
   python -m pip install "pygame>=2.6,<3" "pyserial>=3.5,<4"
   ```

4. Connect the gamepad with USB or pair it in the computer's Bluetooth settings. On an Xbox Bluetooth controller, hold the pairing button until the Xbox light flashes. Select the controller in Bluetooth settings.
5. Start controller mode:

   ```sh
   python controller.py
   ```

If the serial port is not detected, use `python controller.py --port /dev/ttyACM0` (Linux example) or `python controller.py --port COM3` (Windows example). Use the actual port on your computer.

For a headless Linux computer with BlueZ, use `bluetoothctl`, then `power on`, `agent on`, `default-agent`, and `scan on`. Find the controller address. Use `pair ADDRESS`, `trust ADDRESS`, `connect ADDRESS`, `scan off`, and `quit`. Replace ADDRESS with the displayed controller address.

### Controls

| Xbox control | Action |
| --- | --- |
| Hold LB | Enable movement |
| Left stick / D-pad | Forward, backward, left, or right |
| Release LB or center the stick | Stop |
| B | Stop and require re-arming |
| Ctrl+C in the terminal | Exit controller mode and stop |

Connect only one supported gamepad. The program detects it automatically and waits for reconnection if it disconnects. After a connection, release LB and center the stick before driving. Other SDL-mapped gamepads use the equivalent physical buttons.

The Arduino stops the motors when it does not receive a movement command for 300 ms in controller mode. The Python program also sends stop commands on release, detected disconnect, and exit. Bluetooth disconnect detection depends on the operating system and is not an emergency stop.

**First test:** Keep the wheels off the ground and keep the motor power switch within reach. Verify all four directions, release LB, press B, disconnect the gamepad, and stop the Python process while testing at low risk. Confirm the Arduino removes motor drive. The existing motor wiring and serial direction mapping are unchanged. If a direction is wrong, do not drive on the floor until it is corrected.

Controller mode uses the existing fixed motor speeds. It does not change the OLED face or the existing voice commands. Exit controller mode before you restart `jarvis.py`.

### Controller software tests

Run `python -m unittest -v test_controller` to check the direction mapping and enable / stop logic without a gamepad or Arduino.

---

## ✨ Features

- **Animated OLED Face**
  - Blinking face (idle)
  - Thinking face (during LLM processing)

- **Motor Control**
  - Forward  
  - Backward  
  - Left / Right turns  
  - Full stop  

- **USB Serial Protocol**
  - Python sends single-character commands to Arduino
  - Arduino controls motors + display

- **Fully Offline**
  - All voice processing handled by JarvisPipeline (Vosk + Ollama + pyttsx3)

- **Works on Small Devices**
  - Orange Pi
  - Raspberry Pi
  - Linux/macOS/Binbows

---

## 🧠 How It Works

### 1. Voice Logic (JarvisPipeline)
JarvisPipeline handles:
- Wake word detection  
- Speech-to-text  
- Local LLM  
- Text-to-speech  

JarvisBot simply listens for certain keywords like:

- “move forward”
- “turn left”
- “stop”
- “show thinking face”

and translates them to robot commands.

---

### 2. Python → Arduino Serial Commands

Python sends **single-character commands**:

| Command | Action |
|--------|--------|
| `F`    | Forward |
| `B`    | Backward |
| `L`    | Turn left |
| `R`    | Turn right |
| `S`    | Stop motors |
| `O`    | Blinking face |
| `T`    | Thinking face |

Example in Python:

```python
arduino.write(b'F')   # move forward
arduino.write(b'T')   # switch to thinking face
```

---

### 3. Arduino Controls Motors + OLED

The Arduino sketch:
- drives motors using L298N
- draws faces on the SSD1306 OLED
- automatically blinks when idle
- switches to thinking face when instructed

---

## ⚙️ Requirements

### Hardware
- Arduino Uno/Nano/Mega
- L298N motor driver
- 2× DC motors
- SSD1306 OLED (128×64 I2C)
- USB cable for serial
- Separate battery for motors

### Software
- Python 3.11+
- JarvisPipeline installed
- Arduino IDE
- Python lib:

```bash
pip install pyserial
```

---

## ▶️ How to Run JarvisBot

### **1. Flash the Arduino**

Upload the provided `JarvisBot.ino` sketch to your Arduino.

### **2. Connect the Arduino**

Use USB (appears as `/dev/ttyUSB0` or COM ports on Binbows).

### **3. Start JarvisPipeline**

Runs the voice assistant:

```bash
python jarvis_pipeline.py
```

### **4. Run JarvisBot**

Controls motors & face:

```bash
python jarvisbot.py
```

### **5. Speak to the robot**

- “Hey Jarvis”
- “Move forward”
- “Turn left”
- “Stop”
- “Jarvis, think”
- “Jarvis, blink”

---

## 📁 Project Structure

Recommended GitHub layout:

```
JarvisBot/
│
├── arduino/
│   └── JarvisBot.ino        # The Arduino robot sketch
│
├── jarvisbot.py             # Python script controlling robot via serial
│
├── serial_commands.md       # Documentation for robot commands
│
├── README.md                # (this file)
│
└── LICENSE                  # Optional but recommended
```

### Optional folders:

```
examples/
  ├── test_motors.py
  └── test_face.py

assets/
  └── wiring-diagram.png
```

---

## 🌱 Future Improvements

- Add ultrasonic sensor for obstacle detection  
- Servo head movement  
- Wheel encoders  
- Emotional expressions  
- Sound effects  

---

## 📌 Notes

- JarvisBot requires **JarvisPipeline** running locally.
- Motors must NOT be powered from Arduino 5V.
- Protocol is simple and easily expandable.
