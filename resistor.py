
"""
ESP32-CAM Resistor Colour Band Reader

Features:
- Live video and photograph processing
- Resistor colour identification
- 3, 4 and 5 band decoding
- Resistance and tolerance calculation
- Region of Interest selection
- Multi-frame result stabilization

Usage:
Live:  python resistor.py http://192.168.x.x:81/stream
Photo: python resistor.py http://192.168.x.x/capture
File:  python resistor.py photo.jpg

Controls:
R = Select ROI again
D = Display HSV calibration values
Q = Quit
"""

import sys
import json
import os
import time
import urllib.request

from collections import deque, Counter

import cv2
import numpy as np


# Reference colours in OpenCV HSV format
# H: 0-179, S: 0-255, V: 0-255

REF = {
    "black":  (0, 0, 25),
    "brown":  (10, 150, 90),
    "red":    (175, 200, 170),
    "orange": (12, 220, 235),
    "yellow": (28, 200, 235),
    "green":  (60, 150, 120),
    "blue":   (105, 170, 150),
    "violet": (135, 100, 120),
    "grey":   (0, 0, 120),
    "white":  (0, 0, 235),
    "gold":   (22, 140, 170),
    "silver": (0, 0, 175),
}


# Colour-to-digit conversion
DIGIT = {
    "black": 0,
    "brown": 1,
    "red": 2,
    "orange": 3,
    "yellow": 4,
    "green": 5,
    "blue": 6,
    "violet": 7,
    "grey": 8,
    "white": 9,
}


# Multiplication factors
MULT = {
    **{k: 10 ** v for k, v in DIGIT.items()},
    "gold": 0.1,
    "silver": 0.01,
}


# Tolerance percentages
TOL = {
    "brown": 1,
    "red": 2,
    "green": 0.5,
    "blue": 0.25,
    "violet": 0.1,
    "grey": 0.05,
    "gold": 5,
    "silver": 10,
}


EDGE_THRESHOLD = 18
MIN_BAND_WIDTH = 3


# Read image from URL or local file
def grab(src):

    if src.lower().startswith("http"):

        data = urllib.request.urlopen(
            src,
            timeout=8
        ).read()

        return cv2.imdecode(
            np.frombuffer(data, np.uint8),
            cv2.IMREAD_COLOR
        )

    return cv2.imread(src)


# Identify the nearest reference colour
def nearest_color(hsv):

    h, s, v = [float(x) for x in hsv]

    best = None
    best_d = 1e9

    for name, (rh, rs, rv) in REF.items():

        dh = min(abs(h - rh), 180 - abs(h - rh))

        hue_weight = min(s, rs) / 255.0

        d = np.sqrt(
            (dh * 2.0 * hue_weight) ** 2
            + (0.6 * (s - rs)) ** 2
            + (0.8 * (v - rv)) ** 2
        )

        if d < best_d:
            best = name
            best_d = d

    return best


