"""Show the E88 Pro camera in a window. Press q to quit. Results go to last_run.log."""
import argparse
import ctypes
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
WINDOW = "E88 Pro (q to quit)"
TIMEOUT_MS = 10000  # give up if opening or reading takes longer than this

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


def show(cap, viewer=None):
    """Display frames until q, the window is closed, or the stream stops.

    A viewer can change each frame, handle other keys and log a summary (see detect.py).
    """
    frames = 0
    first = last = None
    next_report = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                log.error("No frame received (stream ended or timed out)")
                return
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
            cv2.imshow(WINDOW, frame)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                log.info("Quit with q")
                return
            if viewer:
                viewer.on_key(key, frame)
            if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                log.info("Window closed")
                return
    finally:
        if frames > 1:
            log.info("Total: %d frames in %.1f s, measured %.1f FPS",
                     frames, last - first, (frames - 1) / (last - first))
        else:
            log.info("Total: %d frames", frames)
        if viewer:
            viewer.summary()


def main(description=__doc__, log_name="last_run.log", make_viewer=None):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--host", default="192.168.1.1", help="drone IP address")
    parser.add_argument("--source", type=int, help="webcam number, for testing without the drone")
    args = parser.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(os.path.join(here, log_name), mode="w", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    log.info("OpenCV %s, host=%s, source=%s", cv2.__version__, args.host, args.source)

    cap = None
    try:
        viewer = make_viewer() if make_viewer else None
        if args.source is None and not port_reachable(args.host):
            return 1
        cap = open_stream(args)
        if not cap.isOpened():
            log.error("Could not open the stream")
            return 1
        log.info("Connected")
        show(cap, viewer)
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


if __name__ == "__main__":
    raise SystemExit(main())
