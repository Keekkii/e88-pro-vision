# Test log

## 2026-12-28: first live video

Python 3.13.14, OpenCV 5.1.0, Windows 11.

### Tried

- Laptop webcam with `video.py --source 0`.
- Drone with `video.py`, two runs, both stopped with Ctrl+C.

### Worked

- Webcam: 640x480, 30.1 FPS over 15.8 s. `q` closed the window.
- Drone: live video from `rtsp://192.168.1.1:7070/webcam` at 640x352.
- Drone, second run: 495 frames in 33.6 s, 14.7 FPS on average, about 14 FPS once steady.
- No keep-alive was needed during that 34 s run. Longer runs are untested.

### Didn't work well

- Many "Missing packets; dropping frame" messages: about 92 in the second run,
  against 495 good frames. Not fixed; cause not investigated.
- "SETUP failed: 461 (Unsupported Transport)" at the start of both runs, before the
  video connected anyway.

### Cause of the 461 message

`video.py` set `OPENCV_FFMPEG_CAPTURE_OPTIONS` before importing cv2, but OpenCV's FFmpeg
never saw it. A local fake RTSP server showed that it asked for TCP first and then UDP.
This fits the drone refusing TCP with 461 and then accepting UDP.

Fix: also set the variable through `msvcrt`. With the fake server, `video.py` now asks
for UDP first. The fix has not been tested with the drone yet.
