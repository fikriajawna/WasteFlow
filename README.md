# WasteFlow: The Future's Eco Show
An AI and IoT smart bin that detects waste with a camera, sorts it into **organic**, **inorganic**, and **hazardous (B3)** bins using servo motors, counts waste per category on a live dashboard, and includes a chatbot that teaches people how to sort waste.

Built by **Team RGF BAKSO** during a six-month competition.
 
![RGF BAKSO](photo/rgf-bakso.png)
 
## Problem and Goal
 
Indonesia is the second largest producer of plastic waste in the world, with about 3.2 million tons of plastic dumped into the ocean each year. According to SIPSN (Ministry of Environment and Forestry), **40.13%** of total waste generation in Indonesia in 2024 was improperly managed.
 
Waste is mixed at the moment it is thrown away, which makes recycling harder and hazardous waste (B3) more dangerous to handle.
 
**Goal:** sort waste automatically where it is thrown away, give collectors and policymakers data about what is being disposed of, and help the public learn how to sort correctly.
 
## Who Is It For
 
| User | What they get |
|------|---------------|
| Society (masyarakat) | Automatic sorting and a chatbot that explains waste categories |
| Street cleaners (petugas kebersihan) | Live waste counts per category on the dashboard |
| Policymakers | Data on the volume and type of waste to support policy |
 
## Features
 
- **AI waste detection** with a YOLO model on a live ESP32-CAM stream.
- **Automatic sorting**: a servo opens the bin that matches the detected class.
- **Waste counting**: ultrasonic sensors count items per category and send the totals to **Ubidots** every 30 seconds.
- **Educational chatbot**: ask "Is a used battery organic?" and get a category with a short reason.
 
## How It Works
 
```
ESP32-CAM --(video stream)--> Python + YOLO --(serial: 1/2/3)--> ESP32 --> Servo opens bin
                                                                    
Ultrasonic sensors (x3) --> ESP32 --(HTTP)--> Ubidots dashboard
 
Question --> Streamlit --> Chroma retrieval (SQLite waste data) --> Gemini --> Answer
```
 
1. The ESP32-CAM streams video to a computer running `detect_and_send.py`.
2. The YOLO model classifies each frame. Class `0` = organic, `1` = inorganic, `2` = B3.
3. The class is sent to the ESP32 as `1`, `2`, or `3` over a serial connection.
4. The servo code opens the matching servo to 75 degrees for 2 seconds, then closes it.
5. Three ultrasonic sensors detect waste entering each bin (distance under 10 cm) and count it.
6. Counts are sent to Ubidots every 30 seconds.
 
## Repository Structure 
| Name File | Purpose |
| --------------|---------|
| [detect_and_send.py](code/detect_and_send.py) | YOLO detection from the ESP32-CAM stream, sends the class to the ESP32 |
| [servo_control.ino](code/servo_control.ino) | Opens and closes the three servos |
| [ultrasonic_ubidots.ino](code/ultrasonic_ubidots.ino) | Counts waste and posts to Ubidots |
| [chatbot_app.py)](code/chatbot_app.py) | Streamlit chatbot with Gemini and RAG |
  
## Tech Stack
 - **Hardware:** ESP32, ESP32-CAM, 3 servo motors, 3 ultrasonic sensors
- **AI:** Python, YOLO (Ultralytics), OpenCV, PySerial
- **Firmware:** Arduino C++ (ESP32Servo, WiFi, HTTPClient)
- **Dashboard:** Ubidots (HTTP API)
- **Chatbot:** Streamlit, Google Gemini, LangChain, Chroma, FastEmbed (multilingual-e5-large), SQLite
 
## Getting Started

### 1. Clone

```bash
git clone https://github.com/fikriajawna/WasteFlow.git
cd WasteFlow
```

### 2. Add your own credentials

Never commit real keys to a public repository.

- `ultrasonic_ubidots.ino`: replace `YOUR_WIFI_NAME`, `YOUR_WIFI_PASSWORD` and `YOUR_UBIDOTS_TOKEN` at the top of the file.
- `chatbot_app.py`: set the environment variable `GOOGLE_API_KEY` to your Gemini API key.

### 3. Upload the firmware

1. Open `servo_control.ino` in Arduino IDE (it will offer to move it into a folder of the same name) and upload it to the ESP32 that drives the servos (pins 13, 12, 14).
2. Do the same for `ultrasonic_ubidots.ino` on a second ESP32 (the pins overlap with the servo sketch, so use two boards).
3. Flash the ESP32-CAM with a camera streaming sketch and note its stream URL.

### 4. Run the detection

```bash
pip install ultralytics opencv-python pyserial
python detect_and_send.py
```

Edit `STREAM_URL` and `SERIAL_PORT` at the top of the file to match your setup. Press `q` in the video window to quit.

### 5. Run the chatbot

```bash
pip install streamlit google-generativeai langchain langchain-community chromadb fastembed
streamlit run chatbot_app.py
```

## Screenshots
### Prototype
![WasteFlow Prototype](photo/prototype.png)
### YOLO Detection
![YOLO Detection](photo/yolo-detect.png)
### Ubidots Dashboard
![Ubidots Dashboard](photo/ubidots.png)
### Chatbot
![Chatbot Interface](photo/chatbot.png)
![Chatbot Answer Example](photo/answer-chatbot.png)
 
## Team and Roles
 **Team RGF BAKSO** (4 members): Razan, Raivand, Riri (ME! ><), Nana.
 | Member | Role |
|--------|------|
| Riri | Visual designer. Led user and problem research; created all visual design and the pitch deck. |
| Razan | Hardware, Firmware, and AI model |
| Raivand | Hardware and Firmware |
| Nana | Visual designer and video editor |
 
## Challenges and Lessons
- **Hardest problem:** on the Stage 4 deadline day, the laptop of our coding teammate failed while still plugged into power and connected to the ESP32. One ESP32 burned and could no longer be used, and the live demo had not been recorded yet.
- **How we solved it:** we submitted the demo using a video of our working prototype.
- **Lesson:** every day counts. Record the demo early, keep backups and a spare ESP32, make sure more than one person can run the system, and stay focused.
 
## Future Improvements
 - Full-bin alerts for street cleaners using the sensor data.
- More waste categories and a larger training dataset.
- Move all API keys and passwords to environment variables.
- Keep a spare ESP32 and a backup of all code and demo recordings.
