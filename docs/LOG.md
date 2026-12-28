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
for UDP first. Confirmed with the drone in the next entry.

## 2026-12-28: YOLO object detection

PyTorch 2.14.1 (CUDA 13.2 build), Ultralytics 8.4.264, model `yolo26n.pt`,
RTX 4060 laptop GPU.

### Tried

- Laptop webcam with `detect.py --source 0`.
- Drone with `detect.py`, one run, offline on the drone's Wi-Fi.

### Worked

| | Webcam | Drone |
|---|---|---|
| Resolution | 640x480 | 640x352 |
| Run | 383 frames in 14.0 s | 1528 frames in 106.5 s |
| Average FPS | 27.4 | 14.3 |
| Average inference | 14.6 ms | 20.0 ms |

- The drone's steady rate stayed about 14 FPS, the same as without YOLO.
- The 461 message is gone: it does not appear in the console output of the drone run.
- No keep-alive was needed during the 106 s drone run.
- `s` and `q` worked with the webcam. `q` also worked with the drone.
- Webcam, seen by eye as correct: person, couch, bottle, cell phone. The saved log only
  has person, couch and chair, so bottle and cell phone are not confirmed by a log.
- Drone, detected most often: bed (857 frames), couch (343), chair (320), bottle (298),
  surfboard (175), potted plant (148).

### Didn't work well

- Webcam: a TV controller was missed, although the model has a "remote" class. A pen was
  also missed, which is expected because the model has no such class.
- Drone: 30 different classes were logged, many of them in only a few frames, such as train,
  pizza and parking meter. The detections were not checked one by one.
- Drone: 185 "Missing packets; dropping frame" messages and 16 "Received packet without a
  start chunk; dropping frame" messages. Not fixed; cause not investigated.
- Drone: the picture looks very zoomed in. The code is not cropping it: a 640x352 test frame
  reached the window at 640x352 with all four corners intact. Cause unknown.
  The zoom was not checked in the phone app.
