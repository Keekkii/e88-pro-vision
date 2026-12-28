# E88 Pro vision

Shows the live camera of an E88 Pro toy drone in a window on a Windows laptop, with
optional YOLO object detection. It has no flight control: the only packets it sends to the
drone's control port (UDP 7099) switch the camera.

- `video.py`: live video only
- `detect.py`: live video with boxes, labels, confidence, FPS and inference time

## Setup

Needs Windows and Python 3 (tested with 3.13). In cmd, in this folder, while online:

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install opencv-python
```

For `detect.py`, also install the CUDA build of PyTorch, then Ultralytics, and download
the model into this folder. Install PyTorch first, or pip may pick a CPU-only build.

```
.venv\Scripts\python.exe -m pip install torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cu132
.venv\Scripts\python.exe -m pip install ultralytics
.venv\Scripts\python.exe -c "from ultralytics import YOLO; YOLO('yolo26n.pt')"
```

This was tested on an RTX 4060 laptop GPU. After setup, no internet is needed.

## Test with a webcam

```
.venv\Scripts\python.exe video.py --source 0
.venv\Scripts\python.exe detect.py --source 0
```

## Run with the drone

1. If you use the phone app, close it. No phone is needed.
2. Turn on the drone, wait about 20 seconds and join its Wi-Fi. It has no internet.
3. Run:

   ```
   .venv\Scripts\python.exe video.py
   ```

   or, with object detection:

   ```
   .venv\Scripts\python.exe detect.py
   ```

4. If the Windows firewall asks, allow Python on public networks.
5. Click the video window and use these keys:

   | Key | Action |
   |---|---|
   | `f` | Fullscreen on or off |
   | `c` | Switch between the front and bottom camera |
   | `s` | Save a snapshot to `snapshots/`, which Git ignores |
   | `q` | Quit |

The scripts keep trying to open the video for up to 20 seconds, because the drone often refuses
the first request. The camera label shows the camera that was asked for. At startup it assumes
the front camera, so it can be wrong if the drone was left on the bottom one.

Use `--host` if the drone's address is not `192.168.1.1`.
Each run adds to its log the connection result, resolution, FPS and any error:
`last_run.log` for `video.py`, and `last_detect.log` for `detect.py`, which also logs
inference time and detected classes.

The stream is `rtsp://192.168.1.1:7070/webcam`, received over UDP. The address comes from
[Hack a Drone](https://cie.uoc.ac.in/projects/hack_a_drone/), and the camera switch packets from
[e88pro-reverse-RC-FPV-](https://github.com/Buff220/e88pro-reverse-RC-FPV-).

Test results are in [docs/LOG.md](docs/LOG.md).

## License

[AGPL-3.0](LICENSE). `detect.py` uses [Ultralytics YOLO](https://github.com/ultralytics/ultralytics),
which is also AGPL-3.0.
