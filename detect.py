"""YOLO object detection on the E88 Pro video. q quits, c switches camera, s saves a snapshot,
f toggles fullscreen. Results are added to last_detect.log."""
import collections
import logging
import os
import time

import video  # must come before ultralytics: it sets the RTSP options before cv2 loads
import numpy as np
import torch
from ultralytics import YOLO

MODEL = os.path.join(video.HERE, "yolo26n.pt")

log = logging.getLogger("detect")


class Detector:
    def __init__(self):
        if not os.path.exists(MODEL):
            raise FileNotFoundError(f"{MODEL} is missing; download it while online")
        self.device = "cuda:0" if torch.cuda.is_available() else "cpu"
        name = torch.cuda.get_device_name(0) if self.device != "cpu" else "no CUDA, will be slow"
        log.info("Loading %s on %s (%s)", os.path.basename(MODEL), self.device, name)
        self.model = YOLO(MODEL)
        # The first inference is slow, so do it before the video starts.
        self.detect(np.zeros((480, 640, 3), np.uint8))
        log.info("Model ready")

        self.times = collections.deque(maxlen=30)  # recent frame times, for the FPS display
        self.frames = 0
        self.inference_ms = 0.0
        self.classes = {}  # name -> [frames seen in, best confidence]
        self.next_report = None

    def detect(self, frame):
        return self.model.predict(frame, device=self.device, verbose=False)[0]

    def process(self, frame):
        result = self.detect(frame)
        ms = result.speed["inference"]
        self.frames += 1
        self.inference_ms += ms

        best = {}
        for cls, conf in zip(result.boxes.cls.tolist(), result.boxes.conf.tolist()):
            name = result.names[int(cls)]
            best[name] = max(conf, best.get(name, 0))
        for name, conf in best.items():
            seen = self.classes.setdefault(name, [0, 0.0])
            seen[0] += 1
            seen[1] = max(seen[1], conf)

        now = time.perf_counter()
        self.times.append(now)
        span = now - self.times[0]
        fps = (len(self.times) - 1) / span if span > 0 else 0.0
        if self.next_report is None or now >= self.next_report:
            found = ", ".join(f"{n} {c:.2f}" for n, c in best.items()) or "nothing"
            log.info("%.1f FPS, inference %.1f ms, now seeing: %s", fps, ms, found)
            self.next_report = now + 5

        shown = result.plot()  # boxes with label and confidence
        video.draw_text(shown, f"{fps:.1f} FPS  {ms:.1f} ms", 25)
        return shown

    def summary(self):
        if self.frames:
            log.info("Average inference %.1f ms over %d frames",
                     self.inference_ms / self.frames, self.frames)
        for name, (count, conf) in sorted(self.classes.items(), key=lambda c: -c[1][0]):
            log.info("Detected %s in %d frames, best confidence %.2f", name, count, conf)
        if not self.classes:
            log.info("Detected nothing")


if __name__ == "__main__":
    raise SystemExit(video.main(__doc__, "last_detect.log", Detector))
