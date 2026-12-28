# E88 Pro live video

Shows the live camera of an E88 Pro toy drone in a window on a Windows laptop.
It only receives video; it does not control the drone.

## Setup

Needs Windows and Python 3 (tested with 3.13). In cmd, in this folder, while online:

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install opencv-python
```

## Test with a webcam

```
.venv\Scripts\python.exe video.py --source 0
```

## Run with the drone

1. Close the phone app.
2. Turn on the drone and join its Wi-Fi. It has no internet.
3. Run:

   ```
   .venv\Scripts\python.exe video.py
   ```

4. If the Windows firewall asks, allow Python on public networks.
5. To quit, click the video window and press `q`.

Use `--host` if the drone's address is not `192.168.1.1`.
Each run overwrites `last_run.log` with the connection result, resolution, FPS and any error.

The stream is `rtsp://192.168.1.1:7070/webcam`, received over UDP. The address comes from
[Hack a Drone](https://cie.uoc.ac.in/projects/hack_a_drone/).

Test results are in [docs/LOG.md](docs/LOG.md).
