#!/bin/bash
# export.sh — 多平台批量导出
# Usage: ./export.sh <input_video> <output_dir>

set -euo pipefail

INPUT="${1:?Usage: $0 <input_video> <output_dir>}"
OUTPUT_DIR="${2:?Usage: $0 <input_video> <output_dir>}"

mkdir -p "$OUTPUT_DIR"

echo "📤 Exporting multi-platform versions..."

# Platform configs: name:width:height:crf:audio_bitrate
PLATFORMS=(
  "full:720:1280:18:128k"
  "douyin:1080:1920:20:192k"
  "xiaohongshu:720:1280:22:128k"
  "kuaishou:720:1280:22:128k"
  "moments:544:960:28:96k"
  "preview:480:854:32:48k"
)

for platform in "${PLATFORMS[@]}"; do
  IFS=: read -r name w h crf ab <<< "$platform"
  outfile="$OUTPUT_DIR/final_${name}.mp4"
  
  echo "  → ${name} (${w}x${h}, crf=${crf})"
  
  ffmpeg -y -i "$INPUT" \
    -vf "scale=${w}:${h}:force_original_aspect_ratio=decrease,pad=${w}:${h}:(ow-iw)/2:(oh-ih)/2:black" \
    -c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.1 \
    -crf "$crf" -preset slow -r 24 \
    -c:a aac -b:a "$ab" \
    -movflags +faststart \
    "$outfile" 2>/dev/null
  
  size=$(du -h "$outfile" | cut -f1)
  echo "    ✅ ${outfile} (${size})"
done

echo ""
echo "📊 All exports:"
ls -lh "$OUTPUT_DIR"/final_*.mp4
