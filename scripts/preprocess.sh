#!/bin/bash
# preprocess.sh — Step 0: 比例裁切 + 音频提取
# Usage: ./preprocess.sh <source_video> <target_ratio> <output_dir>
#
# Examples:
#   ./preprocess.sh client_assets/original.mp4 9:16 source/
#   ./preprocess.sh client_assets/original.mp4 1:1 source/

set -euo pipefail

SOURCE="${1:?Usage: $0 <source_video> <target_ratio> <output_dir>}"
TARGET_RATIO="${2:-9:16}"
OUTPUT_DIR="${3:-source}"

mkdir -p "$OUTPUT_DIR"

# Parse source dimensions
eval $(ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height \
  -of csv=p=0:s=x "$SOURCE" | awk -Fx '{printf "SRC_W=%s\nSRC_H=%s\n",$1,$2}')

echo "📐 Source: ${SRC_W}x${SRC_H}"

# Calculate crop filter
case "$TARGET_RATIO" in
  "9:16")
    # Target width = height * 9/16
    TARGET_W=$(python3 -c "print(int($SRC_H * 9 / 16))")
    if [ "$TARGET_W" -gt "$SRC_W" ]; then
      # Source is narrower than 9:16, crop height instead
      TARGET_H=$(python3 -c "print(int($SRC_W * 16 / 9))")
      CROP="crop=${SRC_W}:${TARGET_H}:0:(ih-${TARGET_H})/2"
    else
      CROP="crop=${TARGET_W}:${SRC_H}:(iw-${TARGET_W})/2:0"
    fi
    SCALE="720:1280"
    ;;
  "16:9")
    TARGET_H=$(python3 -c "print(int($SRC_W * 9 / 16))")
    CROP="crop=${SRC_W}:${TARGET_H}:0:(ih-${TARGET_H})/2"
    SCALE="1280:720"
    ;;
  "1:1")
    SIDE=$(( SRC_W < SRC_H ? SRC_W : SRC_H ))
    CROP="crop=${SIDE}:${SIDE}:(iw-${SIDE})/2:(ih-${SIDE})/2"
    SCALE="720:720"
    ;;
  "3:4")
    # No crop needed if already 3:4
    TARGET_W=$(python3 -c "print(int($SRC_H * 3 / 4))")
    CROP="crop=${TARGET_W}:${SRC_H}:(iw-${TARGET_W})/2:0"
    SCALE="540:720"
    ;;
  *)
    echo "❌ Unsupported ratio: $TARGET_RATIO"
    exit 1
    ;;
esac

CROPPED="$OUTPUT_DIR/source_cropped.mp4"
AUDIO="$OUTPUT_DIR/audio.aac"

echo "✂️  Crop: $CROP → Scale: $SCALE"

# 1. Crop + scale
ffmpeg -y -i "$SOURCE" \
  -vf "${CROP},scale=${SCALE}" \
  -c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.1 \
  -crf 18 -r 24 -preset slow \
  -c:a aac -b:a 128k \
  "$CROPPED" 2>/dev/null

# 2. Extract audio
ffmpeg -y -i "$CROPPED" -vn -acodec copy "$AUDIO" 2>/dev/null

# 3. Report
DURATION=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$CROPPED")
SIZE=$(du -h "$CROPPED" | cut -f1)
eval $(ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height \
  -of csv=p=0:s=x "$CROPPED" | awk -Fx '{printf "OUT_W=%s\nOUT_H=%s\n",$1,$2}')

echo ""
echo "✅ Preprocessing complete:"
echo "   Video:    $CROPPED (${OUT_W}x${OUT_H}, ${DURATION}s, ${SIZE})"
echo "   Audio:    $AUDIO"
echo "   Ratio:    $TARGET_RATIO"
echo "   Duration: ${DURATION}s"
