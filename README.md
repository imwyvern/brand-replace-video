# 🎬 Brand Replace Video — Viral Video Brand Replacement Workflow

English · [中文](README_zh.md)

> Replace the old brand in viral videos with a target brand, preserving the original video's rhythm, camera movement, and atmosphere.

Built from real project experience: Hailar Beer × Qingbaihu Beer viral video replacement (8 × 30s clips, 7 iterations, final delivery).

---

## ✨ Features

- **Two-Step Method**: Clean (remove old brand) → Brand (apply new brand) — higher success rate than one-shot replacement
- **Segment Classification**: REPLACE / SKIP / CROP_ONLY / ARTISTIC — saves 30%+ credits
- **Auto QA**: Frozen frame detection, encoding parameter validation, automatic candidate ranking
- **Issue Resolution Decision Tree**: Old brand residue, bottle-to-can morphing, content moderation blocks, frozen tails… each issue has a fixed repair path
- **Multi-Platform Export**: Douyin / Xiaohongshu / Kuaishou / Channels / Moments — one-click export
- **Budget Control**: Credits tracking + alerts + over-limit pause
- **Reusable Clean Base**: When producing N brand versions from the same viral video, the 2nd+ brand costs 28% less

## 📊 Performance Data

| Metric | Value |
|--------|-------|
| Cost per 30s video | ~250 credits ($5–10) |
| Production time | 2–6 hours |
| First-pass rate (non-alcohol) | 70–80% |
| First-pass rate (alcohol) | 40–50% |
| vs. manual editing cost | 90%+ savings |

## 🏗 Architecture

```
Ops fills in project.yaml
        ↓
Step 0: Preprocessing → aspect ratio crop + difficulty assessment
Step 1: Segmentation → 3-5s clips
Step 2: Clean → remove old brand (2 candidates/segment)
Step 3: Brand → apply new brand (4 candidates/segment)
Step 4: Auto QA → label + pick best
Step 5: Fix anomalies → crop/truncate/downgrade/retry
Step 6: Concatenation → normalize + crossfade + re-encode
Step 7: Multi-platform export
Step 8: Delivery & acceptance
```

## 🚀 Quick Start

### 1. Initialize Project

```bash
./scripts/init_project.sh my_project/
```

### 2. Fill in Configuration

Edit `my_project/project.yaml`:
```yaml
brand:
  name: "海拉尔"
  category: "啤酒"
  container_type: "bottle"
assets:
  source_video: "client_assets/original.mp4"
  brand_images:
    - path: "client_assets/brand_front.jpg"
      container_type: "bottle"
```

### 3. Preprocessing

```bash
# Aspect ratio crop (3:4 → 9:16)
./scripts/preprocess.sh my_project/client_assets/original.mp4 9:16 my_project/source/

# Segmentation
./scripts/segment.sh auto my_project/source/source_cropped.mp4 my_project/segments/
```

### 4. Generate + QA

```python
from scripts.api_client import TopViewClient, CreditsTracker

tracker = CreditsTracker.load("my_project/logs/credits_tracker.json")
client = TopViewClient(api_key="...", uid="...", tracker=tracker)

# Upload + submit + poll
fid = client.upload("my_project/segments/M01.mp4")
result = client.submit_and_poll(fid, prompt="...", label="M01-clean")
client.download(result, "my_project/clean/M01/")
```

```bash
# Quality check
python scripts/quality_check.py batch my_project/branded/M01/
python scripts/quality_check.py report my_project/
```

### 5. Concatenation + Export

```bash
# Concatenate
./scripts/concat.sh my_project/assembly/ my_project/source/audio.aac my_project/output/final.mp4

# Multi-platform export
./scripts/export.sh my_project/output/final.mp4 my_project/output/
```

## 📁 Project Directory Structure

```
project/
├── project.yaml          # Ops configuration
├── client_assets/        # Raw assets
├── source/               # After preprocessing
├── segments/             # Segmented clips
├── clean/                # Clean candidates
├── branded/              # Branded candidates
├── fixed/                # Fixed segments
├── assembly/             # Concatenation intermediates
├── output/               # Final deliverables
├── versions/             # Version history
└── logs/                 # API logs + credits tracking
```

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

1. **Container type must match**: Can reference image + glass bottle footage = AI morphs bottle into can (44% failure rate)
2. **xfade outputs yuv444p**: Must add `format=yuv420p`, otherwise the player freezes after concatenation
3. **Final full video must be re-encoded**: Never use `-c copy` for the final output
4. **On API fail, check errorMsg first**: "Credit not enough" was misdiagnosed as instability — wasted 3 retry rounds
5. **S3 presigned URL: no Auth header**: Otherwise you get "Only one auth mechanism allowed"
6. **Segments ≤ 5s**: Seedance freezes in the second half for clips longer than 5s
7. **Alcohol prompt workaround**: Use "beverage container" instead of "beer"

## 📋 SOP Documentation

Full SOP available at [`docs/brand-replace-sop-v0.3.md`](docs/brand-replace-sop-v0.3.md), including:
- 9-step standard workflow
- Issue resolution decision tree
- Cost estimation model
- Prompt template library (5 categories)
- QA report template
- Hailar project complete timeline

## 🔧 Dependencies

- **ffmpeg** ≥ 5.0
- **Python** ≥ 3.10
- **requests** (`pip install requests`)
- **OpenCV** (optional, for numpy-based frozen frame detection): `pip install opencv-python numpy`
- **Video Generation API**: TopView/Seedance (primary), Kling/Runway (fallback)

## 📜 License

MIT

## 🙏 Acknowledgments

Developed and validated on the [OpenClaw](https://github.com/openclaw/openclaw) AI agent platform.