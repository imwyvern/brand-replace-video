#!/bin/bash
# init_project.sh — 初始化品牌替换项目目录结构
# Usage: ./init_project.sh <project_root>

set -euo pipefail

PROJECT_ROOT="${1:?Usage: $0 <project_root>}"

echo "📁 Creating project structure at: $PROJECT_ROOT"

mkdir -p "$PROJECT_ROOT"/{client_assets,source,segments,clean,branded,fixed,assembly,output,versions,logs}

# 复制模板
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if [ -f "$SKILL_DIR/templates/project.yaml" ]; then
  cp "$SKILL_DIR/templates/project.yaml" "$PROJECT_ROOT/project.yaml"
  echo "📋 Copied project.yaml template"
fi

# 初始化 credits tracker
cat > "$PROJECT_ROOT/logs/credits_tracker.json" << 'EOF'
{
  "total_used": 0,
  "total_refunded": 0,
  "by_step": {
    "clean": 0,
    "brand": 0,
    "fix": 0
  },
  "by_segment": {},
  "budget_max": null,
  "budget_alert": null
}
EOF

echo "✅ Project initialized. Next steps:"
echo "  1. Put source video in $PROJECT_ROOT/client_assets/"
echo "  2. Put brand images in $PROJECT_ROOT/client_assets/"
echo "  3. Fill in $PROJECT_ROOT/project.yaml"
echo "  4. Run preprocess → segment → clean → brand → QC → fix → concat → export"
