"""
DC Motor Temperature Monitor - Webcam OCR Method
Experiment 3 - Applied Science Coursework

Uses a webcam pointed at a multimeter to read resistance values via OCR,
then converts them to temperature using calibration data from experiment 2.

Requirements:
    pip install opencv-python pytesseract
    Install Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki
"""

import cv2
import pytesseract
import time
import re
import sys
import numpy as np



OVERHEAT_TEMP = 24      
READ_INTERVAL = 2     


pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


CALIBRATION_POINTS = [
    (0.023, 20),
    (0.018, 40),
    (0.014, 60),
    (0.011, 80),
]



def find_usb_camera():
    """
    Scan camera indices starting from 1 (skipping the built-in at 0)
    and return the first USB camera found.
    Uses DirectShow backend (CAP_DSHOW) to avoid Windows MSMF errors.
    Falls back to index 0 if nothing else is available.
    """
    print("Searching for USB camera...")
    for index in range(1, 5):
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if cap.isOpened():
            ret, _ = cap.read()
            cap.release()
            if ret:
                print(f"USB camera found at index {index}.")
                return index, cv2.CAP_DSHOW
    print("No USB camera found — falling back to built-in webcam (index 0).")
    return 0, cv2.CAP_DSHOW


def select_roi(cap):
    """Open a preview window so the user can draw a box around the multimeter display."""
    print("A camera preview will open.")
    print("Draw a box around the multimeter display, then press ENTER or SPACE.")
    print("Press C to cancel.\n")

    ret, frame = cap.read()
    if not ret:
        print("ERROR: Could not read from camera.")
        sys.exit(1)

    roi = cv2.selectROI("Draw box around multimeter display", frame, fromCenter=False, showCrosshair=True)
    cv2.destroyAllWindows()
    return roi


def preprocess_image(frame, roi):
    """Crop the multimeter display region and clean it up for OCR."""
    x, y, w, h = roi
    cropped = frame[y:y + h, x:x + w]

 
    grey = cv2.cvtColor(cropped, cv2.COLOR_BGR2GRAY)

  
    _, thresh = cv2.threshold(grey, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

   
    if cv2.countNonZero(thresh) < thresh.size * 0.3:
        thresh = cv2.bitwise_not(thresh)

   
    kernel = np.ones((2, 2), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)

 
    scaled = cv2.resize(thresh, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)


    padded = cv2.copyMakeBorder(scaled, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)

    return padded


def read_resistance_from_image(image, debug=True):
    """
    Use Tesseract OCR to read the resistance value from the preprocessed image.
    Multimeter is on 2M range, so it displays values like 0.022 (in megaohms).
    Returns resistance in megaohms, or None if the read failed.
    """
   
    if debug:
        cv2.imwrite(r"C:\science\debug_frame.png", image)

 
    config = '--psm 7 -c tessedit_char_whitelist=0123456789. '
    text = pytesseract.image_to_string(image, config=config).strip()

    if debug:
        print(f"  [DEBUG] Tesseract raw output: '{text}'")

  
    text = re.sub(r'[^0-9]', '', text)

    if debug:
        print(f"  [DEBUG] Digits only: '{text}'")

   
    if len(text) < 3:
        return None
    digits = text[-3:]
    value = int(digits) / 1000

    if debug:
        print(f"  [DEBUG] Parsed value: {value}")

   
    if not (0.001 <= value <= 2.0):
        print(f"  [DEBUG] Value {value} failed sanity check (must be 0.001–2.0)")
        return None

    return value


def resistance_to_temperature(resistance):
    """
    Convert resistance to temperature using linear interpolation
    between the calibration points recorded in experiment 2.
    """
 
    points = sorted(CALIBRATION_POINTS, key=lambda x: x[0], reverse=True)

   
    if resistance >= points[0][0]:
        return points[0][1]
    if resistance <= points[-1][0]:
        return points[-1][1]


    for i in range(len(points) - 1):
        r_high, t_low = points[i]
        r_low, t_high = points[i + 1]
        if r_low <= resistance <= r_high:
            ratio = (r_high - resistance) / (r_high - r_low)
            temperature = t_low + ratio * (t_high - t_low)
            return round(temperature, 1)

    return None


def print_status(resistance, temperature, overheating, elapsed):
    """Print a formatted status update to the console."""
    print(f"\nTime elapsed : {elapsed:.0f}s")
    print("-" * 40)
    print(f"Resistance   : {resistance:.4f} MΩ")
    print(f"Temperature  : {temperature}°C")
    if overheating:
        print(f"*** OVERHEATING — {OVERHEAT_TEMP}°C threshold reached ***")
    else:
        print("Status       : Normal")
    print("-" * 40)


def main():
    print("=" * 40)
    print("  DC Motor Temperature Monitor")
    print("  Experiment 3 - Applied Science")
    print("  (Webcam OCR Method)")
    print("=" * 40)
    print(f"Overheat threshold : {OVERHEAT_TEMP}°C")
    print(f"Reading interval   : every {READ_INTERVAL}s")
    print("Press Ctrl+C to stop\n")


    camera_index, backend = find_usb_camera()
    cap = cv2.VideoCapture(camera_index, backend)
    if not cap.isOpened():
        print(f"ERROR: Could not open camera (index {camera_index}).")
        sys.exit(1)


    roi = select_roi(cap)
    if roi == (0, 0, 0, 0):
        print("No region selected. Exiting.")
        cap.release()
        sys.exit(1)

    print("\nMonitoring started. Keep the camera steady and pointed at the display.\n")

    start_time = time.time()
    overheating_detected = False
    failed_reads = 0

    try:
        while True:
            elapsed = time.time() - start_time

            ret, frame = cap.read()
            if not ret:
                print("ERROR: Lost camera feed.")
                break

            processed = preprocess_image(frame, roi)
            resistance = read_resistance_from_image(processed, debug=False)

            if resistance is None:
                failed_reads += 1
                if failed_reads == 5:
                    print("Adjust the camera.")
                time.sleep(READ_INTERVAL)
                continue

            failed_reads = 0

            # Convert to temperature
            temperature = resistance_to_temperature(resistance)
            if temperature is None:
                time.sleep(READ_INTERVAL)
                continue

            overheating = temperature >= OVERHEAT_TEMP
            print_status(resistance, temperature, overheating, elapsed)

            # Record the first time overheating is detected
            if overheating and not overheating_detected:
                overheating_detected = True
                print(f"\n>>> Motor reached {OVERHEAT_TEMP}°C after {elapsed:.0f} seconds <<<\n")

            time.sleep(READ_INTERVAL)

    except KeyboardInterrupt:
        print("\nMonitoring stopped.")
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
