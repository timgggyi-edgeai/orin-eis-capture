#!/usr/bin/env bash
set -euo pipefail

echo "=== Kernel & OS ==="
uname -a

echo "=== V4L2 Devices ==="
command -v v4l2-ctl >/dev/null && v4l2-ctl --list-devices || echo "v4l2-ctl not found"

echo "=== GStreamer Encoders ==="
gst-inspect-1.0 | grep -iE "enc|jpeg|h264|h265" || true

echo "=== Power Mode & Memory ==="
command -v nvpmodel >/dev/null && nvpmodel -q || true
free -h
