#!/usr/bin/env bash
# One-command video QA: ffprobe stream audit + audio volumedetect + 12-frame contact sheet.
# Usage: bash scripts/qa_inspect.sh <video.mp4> [out_dir]
set -euo pipefail

VIDEO="${1:?Usage: bash scripts/qa_inspect.sh <video.mp4> [out_dir]}"
OUT_DIR="${2:-$(dirname "$VIDEO")/qa}"
mkdir -p "$OUT_DIR"

echo "=== 1. STREAM & COLOR METADATA ==="
ffprobe -v error \
  -show_entries format=duration,size,bit_rate \
  -show_entries stream=codec_type,codec_name,profile,width,height,r_frame_rate,pix_fmt,color_space,color_range,sample_rate,channels,duration \
  -of default=nw=1 "$VIDEO"

echo ""
echo "=== 2. AUDIO LOUDNESS CHECK ==="
ffmpeg -i "$VIDEO" -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume" || echo "(no audio stream)"

echo ""
echo "=== 3. GENERATING 12-FRAME CONTACT SHEET ==="
DUR=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$VIDEO")
W=$(ffprobe -v error -select_streams v:0 -show_entries stream=width -of default=nw=1:nk=1 "$VIDEO")
H=$(ffprobe -v error -select_streams v:0 -show_entries stream=height -of default=nw=1:nk=1 "$VIDEO")
STEP=$(python3 -c "print(max(0.2, float('$DUR') / 12.2))")

if [ "$H" -gt "$W" ]; then
  TILE="6x2"
  SCALE="270:480"
else
  TILE="4x3"
  SCALE="480:270"
fi

SHEET="$OUT_DIR/contact_sheet.jpg"
ffmpeg -y -i "$VIDEO" -vf "fps=1/${STEP},scale=${SCALE},tile=${TILE}" -frames:v 1 "$SHEET" 2>/dev/null
echo "Contact sheet saved -> $SHEET"
