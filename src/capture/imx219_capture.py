from dataclasses import dataclass
import time
import cv2


@dataclass
class FramePacket:
    seq: int
    mono_ts: float
    frame: object


def build_argus_pipeline(
    sensor_id: int = 0,
    capture_width: int = 1280,
    capture_height: int = 720,
    capture_fps: int = 30,
    out_width: int = 1280,
    out_height: int = 720,
    flip_method: int = 0,
) -> str:
    """Build a headless GStreamer pipeline for IMX219 via nvarguscamerasrc."""
    return (
        f"nvarguscamerasrc sensor-id={sensor_id} ! "
        f"video/x-raw(memory:NVMM), width={capture_width}, height={capture_height}, "
        f"framerate={capture_fps}/1 ! "
        f"nvvidconv flip-method={flip_method} ! "
        f"video/x-raw, width={out_width}, height={out_height}, format=BGRx ! "
        f"videoconvert ! video/x-raw, format=BGR ! "
        f"appsink drop=true max-buffers=2 sync=false"
    )


class JetsonIMX219Capture:
    def __init__(self, pipeline: str) -> None:
        self.pipeline = pipeline
        self.cap = None
        self.seq = 0

    def open(self) -> None:
        self.cap = cv2.VideoCapture(self.pipeline, cv2.CAP_GSTREAMER)
        if not self.cap or not self.cap.isOpened():
            raise RuntimeError(f"Failed to open GStreamer pipeline: {self.pipeline}")

    def read(self) -> FramePacket | None:
        if self.cap is None:
            raise RuntimeError("Capture is not opened")
        ok, frame = self.cap.read()
        if not ok or frame is None:
            return None
        self.seq += 1
        return FramePacket(seq=self.seq, mono_ts=time.monotonic(), frame=frame)

    def release(self) -> None:
        if self.cap is not None:
            self.cap.release()
            self.cap = None
