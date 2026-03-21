<div align="center">

# 🎬 Brand Replace Video

**AI-powered brand replacement in viral videos.**
**Any brand. Any style. Production-ready output.**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![ffmpeg](https://img.shields.io/badge/ffmpeg-5.0+-orange.svg)](https://ffmpeg.org)
[![Seedance](https://img.shields.io/badge/Seedance-Video_Gen-purple.svg)](https://topview.ai)
[![OpenClaw](https://img.shields.io/badge/OpenClaw-AI_Agent-red.svg)](https://github.com/openclaw/openclaw)

English · [中文](README_zh.md)

</div>

---

Replace brands in viral videos while preserving the original rhythm, camera movement, and atmosphere. Built from a real production project — 8 × 30s clips, 7 iterations, final client delivery.

## ✨ Features

- 🔄 **Two-Step Method** — Clean (remove old brand) → Brand (apply new brand), higher success rate than one-shot
- 📋 **Segment Classification** — REPLACE / SKIP / CROP_ONLY / ARTISTIC, saves 30%+ credits
- 🔍 **Auto QA** — Frozen frame detection, encoding validation, automatic candidate ranking
- 🌲 **Decision Tree** — Fixed repair paths for every anomaly type
- 📱 **Multi-Platform Export** — Douyin / Xiaohongshu / Kuaishou / Channels / Moments
- 💰 **Budget Control** — Credits tracking + alerts + over-limit pause
- ♻️ **Reusable Clean Base** — 2nd+ brand version costs 28% less

## 📊 Performance

| Metric | Value |
|--------|-------|
| Cost per 30s video | ~250 credits ($5–10) |
| Production time | 2–6 hours |
| First-pass rate (non-alcohol) | 70–80% |
| First-pass rate (alcohol) | 40–50% |
| vs. manual editing cost | **90%+ savings** |

## 🏗 Architecture

```
project.yaml
     ↓
Step 0  Preprocessing ──→ aspect ratio crop + difficulty assessment
Step 1  Segmentation  ──→ 3–5s clips
Step 2  Clean         ──→ remove old brand (2 candidates/segment)
Step 3  Brand         ──→ apply new brand (4 candidates/segment)
Step 4  Auto QA       ──→ label + pick best
Step 5  Fix Anomalies ──→ crop / truncate / downgrade / retry
Step 6  Concatenation ──→ normalize + crossfade + re-encode
Step 7  Export        ──→ multi-platform output
Step 8  Delivery      ──→ client acceptance
```

## 🚀 Quick Start

```bash
# 1. Initialize project
./scripts/init_project.sh my_project/

# 2. Edit my_project/project.yaml with brand info

# 3. Preprocess + segment
./scripts/preprocess.sh my_project/client_assets/original.mp4 9:16 my_project/source/
./scripts/segment.sh auto my_project/source/source_cropped.mp4 my_project/segments/

# 4. Generate candidates via API + QA
python scripts/quality_check.py batch my_project/branded/M01/
python scripts/quality_check.py report my_project/

# 5. Concatenate + export
./scripts/concat.sh my_project/assembly/ my_project/source/audio.aac my_project/output/final.mp4
./scripts/export.sh my_project/output/final.mp4 my_project/output/
```

<details>
<summary>📁 Project Directory Structure</summary>

```
project/
├── project.yaml          # Configuration
├── client_assets/        # Raw assets
├── source/               # Preprocessed
├── segments/             # Segmented clips
├── clean/                # Clean candidates
├── branded/              # Branded candidates
├── fixed/                # Fixed segments
├── assembly/             # Concat intermediates
├── output/               # Final deliverables
├── versions/             # Version history
└── logs/                 # API logs + credits
```

</details>

## 🛠 Scripts

| Script | Purpose | Lines |
|--------|---------|:-----:|
| `api_client.py` | TopView/Seedance API client | 498 |
| `quality_check.py` | Auto QA (frozen/encoding/duration) | 480 |
| `preprocess.sh` | Aspect ratio crop + audio extraction | 88 |
| `segment.sh` | Auto/manual segmentation | 135 |
| `concat.sh` | Concatenation + crossfade + re-encode | 162 |
| `export.sh` | Multi-platform batch export | 44 |
| `init_project.sh` | Initialize project directory | 40 |

## ⚠️ Hard-Won Lessons

> These cost us real money and time. Don't repeat our mistakes.

1. **Container type must match** — Can reference + bottle footage = AI morphs bottle into can (44% failure)
2. **xfade outputs yuv444p** — Must add `format=yuv420p` or player freezes
3. **Always re-encode final output** — Never use `-c copy` for delivery
4. **Check errorMsg before retry** — "Credit not enough" ≠ API instability
5. **S3 presigned URLs: no Auth header** — Or you get "Only one auth mechanism allowed"
6. **Keep segments ≤ 5s** — Seedance freezes in the second half for longer clips
7. **Alcohol prompt workaround** — Use "beverage container" instead of "beer"

## 📋 Documentation

Full SOP: [`docs/brand-replace-sop-v0.3.md`](docs/brand-replace-sop-v0.3.md) — 9-step workflow, decision tree, cost model, prompt templates, QA report template.

## 🔧 Requirements

- **ffmpeg** ≥ 5.0
- **Python** ≥ 3.10
- **requests** (`pip install requests`)
- **OpenCV** (optional): `pip install opencv-python numpy`
- **Video Gen API**: TopView/Seedance (primary), Kling/Runway (fallback)

## 📜 License

[MIT](LICENSE)

## 🙏 Acknowledgments

Built and battle-tested on [OpenClaw](https://github.com/openclaw/openclaw).
