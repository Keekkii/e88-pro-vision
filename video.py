"""Show the E88 Pro camera in a window. q quits, c switches between the front and bottom
camera, s saves a snapshot, f toggles fullscreen. Results are added to last_run.log."""
import argparse
import ctypes
import datetime
import logging
import os
import socket
import time

# Must be set before cv2 is imported. OpenCV's FFmpeg DLL doesn't see changes made
# through os.environ on Windows, so also set it in the C runtime that DLL uses.
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;udp"
ctypes.cdll.msvcrt._putenv(b"OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;udp")
import cv2

PORT = 7070
CONTROL_PORT = 7099
# The only packets this project sends to the drone's control port.
CAMERA_PACKETS = {1: b"\x06\x01", 2: b"\x06\x02"}
CAMERA_NAMES = {1: "front", 2: "bottom"}
HERE = os.path.dirname(os.path.abspath(__file__))
SNAPSHOTS = os.path.join(HERE, "snapshots")
WINDOW = "E88 Pro (q quit, c camera, s snapshot, f fullscreen)"
TIMEOUT_MS = 10000  # give up if opening or reading takes longer than this
CONNECT_SECONDS = 20  # keep trying to open the stream for this long

log = logging.getLogger("video")


def port_reachable(host):
    try:
        with socket.create_connection((host, PORT), timeout=3):
            log.info("TCP %s:%d is reachable", host, PORT)
            return True
    except OSError as e:
        log.error("TCP %s:%d is NOT reachable: %r", host, PORT, e)
        return False


def open_stream(args):
    if args.source is not None:
        log.info("Opening webcam %d", args.source)
        return cv2.VideoCapture(args.source)
    url = f"rtsp://{args.host}:{PORT}/webcam"
    log.info("Opening %s", url)
    return cv2.VideoCapture(url, cv2.CAP_FFMPEG, [
        cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, TIMEOUT_MS,
        cv2.CAP_PROP_READ_TIMEOUT_MSEC, TIMEOUT_MS,
    ])


def switch_camera(host, camera):
    packet = CAMERA_PACKETS[camera]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.sendto(packet, (host, CONTROL_PORT))
    log.info("Sent %s to UDP %s:%d: camera %d (%s)",
             packet.hex(" "), host, CONTROL_PORT, camera, CAMERA_NAMES[camera])


def connect(args):
    """Open the video, retrying until frames arrive: the drone often refuses the first try.

    Returns None if that takes too long or q is pressed.
    """
    start = time.perf_counter()
    attempt = 0
    while time.perf_counter() - start < CONNECT_SECONDS:
        if cv2.waitKey(500) & 0xFF == ord("q"):
            log.info("Quit with q while connecting")
            return None
        attempt += 1
        cap = open_stream(args)
        opened = cap.isOpened()
        if opened and cap.grab():
            log.info("Connected on attempt %d after %.1f s",
                     attempt, time.perf_counter() - start)
            return cap
        cap.release()
        log.warning("Attempt %d failed: %s", attempt,
                    "opened, but no frame" if opened else "could not open")
    log.error("Could not open the stream within %d s", CONNECT_SECONDS)
    return None


def toggle_fullscreen():
    full = cv2.getWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN) == cv2.WINDOW_FULLSCREEN
    cv2.setWindowProperty(WINDOW, cv2.WND_PROP_FULLSCREEN,
                          cv2.WINDOW_NORMAL if full else cv2.WINDOW_FULLSCREEN)


def save_snapshot(frame, camera):
    os.makedirs(SNAPSHOTS, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    name = f"{stamp}_{f'cam{camera}' if camera else 'webcam'}.jpg"
    if cv2.imwrite(os.path.join(SNAPSHOTS, name), frame):
        log.info("Saved snapshots/%s", name)
    else:
        log.error("Could not save snapshots/%s", name)


def draw_text(frame, text, y):
    for color, thickness in (((0, 0, 0), 4), ((255, 255, 255), 2)):
        cv2.putText(frame, text, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, thickness)


def add_bars(frame):
    """Pad with black to the window's shape, so the picture is never stretched."""
    _, _, win_w, win_h = cv2.getWindowImageRect(WINDOW)
    if win_w <= 0 or win_h <= 0:
        return frame
    h, w = frame.shape[:2]
    pad_x = max(0, round(h * win_w / win_h) - w)
    pad_y = max(0, round(w * win_h / win_w) - h)
    return cv2.copyMakeBorder(frame, pad_y // 2, pad_y - pad_y // 2,
                              pad_x // 2, pad_x - pad_x // 2, cv2.BORDER_CONSTANT)


def show(cap, camera, viewer=None):
    """Display frames until q, the window is closed, or the stream stops.

    camera is the drone's camera number, or None for a webcam. Returns True if c was
    pressed to switch camera. A viewer can change each frame (see detect.py).
    """
    label = f"Camera {camera} ({CAMERA_NAMES[camera]})" if camera else "Webcam"
    frames = 0
    first = last = None
    next_report = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                log.error("No frame received (stream ended or timed out)")
                return False
            last = time.perf_counter()
            frames += 1
            if first is None:
                first = last
                next_report = last + 5
                log.info("First frame, resolution %dx%d", frame.shape[1], frame.shape[0])
            elif last >= next_report:
                log.info("%d frames, average %.1f FPS", frames, (frames - 1) / (last - first))
                next_report = last + 5

            if viewer:
                frame = viewer.process(frame)
            draw_text(frame, label, frame.shape[0] - 12)
            cv2.imshow(WINDOW, add_bars(frame))
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                log.info("Quit with q")
                return False
            if key == ord("s"):
                save_snapshot(frame, camera)
            if key == ord("f"):
                toggle_fullscreen()
            if key == ord("c"):
                if camera:
                    return True
                log.info("c only works with the drone")
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                log.info("Window closed")
                return False
    finally:
        if frames > 1:
            log.info("%s total: %d frames in %.1f s, measured %.1f FPS",
                     label, frames, last - first, (frames - 1) / (last - first))
        else:
            log.info("%s total: %d frames", label, frames)


def main(description=__doc__, log_name="last_run.log", make_viewer=None):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--host", default="192.168.1.1", help="drone IP address")
    parser.add_argument("--source", type=int, help="webcam number, for testing without the drone")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(os.path.join(HERE, log_name), mode="a", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    log.info("----- New run -----")
    log.info("OpenCV %s, host=%s, source=%s", cv2.__version__, args.host, args.source)

    cap = viewer = None
    try:
        viewer = make_viewer() if make_viewer else None
        if args.source is None and not port_reachable(args.host):
            return 1
        camera = 1 if args.source is None else None
        if camera:
            log.info("Assuming the drone starts on camera 1 (front)")
        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
        cv2.resizeWindow(WINDOW, 1280, 720)
        cap = connect(args)
        if cap is None:
            return 1
        while show(cap, camera, viewer):
            camera = 3 - camera
            switch_camera(args.host, camera)
            cap.release()
            cap = connect(args)
            if cap is None:
                return 1
        return 0
    except KeyboardInterrupt:
        log.info("Stopped with Ctrl+C")
        return 0
    except Exception:
        log.exception("Unexpected error")
        return 1
    finally:
        if cap is not None:
            cap.release()
        cv2.destroyAllWindows()
        if viewer:
            viewer.summary()


if __name__ == "__main__":
    raise SystemExit(main())
