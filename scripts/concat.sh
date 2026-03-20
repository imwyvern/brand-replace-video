#!/bin/bash
# concat.sh — Step 6: 拼接 + 重编码
# Usage: ./concat.sh <segments_dir> <audio_file> <output_file> [crossfade_pairs]
#
# segments_dir: 包含 norm_M01.mp4, norm_M02.mp4 等 normalize 后的段落
# audio_file: 原始音频文件
# output_file: 最终输出路径
# crossfade_pairs: 可选，需要 crossfade 的段对（如 "M03:M04,M04:M05"）
#
# Example:
#   ./concat.sh assembly/ source/audio.aac output/final_full.mp4
#   ./concat.sh assembly/ source/audio.aac output/final_full.mp4 "M03:M04,M04:M05"

set -euo pipefail

SEGMENTS_DIR="${1:?Usage: $0 <segments_dir> <audio_file> <output_file> [crossfade_pairs]}"
AUDIO="${2:?Missing audio file}"
OUTPUT="${3:?Missing output file}"
CROSSFADE_PAIRS="${4:-}"

mkdir -p "$(dirname "$OUTPUT")"

echo "🔗 Concatenating segments..."

# ─── Step 1: Normalize all segments ─────────────────────────
echo "   📐 Normalizing segments..."
NORM_DIR="$SEGMENTS_DIR"

for seg in "$SEGMENTS_DIR"/norm_*.mp4; do
  [ -f "$seg" ] || continue
  name=$(basename "$seg")
  
  # Verify encoding
  PIX_FMT=$(ffprobe -v error -select_streams v:0 \
    -show_entries stream=pix_fmt -of default=nw=1:nk=1 "$seg" 2>/dev/null)
  
  if [ "$PIX_FMT" != "yuv420p" ]; then
    echo "   ⚠️  $name has $PIX_FMT, re-encoding to yuv420p..."
    TEMP="${seg%.mp4}_fixed.mp4"
    ffmpeg -y -i "$seg" \
      -c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.1 \
      -crf 18 -r 24 -an \
      "$TEMP" 2>/dev/null
    mv "$TEMP" "$seg"
  fi
done

# ─── Step 2: Handle crossfade pairs ─────────────────────────
if [ -n "$CROSSFADE_PAIRS" ]; then
  echo "   🌊 Processing crossfade transitions..."
  
  IFS=',' read -ra PAIRS <<< "$CROSSFADE_PAIRS"
  for pair in "${PAIRS[@]}"; do
    IFS=':' read -r SEG_A SEG_B <<< "$pair"
    FILE_A="$NORM_DIR/norm_${SEG_A}.mp4"
    FILE_B="$NORM_DIR/norm_${SEG_B}.mp4"
    
    if [ ! -f "$FILE_A" ] || [ ! -f "$FILE_B" ]; then
      echo "   ⚠️  Crossfade files not found: $FILE_A / $FILE_B, skipping"
      continue
    fi
    
    DUR_A=$(ffprobe -v error -show_entries format=duration \
      -of default=nw=1:nk=1 "$FILE_A")
    OFFSET=$(python3 -c "print(round($DUR_A - 0.5, 3))")
    
    XF_OUT="$NORM_DIR/xf_${SEG_A}_${SEG_B}.mp4"
    echo "   → ${SEG_A}+${SEG_B} (offset=${OFFSET}s)"
    
    # ⚠️ 关键：xfade 后强制 format=yuv420p
    ffmpeg -y -i "$FILE_A" -i "$FILE_B" \
      -filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=${OFFSET},format=yuv420p[v]" \
      -map "[v]" -c:v libx264 -pix_fmt yuv420p -profile:v high -crf 18 -r 24 \
      "$XF_OUT" 2>/dev/null
    
    echo "   ✅ $XF_OUT"
  done
fi

