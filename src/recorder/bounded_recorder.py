from collections import deque
from dataclasses import dataclass
import json
import threading
import time
from pathlib import Path
import cv2


@dataclass
class RecorderStats:
    enqueued: int = 0
    written: int = 0
    dropped_oldest: int = 0
    write_errors: int = 0
    max_queue_depth: int = 0


class BoundedFrameRecorder:
    """Drop-oldest bounded recorder that isolates disk stalls from capture."""

    def __init__(
        self,
        output_dir: Path,
        max_queue: int = 16,
        jpeg_quality: int = 85,
        save_every_n: int = 30,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.frames_dir = self.output_dir / "frames"
        self.max_queue = max(1, max_queue)
        self.jpeg_quality = jpeg_quality
        self.save_every_n = max(1, save_every_n)

        self._queue: deque = deque()
        self._cond = threading.Condition()
        self._stop = False
        self._thread: threading.Thread | None = None
        self._meta_fp = None
        self.stats = RecorderStats()

    def start(self) -> None:
        self.frames_dir.mkdir(parents=True, exist_ok=True)
        meta_path = self.output_dir / "frames_meta.jsonl"
        self._meta_fp = meta_path.open("a", encoding="utf-8")
        self._stop = False
        self._thread = threading.Thread(target=self._worker, name="recorder-io", daemon=True)
        self._thread.start()

    def submit(self, seq: int, mono_ts: float, frame) -> bool:
        with self._cond:
            if self._stop:
                return False
            if len(self._queue) >= self.max_queue:
                self._queue.popleft()
                self.stats.dropped_oldest += 1
            self._queue.append((seq, mono_ts, frame))
            self.stats.enqueued += 1
            if len(self._queue) > self.stats.max_queue_depth:
                self.stats.max_queue_depth = len(self._queue)
            self._cond.notify()
            return True

    def _worker(self) -> None:
        encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), int(self.jpeg_quality)]
        while True:
            with self._cond:
                while not self._queue and not self._stop:
                    self._cond.wait(timeout=0.1)
                if not self._queue and self._stop:
                    break
                seq, mono_ts, frame = self._queue.popleft()

            try:
                jpg_name = ""
                if frame is not None and (seq % self.save_every_n == 0):
                    jpg_name = f"frame_{seq:06d}.jpg"
                    ok = cv2.imwrite(str(self.frames_dir / jpg_name), frame, encode_params)
                    if not ok:
                        self.stats.write_errors += 1
                        jpg_name = ""
                record = {
                    "seq": seq,
                    "mono_ts": mono_ts,
                    "wall_ts": time.time(),
                    "jpeg": jpg_name,
                }
                self._meta_fp.write(json.dumps(record) + "\n")
                self.stats.written += 1
            except Exception:
                self.stats.write_errors += 1

    def stop(self, drain_timeout: float = 2.0) -> RecorderStats:
        with self._cond:
            self._stop = True
            self._cond.notify_all()
        if self._thread is not None:
            self._thread.join(timeout=drain_timeout)
            self._thread = None
        if self._meta_fp is not None:
            self._meta_fp.flush()
            self._meta_fp.close()
            self._meta_fp = None
        return self.stats
