# Orin Nano Real-Time Capture & Stabilization (RK3568-Inspired Reference)

Edge video capture, anti-shake/EIS pipeline, and backpressure-aware recording benchmarked on **Jetson Orin Nano**, adapted from an RK3568-style industrial/security reference architecture to target maritime/autonomous-systems embedded roles.

## Why Jetson Orin Nano (Without RK3568 / NVENC)
- **Hardware trade-off:** Orin Nano lacks a dedicated NVENC hardware encoder, so naive software H.264 recording contends with capture and stabilization threads.
- **Design response:** Decouple capture, stabilization, and recording with bounded queues, explicit drop/backpressure policies, and timestamped metadata logging; defer heavy re-encoding to offline replay.

## Repository Layout
- `src/capture/`: V4L2 / GStreamer acquisition layer
- `src/stabilization/`: Frame stabilization / IMU-aided compensation interface
- `src/recorder/`: Bounded ring/queue writer and fault-tolerant persistence
- `scripts/`: Environment checks and repeatable benchmark runners
- `docs/`: Architecture notes, resource budgets, and benchmark tables

## Quick Start
```bash
./scripts/env_check.sh
