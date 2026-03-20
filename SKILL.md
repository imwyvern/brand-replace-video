# Brand Replace — 爆款视频品牌替换

## Description
Automated brand replacement in viral videos. Takes a source video + brand assets, 
replaces old brand labels with new ones using AI video generation APIs.

Activate when user mentions: 品牌替换, brand replace, 换品牌, 贴牌, 视频换标, 
logo replacement, brand swap, 爆款视频.

## Workflow

1. **Init**: Read `project.yaml`, validate assets, create directory structure
2. **Preprocess**: Crop to target ratio, extract audio, analyze brand exposure
3. **Segment**: Split video into 3-5s clips at scene boundaries
4. **Classify**: Tag each segment as REPLACE / SKIP / CROP_ONLY / ARTISTIC
5. **Clean**: Remove old brand from REPLACE segments (2 candidates each)
6. **Brand**: Apply new brand to clean bases (4 candidates each)
7. **QC**: Auto-check all candidates for residual brand, container mismatch, freeze
8. **Fix**: Repair failed segments (crop / trim / retry / degrade)
9. **Concat**: Normalize → crossfade → concat → add audio → re-encode
10. **Export**: Multi-platform versions (Douyin / XHS / Preview)
11. **Report**: Generate quality report + project summary

## Required Tools
- `ffmpeg` ≥ 5.0 (local)
- Video generation API (Seedance / Kling / Runway)
- Vision model API for quality checking (optional but recommended)

## Configuration
Project config: `project.yaml` in project root.
See `references/sop-v0.3.md` §2.4 for full schema.

## Key Rules
- Always re-encode final output (`yuv420p`, `High` profile)
- Never use `-c copy` as final output format
- Check `errorMsg` on API failures before retrying
- Presigned URLs must NOT carry Authorization headers
- Container type in brand reference MUST match source video
- Max segment duration: 5s (prevents freeze tail)
- Budget guard: check credits before each generation batch

## References
- `references/sop-v0.3.md` — Full SOP documentation
- `templates/project.yaml` — Project config template
- `templates/prompts.yaml` — Prompt templates by category
- `templates/quality_report.md` — QC report template
