import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.capture.imx219_capture import JetsonIMX219Capture, build_argus_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Headless IMX219 capture smoke test")
    parser.add_argument("--sensor-id", type=int, default=0)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--duration", type=float, default=10.0)
    args = parser.parse_args()

    pipeline = build_argus_pipeline(
        sensor_id=args.sensor_id,
        capture_width=args.width,
        capture_height=args.height,
        capture_fps=args.fps,
        out_width=args.width,
        out_height=args.height,
    )
    cam = JetsonIMX219Capture(pipeline=pipeline)
    cam.open()

    start = time.monotonic()
    deadline = start + args.duration
    failures = 0
    last_ts = None
    max_gap_ms = 0.0

    try:
        while time.monotonic() < deadline:
            pkt = cam.read()
            if pkt is None:
                failures += 1
                continue
            if last_ts is not None:
                gap_ms = (pkt.mono_ts - last_ts) * 1000.0
                if gap_ms > max_gap_ms:
                    max_gap_ms = gap_ms
            last_ts = pkt.mono_ts
    finally:
        cam.release()

    elapsed = max(time.monotonic() - start, 1e-6)
    avg_fps = cam.seq / elapsed
    print(
        f"frames={cam.seq} failures={failures} elapsed={elapsed:.2f}s "
        f"avg_fps={avg_fps:.2f} max_gap_ms={max_gap_ms:.2f}"
    )


if __name__ == "__main__":
    main()