# Detect resistor bands from the selected image region
def find_bands(roi, debug=False):

    h, w = roi.shape[:2]

    y0 = max(0, h // 2 - 2)
    y1 = min(h, h // 2 + 3)

    strip = cv2.GaussianBlur(
        roi[y0:y1, :],
        (5, 5),
        0
    )

    # Convert image to LAB colour space
    lab = cv2.cvtColor(
        strip,
        cv2.COLOR_BGR2LAB
    ).astype(float)

    # Calculate average colour for every column
    col = lab.mean(axis=0)

    # Estimate resistor body colour
    body = np.median(col, axis=0)

    # Detect columns different from body colour
    is_band = (
        np.linalg.norm(col - body, axis=1)
        > EDGE_THRESHOLD
    )

    # Group neighbouring band pixels
    groups = []
    start = None

    for i, m in enumerate(is_band):

        if m and start is None:
            start = i

        elif not m and start is not None:
            groups.append((start, i))
            start = None

    if start is not None:
        groups.append((start, w))

    # Remove very narrow groups
    groups = [
        g for g in groups
        if g[1] - g[0] >= MIN_BAND_WIDTH
    ]

    bands = []

    for a, b in groups:

        q = (b - a) // 4

        seg = strip[
            :,
            a + q:max(a + q + 1, b - q)
        ]

        bgr = seg.reshape(-1, 3).mean(
            axis=0
        ).astype(np.uint8)

        hsv = cv2.cvtColor(
            bgr.reshape(1, 1, 3),
            cv2.COLOR_BGR2HSV
        )[0, 0]

        name = nearest_color(hsv)

        bands.append((name, a, b))

        if debug:

            print(
                f"Band x={a}-{b} "
                f"HSV={tuple(int(x) for x in hsv)} "
                f"-> {name}"
            )

    return bands


# Format resistance into suitable units
def fmt(ohms):

    if ohms >= 1e6:
        return f"{ohms / 1e6:g} MOhm"

    if ohms >= 1e3:
        return f"{ohms / 1e3:g} kOhm"

    return f"{ohms:g} Ohm"


# Decode resistor colour bands
def decode(names):

    names = list(names)

    # Gold and silver are usually tolerance bands
    if names and names[0] in ("gold", "silver"):
        names.reverse()

    n = len(names)

    if n not in (3, 4, 5):

        return None, (
            f"Found {n} bands, expected 3, 4 or 5"
        )

    try:

        if n == 5:

            digits = [
                DIGIT[x] for x in names[:3]
            ]

            value = (
                digits[0] * 100
                + digits[1] * 10
                + digits[2]
            ) * MULT[names[3]]

            tol = TOL.get(names[4])

        else:

            digits = [
                DIGIT[x] for x in names[:2]
            ]

            value = (
                digits[0] * 10
                + digits[1]
            ) * MULT[names[2]]

            tol = (
                TOL.get(names[3])
                if n == 4
                else 20
            )

    except KeyError:

        return None, (
            "Invalid colour sequence: "
            + ", ".join(names)
        )

    text = fmt(value)

    if tol is not None:
        text += f" +/-{tol:g}%"

    return text, ", ".join(names)


# Select resistor Region of Interest
def select_roi(img):

    print(
        "Drag a box around the resistor body only, "
        "then press ENTER."
    )

    r = cv2.selectROI(
        "Select resistor body",
        img,
        showCrosshair=False
    )

    cv2.destroyWindow("Select resistor body")

    x, y, w, h = [int(v) for v in r]

    if w == 0 or h == 0:
        sys.exit("No area selected.")

    with open("roi.json", "w") as f:
        json.dump([x, y, w, h], f)

    return x, y, w, h


# Open live video stream
def open_stream(src):

    if (
        src.lower().startswith("http")
        and "/capture" not in src
    ):

        cap = cv2.VideoCapture(src)

        cap.set(
            cv2.CAP_PROP_BUFFERSIZE,
            1
        )

        return cap

    return None


# Main application
def main():

    args = [
        a for a in sys.argv[1:]
        if not a.startswith("--")
    ]

    if not args:
        sys.exit(__doc__)

    src = args[0]

    cap = open_stream(src)

    # Obtain the next available frame
    def next_frame():

        if cap is not None:

            ok, frame = cap.read()

            return frame if ok else None

        return grab(src)

    img = None

    # Wait for the first camera frame
    for _ in range(50):

        img = next_frame()

        if img is not None:
            break

        time.sleep(0.2)

    if img is None:

        sys.exit(
            "Could not get image. "
            "Check the URL and Wi-Fi connection."
        )

    # Select ROI if required
    if (
        "--reselect" in sys.argv
        or not os.path.exists("roi.json")
    ):

        select_roi(img)

    with open("roi.json") as f:
        x, y, w, h = json.load(f)

    # Store recent readings for stabilization
    recent = deque(maxlen=7)

    last_printed = None

    while True:

        img = next_frame()

        if img is None:
            time.sleep(0.05)
            continue

        # Extract resistor region
        roi = img[y:y + h, x:x + w]

        bands = find_bands(roi)

        result, detail = decode(
            [b[0] for b in bands]
        )

        recent.append(
            result if result else "No reading"
        )

        stable = Counter(
            recent
        ).most_common(1)[0][0]

        # Print stable reading
        if (
            stable != last_printed
            and len(recent) == recent.maxlen
        ):

            print(
                f"Value: {stable} "
                f"(Bands: {detail})"
            )

            last_printed = stable

        # Display detected bands
        show = img.copy()

        cv2.rectangle(
            show,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),
            2
        )

        for name, a, b in bands:

            cx = x + (a + b) // 2

            cv2.line(
                show,
                (cx, y),
                (cx, y + h),
                (255, 0, 255),
                1
            )

            cv2.putText(
                show,
                name,
                (cx - 15, max(15, y - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (255, 0, 255),
                1
            )

        cv2.putText(
            show,
            stable,
            (10, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (0, 0, 255),
            2
        )

        cv2.imshow(
            "Resistor Reader (R=ROI, D=Debug, Q=Quit)",
            show
        )

        k = cv2.waitKey(1) & 0xFF

        if k in (ord("q"), 27):
            break

        if k == ord("r"):

            x, y, w, h = select_roi(img)

            recent.clear()

        if k == ord("d"):

            print("Band colours:")

            find_bands(
                roi,
                debug=True
            )

    if cap is not None:
        cap.release()

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
