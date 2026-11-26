#!/usr/bin/env bash
# Chunked render driver: renders the film in 288-frame chunks (crash-resilient: re-run a failed
# chunk by re-executing this script - finished chunks are skipped), then concatenates to out/cure_raw.mp4.
set -u
cd /home/user/claude-animated-shorts/proj
FF=node_modules/@ffmpeg-installer/linux-x64/ffmpeg
export LD_LIBRARY_PATH=/tmp/al2023/lib
export FONTCONFIG_PATH=/home/user/claude-animated-shorts/remotion-tmp/fonts
PROPS='{"post":{"ink":true,"lens":false,"pre":false,"bloom":true,"grade":true,"grain":true,"msaa":0,"dpr":1,"shadow":512,"vignette":0.22,"chroma":0.0012}}'
mkdir -p out/chunks
TOTAL=2302
SIZE=288
i=0
a=0
while [ $a -lt $TOTAL ]; do
  b=$((a + SIZE - 1))
  [ $b -ge $TOTAL ] && b=$((TOTAL - 1))
  f=$(printf "out/chunks/ch%02d.mp4" $i)
  if [ -f "$f" ] && [ -s "$f" ]; then
    echo "skip $f (exists)"
  else
    echo "=== chunk $i frames $a-$b -> $f"
    npx remotion render src/index.ts CuringShort "$f" --frames=$a-$b --codec=h264 --crf=16 --scale=0.5 \
      --browser-executable=/home/user/claude-animated-shorts/remotion-tmp/chromium --gl=swangle \
      --timeout=600000 --props="$PROPS" || { echo "CHUNK $i FAILED"; exit 1; }
  fi
  i=$((i + 1))
  a=$((b + 1))
done
# concat
ls out/chunks/ch*.mp4 | sed 's/^/file /; s/$//' > /dev/null
: > out/chunks/list.txt
for f in out/chunks/ch*.mp4; do echo "file '$PWD/$f'" >> out/chunks/list.txt; done
"$FF" -y -f concat -safe 0 -i out/chunks/list.txt -c copy out/cure_raw.mp4
echo "ALL-CHUNKS-DONE -> out/cure_raw.mp4"
