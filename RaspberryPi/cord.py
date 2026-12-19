import serial
import pynmea2
import time

GPS_PORT = '/dev/ttyAMA0'
GPS_BAUD = 9600

# Fallback coordinates (used when GPS has no fix)
FALLBACK_LAT = 10.028084
FALLBACK_LON = 76.328142

GPS_TIMEOUT_SEC = 3  # Maximum total time to wait for a GPS fix

def get_coordinates():
    """Read from NEO-6M and return (lat, lon).
    Falls back to hardcoded coordinates if no fix within GPS_TIMEOUT_SEC."""
    deadline = time.time() + GPS_TIMEOUT_SEC
    try:
        with serial.Serial(GPS_PORT, GPS_BAUD, timeout=0.5) as gps:
            while time.time() < deadline:
                line = gps.readline().decode('ascii', errors='replace').strip()
                if not line:
                    continue
                if line.startswith('$GPRMC') or line.startswith('$GNRMC'):
                    try:
                        msg = pynmea2.parse(line)
                        if msg.status == 'A':
                            return float(msg.latitude), float(msg.longitude)
                    except pynmea2.ParseError:
                        continue
    except Exception as e:
        print(f"GPS error: {e}")

    print("GPS: no fix yet, using fallback coordinates")
    return FALLBACK_LAT, FALLBACK_LON
