from flask import Flask, render_template, jsonify, send_from_directory, request, send_file
import os
import glob
import re
import csv
import io
import serial
from datetime import datetime

app = Flask(__name__)

LEFT_FOLDER   = "./captures/left"
RIGHT_FOLDER  = "./captures/right"
CSV_PATH      = "./crack_log.csv"
OBSTACLE_LOG  = "./obstacle_log.csv"

# --- SERIAL ---
try:
    ser = serial.Serial('/dev/ttyUSB0', 9600, timeout=1)
except Exception as e:
    print(f"Warning: Could not open serial port: {e}")
    ser = None

os.makedirs(LEFT_FOLDER,  exist_ok=True)
os.makedirs(RIGHT_FOLDER, exist_ok=True)


def parse_filename(filename):
    name = filename.rsplit('.', 1)[0]
    m = re.match(r'^(\d{6})_(\d+)_(none|minor|major)_m(\d+)_M(\d+)$', name)
    if m:
        time_part   = m.group(1)
        micro_part  = m.group(2)
        severity    = m.group(3)
        minor_count = int(m.group(4))
        major_count = int(m.group(5))
        try:
            dt = datetime.strptime(time_part + micro_part[:6].ljust(6,'0'), "%H%M%S%f")
            sort_key     = dt.timestamp()
            display_time = dt.strftime("%H:%M:%S") + '.' + micro_part[:3]
        except:
            sort_key     = 0
            display_time = time_part
    else:
        m2 = re.match(r'^(\d{6})_(\d+)', name)
        severity    = "unknown"
        minor_count = 0
        major_count = 0
        if m2:
            try:
                dt = datetime.strptime(m2.group(1) + m2.group(2)[:6].ljust(6,'0'), "%H%M%S%f")
                sort_key     = dt.timestamp()
                display_time = dt.strftime("%H:%M:%S") + '.' + m2.group(2)[:3]
            except:
                sort_key     = 0
                display_time = name
        else:
            sort_key     = 0
            display_time = name

    return display_time, sort_key, severity, minor_count, major_count


def get_images(folder, lane):
    images = []
    if not os.path.exists(folder):
        return images
    for ext in ["*.jpg", "*.jpeg", "*.png"]:
        for filepath in glob.glob(os.path.join(folder, ext)):
            filename = os.path.basename(filepath)
            display_time, sort_key, severity, minor_count, major_count = parse_filename(filename)
            images.append({
                "filename":     filename,
                "lane":         lane,
                "display_time": display_time,
                "sort_key":     sort_key,
                "severity":     severity,
                "minor":        minor_count,
                "major":        major_count,
            })
    return images


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/images")
def api_images():
    sort_by     = request.args.get("sort",     "time")
    lane_filter = request.args.get("lane",     "all")
    sev_filter  = request.args.get("severity", "all")

    left_images  = get_images(LEFT_FOLDER,  "left")
    right_images = get_images(RIGHT_FOLDER, "right")
    all_flat     = left_images + right_images

    # Apply lane filter
    if lane_filter == "left":
        filtered = list(left_images)
    elif lane_filter == "right":
        filtered = list(right_images)
    else:
        filtered = list(all_flat)

    # Apply severity filter
    if sev_filter != "all":
        filtered = [i for i in filtered if i["severity"] == sev_filter]

    # Sort
    if sort_by == "time":
        filtered.sort(key=lambda x: x["sort_key"], reverse=True)
    elif sort_by == "time_asc":
        filtered.sort(key=lambda x: x["sort_key"])
    elif sort_by == "severity":
        order = {"major": 0, "minor": 1, "none": 2, "unknown": 3}
        filtered.sort(key=lambda x: order.get(x["severity"], 9))
    elif sort_by == "lane":
        filtered.sort(key=lambda x: (x["lane"], x["sort_key"]))

    # Counts always from unfiltered totals
    counts = {
        "total": len(all_flat),
        "left":  len(left_images),
        "right": len(right_images),
        "major": sum(1 for i in all_flat if i["severity"] == "major"),
        "minor": sum(1 for i in all_flat if i["severity"] == "minor"),
    }

    for img in filtered:
        del img["sort_key"]

    return jsonify({"images": filtered, **counts})


# ── MAP ENDPOINTS ──────────────────────────────────────────────

@app.route("/api/map")
def api_map():
    """Return all GPS-tagged crack detections from the CSV log."""
    points = []
    if not os.path.exists(CSV_PATH):
        return jsonify({"points": points})

    with open(CSV_PATH, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                lat = float(row["latitude"])
                lon = float(row["longitude"])
            except (ValueError, KeyError):
                continue

            if lat == 0.0 and lon == 0.0:
                continue

            points.append({
                "lat":        lat,
                "lon":        lon,
                "severity":   row.get("severity", "unknown"),
                "confidence": row.get("confidence", ""),
                "timestamp":  row.get("timestamp", ""),
                "lane":       row.get("lane", ""),
                "filename":   row.get("filename", ""),
            })

    return jsonify({"points": points, "total": len(points)})


@app.route("/api/map/export")
def api_map_export():
    """Download the raw crack_log.csv file."""
    if not os.path.exists(CSV_PATH):
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["timestamp", "latitude", "longitude", "severity", "confidence", "lane", "filename"])
        output.seek(0)
        return send_file(
            io.BytesIO(output.read().encode()),
            mimetype="text/csv",
            as_attachment=True,
            download_name="crack_log.csv"
        )
    return send_file(
        os.path.abspath(CSV_PATH),
        mimetype="text/csv",
        as_attachment=True,
        download_name="crack_log.csv"
    )


