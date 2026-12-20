# ESP32-CAM Resistor Colour Band Reader

An automated resistor colour-band recognition system using **ESP32-CAM, Python, OpenCV and Computer Vision** to identify resistor colour bands and calculate resistance values and tolerance.

## Project Overview

This project aims to simplify resistor identification by combining an ESP32-CAM module with a Python-based image-processing application.

The ESP32-CAM captures images of a resistor and transmits them over Wi-Fi. Python processes the received images using OpenCV to detect colour bands, classify their colours and calculate the corresponding resistance value.

The system supports 3-band, 4-band and 5-band resistor decoding.

## Key Features

- Live video streaming using ESP32-CAM.
- Photograph capture through an HTTP endpoint.
- Automatic resistor colour identification.
- 3-band, 4-band and 5-band resistor decoding.
- Resistance calculation in Ohms, kOhms and MOhms.
- Resistor tolerance identification.
- Region of Interest (ROI) selection.
- Multi-frame voting for more stable readings.
- HSV-based colour classification.
- Debug mode for colour calibration.

## System Architecture

```text
       ESP32-CAM
           |
      Image Capture
           |
       Wi-Fi Network
           |
      HTTP / MJPEG
           |
     Python Application
           |
     OpenCV Processing
           |
    Resistor Band Detection
           |
     Colour Classification
           |
      Band Decoding
           |
   Resistance Calculation
           |
      Final Output
```

## Hardware Requirements

| Component | Purpose |
|---|---|
| ESP32-CAM AI-Thinker | Image capture |
| Camera module | Resistor imaging |
| Wi-Fi connection | Image transmission |
| Computer / Laptop | Image processing |
| Resistor | Test component |
| Stable power supply | ESP32-CAM operation |

## Software Requirements

- Arduino IDE
- Python 3
- OpenCV
- NumPy
- ESP32 Board Support Package

## Project Structure

```text
esp32cam-resistor-colour-band-reader/
│
├── ESP32_CAM/
│   └── esp32_camera.ino
│
├── Python_Resistor_Reader/
│   ├── resistor.py
│   └── requirements.txt
│
└── README.md
```

## Installation and Setup

### 1. Configure ESP32-CAM

1. Open `esp32_camera.ino` in Arduino IDE.
2. Select the AI Thinker ESP32-CAM board.
3. Enter your 2.4 GHz Wi-Fi credentials.
4. Upload the program.
5. Open the Serial Monitor at 115200 baud.
6. Note the IP address displayed after Wi-Fi connection.

### 2. Install Python Dependencies

Navigate to the Python project directory and run:

```bash
pip install -r requirements.txt
```

### 3. Start the Application

**Live video mode:**

```bash
python resistor.py http://ESP32_IP:81/stream
```

**Photograph mode:**

```bash
python resistor.py http://ESP32_IP/capture
```

**Local image mode:**

```bash
python resistor.py photo.jpg
```

Replace `ESP32_IP` with the IP address displayed in the Arduino Serial Monitor.

## Working Principle

### 1. Image Acquisition

The ESP32-CAM captures resistor images and provides them through HTTP endpoints.

- `/capture` provides a JPEG photograph.
- `/stream` provides a continuous MJPEG video stream.

### 2. Region of Interest Selection

The user selects the resistor body using a rectangular selection tool. This region is saved in `roi.json` for subsequent processing.

### 3. Image Processing

OpenCV processes the selected region.

The image is converted from BGR to LAB colour space to help distinguish resistor bands from the body colour.

### 4. Colour Classification

The detected band regions are converted into HSV colour values and compared with predefined reference colours.

### 5. Resistance Calculation

The identified colours are mapped to standard resistor colour codes.

The application calculates the resistance using the appropriate significant digits and multiplier.

### 6. Tolerance Identification

The final band is interpreted as the tolerance band for 4-band and 5-band resistors.

For 3-band resistors, the conventional default tolerance is ±20%.

## Resistor Colour Code Reference

| Colour | Digit | Multiplier |
|---|---:|---:|
| Black | 0 | ×1 |
| Brown | 1 | ×10 |
| Red | 2 | ×100 |
| Orange | 3 | ×1k |
| Yellow | 4 | ×10k |
| Green | 5 | ×100k |
| Blue | 6 | ×1M |
| Violet | 7 | ×10M |
| Grey | 8 | ×100M |
| White | 9 | ×1G |
| Gold | — | ×0.1 |
| Silver | — | ×0.01 |

## Application Controls

| Key | Function |
|---|---|
| R | Reselect resistor region |
| D | Display detected HSV values |
| Q | Exit application |
| ESC | Exit application |

## Technologies Used

- **Embedded Systems:** ESP32-CAM
- **Programming:** Arduino C++, Python
- **Computer Vision:** OpenCV
- **Numerical Processing:** NumPy
- **Communication:** Wi-Fi, HTTP and MJPEG
- **Image Processing:** BGR, LAB and HSV colour spaces

## Limitations

- Colour classification depends on lighting conditions.
- Incorrect camera positioning can affect band detection.
- Similar colours may be difficult to distinguish.
- HSV reference values may require calibration.
- The current algorithm uses simplified band segmentation.
- Actual resistor values should be verified using a digital multimeter.

## Future Improvements

- Improve automatic resistor body detection.
- Implement more robust colour segmentation.
- Add automatic orientation detection.
- Develop a graphical user interface.
- Support additional resistor configurations.
- Improve accuracy through controlled lighting and calibration.
- Add a digital multimeter comparison feature.

## Project Objective

To develop a low-cost computer-vision-based approach for identifying resistor colour bands and calculating resistance values using an ESP32-CAM and Python.

## Author

**Mohammed Suhail**


## Project Status

Prototype – Under Development

---

*This project is developed for educational purposes and practical exploration of embedded systems, electronics and computer vision.*
