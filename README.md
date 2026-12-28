# E88 Pro vision

Shows the live camera of an E88 Pro toy drone in a window on a Windows laptop, with
optional YOLO object detection. It only receives video; it does not control the drone.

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

1. Close the phone app.
2. Turn on the drone and join its Wi-Fi. It has no internet.
3. Run:

   ```
   .venv\Scripts\python.exe video.py
   ```

   or, with object detection:

   ```
   .venv\Scripts\python.exe detect.py
   ```

4. If the Windows firewall asks, allow Python on public networks.
5. To quit, click the video window and press `q`. In `detect.py`, `s` saves a snapshot to
   `snapshots/`, which Git ignores.

Use `--host` if the drone's address is not `192.168.1.1`.
Each run overwrites its log with the connection result, resolution, FPS and any error:
`last_run.log` for `video.py`, and `last_detect.log` for `detect.py`, which also logs
inference time and detected classes.

The stream is `rtsp://192.168.1.1:7070/webcam`, received over UDP. The address comes from
[Hack a Drone](https://cie.uoc.ac.in/projects/hack_a_drone/).

Test results are in [docs/LOG.md](docs/LOG.md).

## License

[AGPL-3.0](LICENSE). `detect.py` uses [Ultralytics YOLO](https://github.com/ultralytics/ultralytics),
which is also AGPL-3.0.
