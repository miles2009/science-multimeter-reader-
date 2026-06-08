# DC Motor Temperature Monitor
**Applied Science Coursework — Experiment 3**

## Overview
This project uses a webcam pointed at a multimeter to monitor the temperature of a DC motor in real time using a thermistor. When the motor reaches the overheating threshold, the script alerts the user.

## How it works
1. A thermistor is attached to the DC motor casing
2. The thermistor is connected to a multimeter set to the 2MΩ range
3. A webcam is pointed at the multimeter display
4. The Python script reads the resistance value from the display using OCR (Tesseract)
5. The resistance is converted to temperature using calibration data collected in Experiment 2
6. An overheating alert is triggered when the temperature exceeds the threshold

## Requirements
- Python 3
- Tesseract OCR — https://github.com/UB-Mannheim/tesseract/wiki

Install Python dependencies:
```
pip install opencv-python pytesseract
```

## How to run
```
cd path\to\project
python science.py
```

When the script starts, draw a box around the multimeter display. The script will then monitor the resistance and temperature in real time.

## Files
- `science.py` — main monitoring script