# ── OBSTACLE ENDPOINTS ─────────────────────────────────────────

@app.route("/api/obstacles")
def api_obstacles():
    """Return all GPS-tagged obstacle detections from the obstacle log."""
    points = []
    if not os.path.exists(OBSTACLE_LOG):
        return jsonify({"points": points, "total": 0})

    with open(OBSTACLE_LOG, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                lat = float(row["latitude"])
                lon = float(row["longitude"])
            except (ValueError, KeyError):
                continue

            if lat == 0.0 and lon == 0.0:
                continue

            points.append({
                "lat":       lat,
                "lon":       lon,
                "timestamp": row.get("timestamp", ""),
            })

    return jsonify({"points": points, "total": len(points)})


@app.route("/api/obstacles/latest")
def api_obstacles_latest():
    """Return the most recent obstacle event (used for live alert in UI)."""
    if not os.path.exists(OBSTACLE_LOG):
        return jsonify({"obstacle": None})

    last_row = None
    with open(OBSTACLE_LOG, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            last_row = row

    if last_row is None:
        return jsonify({"obstacle": None})

    return jsonify({
        "obstacle": {
            "timestamp": last_row.get("timestamp", ""),
            "latitude":  last_row.get("latitude",  ""),
            "longitude": last_row.get("longitude", ""),
        }
    })


# ── EXISTING ENDPOINTS ─────────────────────────────────────────

@app.route("/api/clear", methods=["POST"])
def clear_images():
    deleted = 0
    for folder in [LEFT_FOLDER, RIGHT_FOLDER]:
        if os.path.exists(folder):
            for ext in ["*.jpg", "*.jpeg", "*.png"]:
                for filepath in glob.glob(os.path.join(folder, ext)):
                    try:
                        os.remove(filepath)
                        deleted += 1
                    except Exception as e:
                        print(f"Could not delete {filepath}: {e}")

    # Clear the GPS crack log
    if os.path.exists(CSV_PATH):
        try:
            with open(CSV_PATH, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "latitude", "longitude",
                                  "severity", "confidence", "lane", "filename"])
            print("GPS log cleared.")
        except Exception as e:
            print(f"Could not clear CSV: {e}")

    # Clear the obstacle log
    if os.path.exists(OBSTACLE_LOG):
        try:
            with open(OBSTACLE_LOG, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "latitude", "longitude"])
            print("Obstacle log cleared.")
        except Exception as e:
            print(f"Could not clear obstacle log: {e}")

    return jsonify({"status": "ok", "deleted": deleted})


@app.route("/api/motor/stop", methods=["POST"])
def motor_stop():
    if ser:
        ser.write(b'X\n')
        return jsonify({"status": "stopped"})
    return jsonify({"status": "error", "message": "Serial not available"}), 500


@app.route("/api/motor/start", methods=["POST"])
def motor_start():
    if ser:
        ser.write(b'S\n')
        return jsonify({"status": "started"})
    return jsonify({"status": "error", "message": "Serial not available"}), 500


@app.route("/api/motor/speed", methods=["POST"])
def motor_speed():
    data = request.get_json(silent=True) or {}
    try:
        pwm = int(data.get("pwm", -1))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Invalid PWM value"}), 400
    if pwm < 0 or pwm > 255:
        return jsonify({"status": "error", "message": "PWM must be 0–255"}), 400
    if ser:
        cmd = f"P{pwm}\n".encode()
        ser.write(cmd)
        return jsonify({"status": "ok", "pwm": pwm})
    return jsonify({"status": "error", "message": "Serial not available"}), 500


@app.route("/api/motor/revspeed", methods=["POST"])
def motor_revspeed():
    data = request.get_json(silent=True) or {}
    try:
        pwm = int(data.get("pwm", -1))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Invalid PWM value"}), 400
    if pwm < 0 or pwm > 255:
        return jsonify({"status": "error", "message": "PWM must be 0–255"}), 400
    if ser:
        ser.write(f"R{pwm}\n".encode())
        return jsonify({"status": "ok", "pwm": pwm})
    return jsonify({"status": "error", "message": "Serial not available"}), 500


@app.route("/api/motor/delay", methods=["POST"])
def motor_delay():
    """Set backwardDelay (prefix 'B') or resumeDelay (prefix 'D') on the Arduino."""
    data = request.get_json(silent=True) or {}
    prefix = data.get("prefix", "")
    if prefix not in ("B", "D"):
        return jsonify({"status": "error", "message": "prefix must be B or D"}), 400
    try:
        value = int(data.get("value", -1))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Invalid value"}), 400
    if value < 0 or value > 5000:
        return jsonify({"status": "error", "message": "Value must be 0–5000 ms"}), 400
    if ser:
        cmd = f"{prefix}{value}\n".encode()
        ser.write(cmd)
        return jsonify({"status": "ok", "prefix": prefix, "value": value})
    return jsonify({"status": "error", "message": "Serial not available"}), 500


@app.route("/captures/<path:filename>")
def serve_image(filename):
    return send_from_directory(os.path.abspath("./captures"), filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
