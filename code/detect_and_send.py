"""WasteFlow - waste detection.

Reads the ESP32-CAM video stream, detects waste with a YOLO model, and sends
the detected class to the ESP32 over serial so the matching servo opens.

Command sent to the ESP32:
    "1" = organic, "2" = inorganic, "3" = hazardous (B3), "0" = nothing detected
"""
import sys

import cv2
import serial
from ultralytics import YOLO

# --- Settings (edit these for your setup) ---
MODEL_PATH = "pendeteksisampah.pt"
STREAM_URL = "http://192.168.4.102:81/stream"  # ESP32-CAM address
SERIAL_PORT = "COM3"  # port of the ESP32 that drives the servos
BAUD_RATE = 9600

CONFIDENCE = 0.3
FRAME_WIDTH, FRAME_HEIGHT = 640, 480
BRIGHTNESS_ALPHA, BRIGHTNESS_BETA = 1.2, 30  # contrast and brightness boost

# YOLO class id -> command for the ESP32
CLASS_TO_COMMAND = {0: "1", 1: "2", 2: "3"}  # 0 organic, 1 inorganic, 2 B3
NO_DETECTION = b"0"

BOX_COLOR = (0, 255, 0)


def draw_box(frame, box, label):
    """Draw a bounding box and its label on the frame."""
    x1, y1, x2, y2 = map(int, box.xyxy[0])
    cv2.rectangle(frame, (x1, y1), (x2, y2), BOX_COLOR, 2)
    cv2.putText(frame, label, (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, BOX_COLOR, 2)


def detect(model, frame):
    """Run YOLO on a frame, draw the boxes, and return the ESP32 command.

    Returns None when nothing was detected. If several objects are found,
    the last one wins.
    """
    command = None
    results = model.predict(source=frame, conf=CONFIDENCE, verbose=False)
    for result in results:
        for box in result.boxes:
            cls = int(box.cls[0])
            conf = float(box.conf[0])
            draw_box(frame, box, f"{model.names[cls]} {conf:.2f}")
            command = CLASS_TO_COMMAND.get(cls, command)
    return command


def main():
    model = YOLO(MODEL_PATH)

    cap = cv2.VideoCapture(STREAM_URL)
    if not cap.isOpened():
        print("Failed to open the ESP32-CAM stream!")
        sys.exit(1)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

    ser = serial.Serial(SERIAL_PORT, BAUD_RATE)

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                continue

            frame = cv2.convertScaleAbs(frame, alpha=BRIGHTNESS_ALPHA, beta=BRIGHTNESS_BETA)
            command = detect(model, frame)

            if command:
                ser.write(command.encode())
                print(f"Detected class command: {command}")
            else:
                ser.write(NO_DETECTION)

            cv2.imshow("Waste Detection", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        ser.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
