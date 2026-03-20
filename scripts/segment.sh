#!/bin/bash
# segment.sh — Step 1: 自动/手动切段
# Usage:
#   ./segment.sh auto <source_video> <output_dir> [scene_threshold]
#   ./segment.sh manual <source_video> <output_dir> <cuts_json>
#
# Auto mode: ffmpeg scene detection
# Manual mode: provide JSON array of cut points
#   cuts_json format: '[{"id":"M01","start":0,"end":4.5},{"id":"M02","start":4.5,"end":9.0}]'
#
# Examples:
#   ./segment.sh auto source/source_cropped.mp4 segments/ 0.3
#   ./segment.sh manual source/source_cropped.mp4 segments/ '[{"id":"M01","start":0,"end":4.5}]'

set -euo pipefail

MODE="${1:?Usage: $0 auto|manual <source> <output_dir> [threshold|cuts_json]}"
SOURCE="${2:?Missing source video}"
OUTPUT_DIR="${3:?Missing output dir}"
ARG4="${4:-0.3}"

mkdir -p "$OUTPUT_DIR"

# Get source info
DURATION=$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$SOURCE")
eval $(ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height \
  -of csv=p=0:s=x "$SOURCE" | awk -Fx '{printf "W=%s\nH=%s\n",$1,$2}')

echo "📹 Source: ${W}x${H}, ${DURATION}s"

if [ "$MODE" = "auto" ]; then
  THRESHOLD="$ARG4"
  echo "🔍 Auto scene detection (threshold=$THRESHOLD)..."
  
  # Detect scene changes
  SCENES=$(ffmpeg -i "$SOURCE" \
    -filter:v "select='gt(scene,$THRESHOLD)',showinfo" \
    -vsync vfr -f null /dev/null 2>&1 \
    | grep "showinfo" \
    | grep -oP 'pts_time:\K[0-9.]+' || true)
  
  # Build cut points: start + scenes + end
  CUTS=("0")
  for s in $SCENES; do
    CUTS+=("$s")
  done
  CUTS+=("$DURATION")
  
  echo "   Found ${#CUTS[@]} cut points: ${CUTS[*]}"
  
  # Generate segments
  SEG_INFO='{"segments":['
  FIRST=true
  for ((i=0; i<${#CUTS[@]}-1; i++)); do
    START="${CUTS[$i]}"
    END="${CUTS[$((i+1))]}"
    SEG_DUR=$(python3 -c "print(round($END - $START, 3))")
    
    # Skip segments shorter than 1s
    TOO_SHORT=$(python3 -c "print('yes' if $SEG_DUR < 1.0 else 'no')")
    if [ "$TOO_SHORT" = "yes" ]; then
      echo "   ⏭️  Skipping segment at ${START}s (${SEG_DUR}s < 1s)"
      continue
    fi
    
    ID=$(printf "M%02d" $((i+1)))
    OUT="$OUTPUT_DIR/${ID}.mp4"
    
    ffmpeg -y -i "$SOURCE" -ss "$START" -to "$END" \
      -c:v libx264 -pix_fmt yuv420p -crf 18 -r 24 -an \
      "$OUT" 2>/dev/null
    
    SIZE=$(du -h "$OUT" | cut -f1)
    echo "   ✅ ${ID}: ${START}s → ${END}s (${SEG_DUR}s, ${SIZE})"
    
    if [ "$FIRST" = true ]; then FIRST=false; else SEG_INFO+=','; fi
    SEG_INFO+="{\"id\":\"${ID}\",\"start\":${START},\"end\":${END},\"duration\":${SEG_DUR}}"
  done
  
  SEG_INFO+=']}'
  echo "$SEG_INFO" | python3 -m json.tool > "$OUTPUT_DIR/segment_info.json"

elif [ "$MODE" = "manual" ]; then
  CUTS_JSON="$ARG4"
  echo "✂️  Manual segmentation..."
  
  # Parse JSON and cut
  python3 - "$SOURCE" "$OUTPUT_DIR" "$CUTS_JSON" << 'PYEOF'
import json, subprocess, sys
from pathlib import Path

source = sys.argv[1]
output_dir = Path(sys.argv[2])
cuts = json.loads(sys.argv[3])

info = {"segments": []}
for seg in cuts:
    sid = seg["id"]
    start = seg["start"]
    end = seg["end"]
    dur = round(end - start, 3)
    out = output_dir / f"{sid}.mp4"
    
    subprocess.run([
        "ffmpeg", "-y", "-i", source,
        "-ss", str(start), "-to", str(end),
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "18", "-r", "24", "-an",
        str(out),
    ], capture_output=True, timeout=60)
    
    size = out.stat().st_size / 1024 / 1024
    print(f"   ✅ {sid}: {start}s → {end}s ({dur}s, {size:.1f}MB)")
    
    info["segments"].append({
        "id": sid,
        "start": start,
        "end": end,
        "duration": dur,
    })

(output_dir / "segment_info.json").write_text(
    json.dumps(info, indent=2, ensure_ascii=False)
)
PYEOF

else
  echo "❌ Unknown mode: $MODE (use 'auto' or 'manual')"
  exit 1
fi

echo ""
echo "📊 Segment info saved to $OUTPUT_DIR/segment_info.json"
echo "   Total segments: $(python3 -c "import json; d=json.load(open('$OUTPUT_DIR/segment_info.json')); print(len(d['segments']))")"
