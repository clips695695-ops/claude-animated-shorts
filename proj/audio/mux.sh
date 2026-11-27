#!/usr/bin/env bash
# Mux the rendered picture with the finished mix into the delivery mp4.
#   picture: out/cure_raw.mp4 (2302 frames @ 30 fps = 76.733 s, h264, rendered 540x960)
#   audio:   audio/mix.wav (48 kHz stereo, -15.0 LUFS, TP -1.2 dBTP)
#   output:  out/curing_final.mp4 1080x1920 (lanczos upscale + light unsharp), aac 192k
set -euo pipefail
cd "$(dirname "$0")/.."   # -> proj/
FF=node_modules/@ffmpeg-installer/linux-x64/ffmpeg
test -f out/cure_raw.mp4 || { echo "missing out/cure_raw.mp4"; exit 1; }
test -f audio/mix.wav || { echo "missing audio/mix.wav"; exit 1; }
"$FF" -y -i out/cure_raw.mp4 -i audio/mix.wav \
  -map 0:v:0 -map 1:a:0 \
  -vf "scale=1080:1920:flags=lanczos,unsharp=5:5:0.6:5:5:0.0" \
  -c:v libx264 -crf 21 -preset slow -pix_fmt yuv420p \
  -c:a aac -b:a 192k -ar 48000 \
  -movflags +faststart -shortest out/curing_final.mp4
"$FF" -hide_banner -i out/curing_final.mp4 2>&1 | grep -E "Duration|Stream" || true
echo "WROTE out/curing_final.mp4"
