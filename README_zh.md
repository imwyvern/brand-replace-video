<div align="center">

# 🎬 Brand Replace Video

**AI 驱动的爆款视频品牌替换工作流**
**任何品牌 · 任何风格 · 可交付产出**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![ffmpeg](https://img.shields.io/badge/ffmpeg-5.0+-orange.svg)](https://ffmpeg.org)

[English](README.md) · 中文

</div>

> 把爆款视频中的旧品牌替换为目标品牌，保留原视频的节奏、运镜和氛围。

基于实际项目经验沉淀：海拉尔啤酒 × 青白湖啤酒爆款视频替换（8 段 30s，7 轮迭代，最终交付）。

---

## ✨ 特性

- **两步法**：Clean（去旧品牌）→ Brand（贴新品牌），成功率高于一步到位
- **段落分类**：REPLACE / SKIP / CROP_ONLY / ARTISTIC，节省 30%+ credits
- **自动质检**：冻结帧检测、编码参数校验、候选自动排序
- **异常修复决策树**：旧品牌残留、瓶变罐、风控拦截、冻结尾巴……每种问题有固定修复路径
- **多平台导出**：抖音 / 小红书 / 快手 / 视频号 / 朋友圈一键导出
- **预算控制**：Credits 追踪 + 预警 + 超限暂停
- **可复用 Clean Base**：同一爆款做 N 个品牌版本时，第 2+ 个品牌成本减 28%

## 📊 效果数据

| 指标 | 数值 |
|------|------|
| 单条 30s 视频成本 | ~250 credits ($5-10) |
| 生产时间 | 2-6 小时 |
| 一次通过率（非酒精） | 70-80% |
| 一次通过率（酒精类） | 40-50% |
| vs 人工剪辑成本 | 节省 90%+ |

## 🏗 架构

```
运营填写 project.yaml
        ↓
Step 0: 素材预处理 → 比例裁切 + 难度评估
Step 1: 切段 → 3-5s 小段
Step 2: Clean → 去旧品牌（2 候选/段）
Step 3: Brand → 贴新品牌（4 候选/段）
Step 4: 自动质检 → 打标签 + 选最佳
Step 5: 修复异常段 → 裁切/截断/降级/重跑
Step 6: 拼接 → normalize + crossfade + 重编码
Step 7: 多平台导出
Step 8: 交付验收
```

## 🚀 快速开始

### 1. 初始化项目

```bash
./scripts/init_project.sh my_project/
```

### 2. 填写配置

编辑 `my_project/project.yaml`：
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

### 3. 预处理

```bash
# 比例裁切（3:4 → 9:16）
./scripts/preprocess.sh my_project/client_assets/original.mp4 9:16 my_project/source/

# 切段
./scripts/segment.sh auto my_project/source/source_cropped.mp4 my_project/segments/
```

### 4. 生成 + 质检

```python
from scripts.api_client import TopViewClient, CreditsTracker

tracker = CreditsTracker.load("my_project/logs/credits_tracker.json")
client = TopViewClient(api_key="...", uid="...", tracker=tracker)

# 上传 + 提交 + 轮询
fid = client.upload("my_project/segments/M01.mp4")
result = client.submit_and_poll(fid, prompt="...", label="M01-clean")
client.download(result, "my_project/clean/M01/")
```

```bash
# 质检
python scripts/quality_check.py batch my_project/branded/M01/
python scripts/quality_check.py report my_project/
```

### 5. 拼接 + 导出

```bash
# 拼接
./scripts/concat.sh my_project/assembly/ my_project/source/audio.aac my_project/output/final.mp4

# 多平台导出
./scripts/export.sh my_project/output/final.mp4 my_project/output/
```

## 📁 项目目录结构

```
project/
├── project.yaml          # 运营配置
├── client_assets/        # 原始素材
├── source/               # 预处理后
├── segments/             # 切段
├── clean/                # Clean 候选
├── branded/              # Branded 候选
├── fixed/                # 修复后的段
├── assembly/             # 拼接中间文件
├── output/               # 最终交付
├── versions/             # 历史版本
└── logs/                 # API 日志 + credits 追踪
```

## 🛠 脚本说明

| 脚本 | 用途 | 行数 |
|------|------|:----:|
| `api_client.py` | TopView/Seedance API 客户端 | 498 |
| `quality_check.py` | 自动质检（冻结/编码/时长） | 480 |
| `preprocess.sh` | 比例裁切 + 音频提取 | 88 |
| `segment.sh` | 自动/手动切段 | 135 |
| `concat.sh` | 拼接 + crossfade + 重编码 | 162 |
| `export.sh` | 多平台批量导出 | 44 |
| `init_project.sh` | 初始化项目目录 | 40 |

## ⚠️ 关键教训（血泪经验）

1. **容器类型必须匹配**：罐装参考图 + 玻璃瓶原片 = AI 把瓶变罐（失败率 44%）
2. **xfade 输出 yuv444p**：必须加 `format=yuv420p`，否则拼接后播放器冻结
3. **最终全片必须重编码**：不要用 `-c copy` 作为最终输出
4. **API fail 先看 errorMsg**："Credit not enough" 被误判为不稳定，浪费 3 轮重试
5. **S3 presigned URL 不带 Auth**：否则报 "Only one auth mechanism allowed"
6. **切段不超 5s**：Seedance 超过 5s 后半段容易冻结
7. **酒精类 prompt 绕词**：用 "beverage container" 不用 "beer"

## 📋 SOP 文档

完整 SOP 见 [`docs/brand-replace-sop-v0.3.md`](docs/brand-replace-sop-v0.3.md)，包含：
- 9 步标准流程
- 异常修复决策树
- 成本估算模型
- Prompt 模板库（5 品类）
- 质检报告模板
- 海拉尔项目完整时间线

## 🔧 依赖

- **ffmpeg** ≥ 5.0
- **Python** ≥ 3.10
- **requests** (`pip install requests`)
- **OpenCV** (可选，用于 numpy 冻结检测)：`pip install opencv-python numpy`
- **视频生成 API**：TopView/Seedance（主力）、Kling/Runway（备选）

## 📜 License

MIT

## 🙏 致谢

基于 [OpenClaw](https://github.com/openclaw/openclaw) AI agent 平台开发和验证。
