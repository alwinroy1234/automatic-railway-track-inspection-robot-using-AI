import cv2
import serial
import os
import csv
import time
from datetime import datetime
from ultralytics import YOLO
from cord import get_coordinates   # import GPS function

# --- CONFIGURATION ---
SERIAL_PORT = '/dev/ttyUSB0'
BAUD_RATE = 9600
LEFT_FOLDER  = "./captures/left"
RIGHT_FOLDER = "./captures/right"
MODEL_PATH   = "best.pt"
CONFIDENCE   = 0.25
CSV_PATH     = "./crack_log.csv"
OBSTACLE_LOG = "./obstacle_log.csv"

os.makedirs(LEFT_FOLDER,  exist_ok=True)
os.makedirs(RIGHT_FOLDER, exist_ok=True)

# --- CSV SETUP: write header only if file doesn't already exist ---
if not os.path.exists(CSV_PATH):
    with open(CSV_PATH, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "latitude", "longitude", "severity", "confidence", "lane", "filename"])

if not os.path.exists(OBSTACLE_LOG):
    with open(OBSTACLE_LOG, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "latitude", "longitude"])

# --- LOAD MODEL ---
print("Loading YOLO model...")
model = YOLO(MODEL_PATH)
print("Model loaded")


def log_to_csv(timestamp, latitude, longitude, severity, confidence, lane, filename):
    """Append one detection row to the CSV log."""
    with open(CSV_PATH, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, latitude, longitude, severity, f"{confidence:.4f}", lane, filename])


def log_obstacle(timestamp, latitude, longitude):
    """Append one obstacle event to the obstacle log."""
    with open(OBSTACLE_LOG, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, latitude, longitude])
    print(f"Obstacle logged → lat={latitude}, lon={longitude}")


def handle_obstacle():
    """Called when Arduino sends OBSTACLE signal."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    lat, lon = get_coordinates()
    log_obstacle(timestamp, lat, lon)
    print(f"[OBSTACLE DETECTED] Rover stopped. lat={lat}, lon={lon}")


def capture_image(camera_index, folder, lane):
    cap = cv2.VideoCapture(camera_index)
    time.sleep(0.5)

    ret, frame = cap.read()
    if not ret:
        print(f"Error: Could not access camera {camera_index}")
        cap.release()
        return

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]

    # --- Get fresh GPS coordinates for this capture ---
    lat, lon = get_coordinates()

    # YOLO prediction
    results = model.predict(frame, conf=CONFIDENCE, verbose=False)
    boxes   = results[0].boxes

    font            = cv2.FONT_HERSHEY_SIMPLEX
    annotated_frame = frame.copy()

    # --- Find the single best detection (highest confidence) ---
    best_conf = 0.0
    best_cls  = None

    if boxes is not None and len(boxes) > 0:
        for box in boxes:
            conf   = float(box.conf[0])
            cls_id = int(box.cls[0])
            if conf > best_conf:
                best_conf = conf
                best_cls  = cls_id

    # Determine severity from best detection only
    if best_cls is None or best_conf == 0.0:
        # No real detection — ignore
        severity  = "none"
        best_conf = 0.0
    elif best_cls == 1:
        # Minor crack: report at any confidence (same rule as major)
        severity = "minor"
    else:
        # Major crack (cls == 0): act on it at any confidence
        severity = "major"

    # Counts for filename
    major_count = 1 if severity == "major" else 0
    minor_count = 1 if severity == "minor" else 0

    # Display severity and confidence on image
    conf_pct = f"{best_conf * 100:.1f}%"
    if severity == "major":
        color = (0, 0, 255)
    elif severity == "minor":
        color = (0, 255, 255)
    else:
        color = (0, 200, 0)

    cv2.putText(annotated_frame, f"{severity.upper()}  {conf_pct}",
                (50, 120), font, 1.2, color, 3, cv2.LINE_AA)

    # Send serial command
    if severity == "major":
        ser.write(b'MAJOR\n')
        ser.write(b'C\n')
    elif severity == "minor":
        ser.write(b'MINOR\n')
    # "none" → no serial command, rover continues

    # Timestamp overlay
    cv2.putText(annotated_frame, timestamp,
                (10, 30), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)

    # GPS overlay
    gps_text = f"Lat: {lat}  Lon: {lon}"
    cv2.putText(annotated_frame, gps_text,
                (10, 60), font, 0.8, (255, 255, 255), 2, cv2.LINE_AA)

    # Save image
    filename = datetime.now().strftime("%H%M%S_%f") + f"_{severity}_m{minor_count}_M{major_count}.jpg"
    filepath = os.path.join(folder, filename)
    cv2.imwrite(filepath, annotated_frame)

    print(f"Saved: {filepath}  [{severity.upper()}  conf={conf_pct}]")

    # --- Log GPS + severity to CSV ---
    log_to_csv(timestamp, lat, lon, severity, best_conf, lane, filename)
    print(f"CSV logged → lat={lat}, lon={lon}, severity={severity}")

    cap.release()


# --- MAIN LOOP ---
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
    print("Listening for Arduino...")

    while True:
        if ser.in_waiting > 0:
            line = ser.readline().decode("utf-8").strip()

            if line == "OBSTACLE":
                print("Signal 'OBSTACLE' received → Front obstacle detected")
                handle_obstacle()

            elif line == "b":
                print("Signal 'b' received → Right Camera")
                capture_image(0, RIGHT_FOLDER, "right")

            elif line == "a":
                print("Signal 'a' received → Left Camera")
                capture_image(2, LEFT_FOLDER, "left")

except KeyboardInterrupt:
    print("Shutting down...")

finally:
    if "ser" in locals():
        ser.close()