# ─── Step 3: Build concat list ───────────────────────────────
CONCAT_LIST="$SEGMENTS_DIR/concat.txt"
> "$CONCAT_LIST"

# 按文件名排序，优先使用 xfade 合并后的文件
echo "   📝 Building concat list..."

# 获取所有 norm_*.mp4，排除已被 xfade 合并的
for seg in $(ls "$NORM_DIR"/norm_*.mp4 2>/dev/null | sort); do
  name=$(basename "$seg" .mp4 | sed 's/^norm_//')
  
  # 检查这个段是否已经在某个 xfade 文件中作为第二段
  SKIP=false
  for xf in "$NORM_DIR"/xf_*_${name}.mp4; do
    [ -f "$xf" ] && SKIP=true && break
  done
  
  if [ "$SKIP" = true ]; then
    echo "   ⏭️  $name (merged into xfade)"
    continue
  fi
  
  # 检查这个段是否是某个 xfade 的第一段
  XF_REPLACEMENT=""
  for xf in "$NORM_DIR"/xf_${name}_*.mp4; do
    [ -f "$xf" ] && XF_REPLACEMENT="$xf" && break
  done
  
  if [ -n "$XF_REPLACEMENT" ]; then
    echo "file '$(realpath "$XF_REPLACEMENT")'" >> "$CONCAT_LIST"
    echo "   ✅ $(basename "$XF_REPLACEMENT") (replaces $name + next)"
  else
    echo "file '$(realpath "$seg")'" >> "$CONCAT_LIST"
    echo "   ✅ norm_$name"
  fi
done

echo ""
echo "   Concat list:"
cat "$CONCAT_LIST" | sed 's/.*\//   → /'

# ─── Step 4: Concat (no audio) ──────────────────────────────
SILENT="$SEGMENTS_DIR/silent.mp4"
echo ""
echo "   🔗 Concatenating..."
ffmpeg -y -f concat -safe 0 -i "$CONCAT_LIST" -c copy "$SILENT" 2>/dev/null

SILENT_DUR=$(ffprobe -v error -show_entries format=duration \
  -of default=nw=1:nk=1 "$SILENT")
echo "   Silent video: ${SILENT_DUR}s"

# ─── Step 5: Add audio ──────────────────────────────────────
WITH_AUDIO="$SEGMENTS_DIR/with_audio.mp4"
echo "   🔊 Adding audio..."
ffmpeg -y -i "$SILENT" -i "$AUDIO" \
  -c:v copy -c:a aac -b:a 128k -shortest \
  "$WITH_AUDIO" 2>/dev/null

# ─── Step 6: Final re-encode (MANDATORY!) ────────────────────
# ⚠️ 这一步不能省！即使中间步骤看起来正常。
# 混合 profile/pix_fmt 的 -c copy concat 会导致播放器冻结。
echo "   🔧 Final re-encode (yuv420p, High profile)..."
ffmpeg -y -i "$WITH_AUDIO" \
  -c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.1 \
  -r 24 -preset slow -crf 18 \
  -c:a aac -b:a 128k \
  -movflags +faststart \
  "$OUTPUT" 2>/dev/null

# ─── Report ──────────────────────────────────────────────────
FINAL_DUR=$(ffprobe -v error -show_entries format=duration \
  -of default=nw=1:nk=1 "$OUTPUT")
FINAL_SIZE=$(du -h "$OUTPUT" | cut -f1)
PIX_FMT=$(ffprobe -v error -select_streams v:0 \
  -show_entries stream=pix_fmt -of default=nw=1:nk=1 "$OUTPUT")
PROFILE=$(ffprobe -v error -select_streams v:0 \
  -show_entries stream=profile -of default=nw=1:nk=1 "$OUTPUT")

echo ""
echo "✅ Final output: $OUTPUT"
echo "   Duration: ${FINAL_DUR}s"
echo "   Size:     ${FINAL_SIZE}"
echo "   Codec:    h264 / $PROFILE / $PIX_FMT"
