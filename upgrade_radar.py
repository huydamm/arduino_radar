import time
import math
from collections import deque

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import serial

PORT = "COM7"         
BAUD = 115200          
MAX_CM = 200
TRAIL_SECONDS = 1.5
READ_LINES_PER_FRAME = 300
FPS = 30

ser = serial.Serial(PORT, BAUD, timeout=0.02)
time.sleep(1.2)  

blips = deque()  
latest_theta = 0.0
latest_dist = -1.0

last_debug = time.time()

def parse_line(line: str):
    line = line.strip()
    if not line:
        return None
    parts = line.split(",")
    if len(parts) != 2:
        return None
    try:
        a = int(parts[0].strip())
        d = float(parts[1].strip())
        return a, d
    except ValueError:
        return None

def angle_to_theta(angle_deg: int) -> float:
    # Servo gives 0..180. Use that directly as polar angle 0..pi.
    return math.radians(angle_deg)

# ---- Plot ----
fig = plt.figure(figsize=(7.8, 5.8))
ax = plt.subplot(111, polar=True)

ax.set_theta_zero_location("W")   # 0° at left
ax.set_theta_direction(-1)        # clockwise
ax.set_thetamin(0)                # show 0..180 only
ax.set_thetamax(180)
ax.set_rlim(0, MAX_CM)
ax.grid(True)

sweep_line, = ax.plot([], [], linewidth=2)
wedge_line, = ax.plot([], [], linewidth=10, alpha=0.08)
blip_scatter = ax.scatter([], [], s=[])

def update(frame):
    global latest_theta, latest_dist, last_debug

    now = time.time()

    # Read serial burst
    got_any = False
    for _ in range(READ_LINES_PER_FRAME):
        raw = ser.readline()
        if not raw:
            break
        text = raw.decode("utf-8", errors="ignore")
        parsed = parse_line(text)
        if not parsed:
            continue

        angle_deg, dist_cm = parsed
        if angle_deg < 0 or angle_deg > 180:
            continue

        latest_theta = angle_to_theta(angle_deg)
        latest_dist = dist_cm
        got_any = True

        # Only add a blip if distance is valid
        if 0 < dist_cm <= MAX_CM:
            blips.append((now, latest_theta, dist_cm))

    # Drop old blips
    cutoff = now - TRAIL_SECONDS
    while blips and blips[0][0] < cutoff:
        blips.popleft()

    # Debug once per second (shows what we're receiving)
    if now - last_debug > 1.0:
        print(f"latest: angle(rad)={latest_theta:.2f}, dist={latest_dist}  blips={len(blips)}")
        last_debug = now

    # Sweep line
    sweep_line.set_data([latest_theta, latest_theta], [0, MAX_CM])
    wedge_line.set_data([latest_theta, latest_theta], [0, MAX_CM])

    # Blips with fade
    if blips:
        ts = np.array([b[0] for b in blips])
        th = np.array([b[1] for b in blips])
        rr = np.array([b[2] for b in blips])

        ages = now - ts
        alpha = np.clip(1.0 - (ages / TRAIL_SECONDS), 0.0, 1.0)

        sizes = 30 + (1.0 - rr / MAX_CM) * 70
        sizes = np.clip(sizes, 20, 110)

        offsets = np.c_[th, rr]
        blip_scatter.set_offsets(offsets)
        blip_scatter.set_sizes(sizes)

        # Bright green RGBA with per-point alpha
        colors = np.zeros((len(alpha), 4))
        colors[:, 1] = 1.0   # G
        colors[:, 3] = alpha
        blip_scatter.set_facecolors(colors)
        blip_scatter.set_edgecolors(colors)
    else:
        blip_scatter.set_offsets(np.empty((0, 2)))
        blip_scatter.set_sizes([])
        blip_scatter.set_facecolors([])
        blip_scatter.set_edgecolors([])

    return sweep_line, wedge_line, blip_scatter

def on_close(event):
    try:
        ser.close()
    except Exception:
        pass

fig.canvas.mpl_connect("close_event", on_close)
ani = FuncAnimation(fig, update, interval=int(1000 / FPS), blit=False)
plt.title("Ultrasonic Radar (angle,distance)")
plt.show()
