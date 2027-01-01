import sys
import time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.recorder.bounded_recorder import BoundedFrameRecorder


def test_drop_oldest_backpressure(tmp_path: Path) -> None:
    rec = BoundedFrameRecorder(output_dir=tmp_path, max_queue=4, save_every_n=5)
    rec.start()
    dummy = np.zeros((64, 64, 3), dtype=np.uint8)
    for seq in range(1, 30):
        rec.submit(seq=seq, mono_ts=time.monotonic(), frame=dummy)
    stats = rec.stop(drain_timeout=3.0)
    assert stats.enqueued == 29
    assert stats.max_queue_depth <= 4
    assert stats.dropped_oldest > 0
    assert (tmp_path / "frames_meta.jsonl").exists()


if __name__ == "__main__":
    out = ROOT / "artifacts" / "test_recorder"
    out.mkdir(parents=True, exist_ok=True)
    test_drop_oldest_backpressure(out)
    print("OK")
