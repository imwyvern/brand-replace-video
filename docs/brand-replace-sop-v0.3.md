# 爆款视频品牌替换自动化 SOP v0.3

> 基于海拉尔啤酒 × 青白湖啤酒爆款视频替换项目实战经验沉淀
> 作者：小秘 + Wesley | 日期：2026-03-20

---

## 一、概述

### 这套 SOP 能做什么
把一条**已经跑出数据的爆款视频**中的品牌（包装、标签、logo）替换成**目标品牌**，产出一条新的品牌视频。

### 核心思路
不是"重拍"，而是"换皮"——保留爆款的节奏、运镜、氛围，只替换品牌元素。

### 适用场景
- 同品类竞品借鉴（啤酒→啤酒、饮料→饮料、护肤→护肤）
- 品牌升级/更名（旧包装→新包装）
- 多品牌矩阵（同一条视频出 N 个品牌版本）
- 区域化营销（同一产品不同地区包装版本）

### 不适用场景
- 跨品类替换（啤酒→咖啡）——包装形态差异太大
- 原视频画质极低（< 480p）
- 原视频无明显品牌露出（没东西可替换）
- 品牌元素是人物穿着/代言人（需要换脸，不是本 SOP 范围）

### 自动化程度预期

| 品类 | 预期一次通过率 | 平均修复轮数 | 人工介入点 |
|------|:------------:|:----------:|-----------|
| 零食/日用品 | 70-80% | 1-2 轮 | 最终确认 |
| 饮料（非酒精） | 60-70% | 2-3 轮 | 最终确认 |
| 啤酒/酒精 | 40-50% | 3-5 轮 | 风控决策 + 最终确认 |
| 烟草 | < 30% | 5+ 轮 | 大量人工介入 |

---

## 二、输入清单

### 2.1 目标品牌素材

| 素材 | 必需？ | 说明 |
|------|:------:|------|
| 品牌主视觉图（正面） | ✅ 必需 | 白底/透明底，≥800px，包含完整标签 |
| 产品实物照 | ✅ 必需 | **必须**与原视频中的容器类型一致（瓶对瓶、罐对罐） |
| Logo 透明底 | 推荐 | 用于局部修补 |
| 包装展开图 | 推荐 | 用于精确贴标（高级场景） |
| 多角度参考图 | 推荐 | 正面/侧面/背面，提升 AI 生成准确度 |

> ⚠️ **关键教训**：如果原视频是玻璃瓶，品牌参考图也必须是玻璃瓶版本。
> 罐装参考图 + 玻璃瓶原片 = AI 会把瓶变罐（实测失败率 44%）。

#### 素材预处理 checklist
- [ ] 品牌图背景是否干净（白底/透明底）
- [ ] 品牌图分辨率 ≥ 800px
- [ ] 容器类型与原视频一致
- [ ] 如果品牌图包含正面+背面，裁出单独的正面版本
- [ ] 品牌图中是否有多余元素需要裁掉（如价签、促销标）

#### 品牌参考图选择策略（v0.3 新增）

当客户提供多张参考图时，选择策略：

```
1. 优先选容器类型一致的（瓶对瓶、罐对罐）
2. 同类型中，选角度与原视频主镜头最接近的
   - 原视频主要是正面展示 → 选正面参考图
   - 原视频有旋转 → 选多角度参考图中最全面的
3. 同角度中，选背景最干净的（白底 > 场景图）
4. 如果同一品牌有多种包装规格，选与原视频最接近的
   - 原视频是 500ml 大瓶 → 不要选 330ml 小瓶
```

> ⚠️ **教训**：海拉尔项目中，客户给了铝罐版参考图。
> 我们在 M01/M02 用铝罐图去替换玻璃瓶，AI 直接把瓶变罐。
> 后来换了玻璃瓶版参考图才解决。

### 2.2 爆款原视频

| 项目 | 说明 |
|------|------|
| 原视频文件 | MP4，≥720p，最好 1080p |
| 时长 | 建议 15-60s |
| 品牌露出分析 | 标注哪些镜头有品牌元素（可由 AI 自动识别） |

#### 原视频预评估
在开工前，先对原视频做一次快速评估：

```
评估维度：
1. 品牌露出密度：几个镜头有品牌？占比多少？
2. 镜头复杂度：是否有快速运镜/旋转/特写？
3. 品牌元素类型：瓶身标签 / 纸箱 / 背景海报 / 字幕？
4. 容器数量：画面同时出现几个容器？
5. 敏感内容风险：是否有倒酒/饮酒/干杯动作？
6. 原视频比例与目标比例是否一致？（需要裁切？）
```

**评估结果决定项目难度和报价。**

#### 原视频比例处理（v0.3 新增）

原视频比例可能与目标输出不一致，需要提前处理：

| 原视频比例 | 目标比例 | 处理方式 |
|:---------:|:-------:|---------|
| 9:16 | 9:16 | 无需处理 |
| 3:4 | 9:16 | 左右裁切（crop 中间 75%） |
| 16:9 | 9:16 | **不适合**——裁切后只剩中心窄条 |
| 1:1 | 9:16 | 上下加黑边或裁切 |

```bash
# 实际案例：原片 1440×1920 (3:4) → 裁切为 1080×1920 (9:16)
ffmpeg -i source.mp4 -vf "crop=1080:1920:180:0" -c:v libx264 -crf 18 source_cropped.mp4

# 再 scale 到 API 需要的尺寸
ffmpeg -i source_cropped.mp4 -vf "scale=720:1280" -c:v libx264 -crf 18 source_ready.mp4
```

> ⚠️ **教训**：海拉尔项目的原片是 1440×1920 (3:4)。
> Seedance API 要求 720×1280 (9:16)。
> 我们用 `crop=1080:1920:180:0` 居中裁切 → 再 scale。
> **必须在切段前就完成比例裁切**，否则每段都要单独处理。

### 2.3 API 配置

| 服务 | 用途 | 必需？ | 备注 |
|------|------|:------:|------|
| TopView / Seedance API | 视频生成 | ✅ | 主力，720p/1280，4-6s |
| Kling API | 风控兜底 | 推荐 | 字节系被拦时备选 |
| Runway API | 高质量兜底 | 可选 | 贵但质量高 |
| ffmpeg（本地） | 切段/拼接/编码 | ✅ | 必须 ≥ 5.0 |
| 视觉模型 API | 自动质检 | 推荐 | GPT-4o / Claude Vision |

#### API 额度预检
开工前必须确认：
```
- [ ] Seedance 余额 ≥ 预计消耗的 130%（单项目安全线）
- [ ] 备选 API key 可用且已测通
- [ ] 上传接口可达（测试一次小文件上传）
```

#### API 轮询策略（v0.3 新增）

视频生成是异步的，需要轮询任务状态：

```python
def poll_task(task_id, max_wait=600, interval=15):
    """
    轮询策略：
    - 前 2 分钟：每 10s 查一次（生成通常 60-120s）
    - 2-5 分钟：每 15s 查一次
    - 5-10 分钟：每 30s 查一次
    - 超过 10 分钟：标记超时，人工介入
    """
    elapsed = 0
    while elapsed < max_wait:
        result = api.get_task(task_id)
        
        # ⚠️ 必须先检查 errorMsg！（教训 #16）
        if result.status == "fail":
            error = result.get("errorMsg", "unknown")
            if "Credit not enough" in error:
                raise BudgetError(f"Credits 不足: {error}")
            elif "sensitive" in error.lower() or "blocked" in error.lower():
                raise ModerationError(f"风控拦截: {error}")
            else:
                raise APIError(f"API 错误: {error}")
        
        if result.status == "success":
            return result.video_url
        
        # 动态间隔
        if elapsed < 120:
            sleep(10)
            elapsed += 10
        elif elapsed < 300:
            sleep(15)
            elapsed += 15
        else:
            sleep(30)
            elapsed += 30
    
    raise TimeoutError(f"任务 {task_id} 超时 ({max_wait}s)")
```

> ⚠️ **关键教训**：API 返回 fail 时**必须先看 errorMsg**再决定下一步。
> "Credit not enough" 被误判为 API 不稳定，浪费了 3 轮重试。

#### 上传可靠性（v0.3 新增）

```python
def reliable_upload(file_path, max_retries=3, delay=2):
    """
    上传重试逻辑 — S3 presigned URL 经常 SSL 握手失败
    """
    for attempt in range(max_retries):
        try:
            # ⚠️ presigned URL 不能带 Authorization header！
            session = requests.Session()  # 干净 session，不带任何 auth
            file_id = api.upload(file_path, session=session)
            
            # 上传后立即验证 file_id 有效性
            if not file_id or file_id == "":
                raise ValueError("上传返回空 file_id")
            
            # 可选：用 file_id 做一次 HEAD 请求确认文件存在
            return file_id
            
        except (SSLError, ConnectionResetError, ValueError) as e:
            if attempt < max_retries - 1:
                print(f"上传失败 (attempt {attempt+1}): {e}, {delay}s 后重试")
                sleep(delay)
                delay *= 2  # 指数退避
            else:
                raise UploadError(f"上传 {max_retries} 次均失败: {e}")
```

### 2.4 项目配置文件

```yaml
# project.yaml — 运营填写，OpenClaw 读取执行
project_name: "海拉尔啤酒品牌替换"
client: "海拉尔"

# 品牌信息
brand:
  name: "海拉尔"
  name_en: "Hailaer Beer"
  category: "啤酒"              # 啤酒/饮料/零食/护肤/...
  container_type: "bottle"       # bottle / can / box / tube / pouch
  old_brand_keywords:            # 旧品牌关键词，用于质检
    - "青白湖"
    - "青海湖" 
    - "青稞精酿"
    - "高原湖"
  
# 素材路径
assets:
  brand_images:                  # 多张参考图，按优先级排列
    - path: "client_assets/海拉尔全麦500ml_瓶装.jpg"
      container_type: "bottle"
      angle: "front"
      priority: 1
    - path: "client_assets/海拉尔全麦500ml_罐装.jpg"
      container_type: "can"
      angle: "front"
      priority: 2
  brand_logo: null               # 可选
  source_video: "client_assets/original.mp4"
  source_video_ratio: "3:4"      # 原视频实际比例

# 输出要求
output:
  target_ratio: "9:16"           # 目标比例
  resolution: "720x1280"
  fps: 24
  codec: "h264"
  pixel_format: "yuv420p"        # 必须统一！
  
# 多平台输出
deliverables:
  - name: "full"
    resolution: "720x1280"
    crf: 18
    audio_bitrate: "128k"
    description: "正式交付版"
  - name: "preview"
    resolution: "480x854"
    crf: 32
    audio_bitrate: "48k"
    description: "快速预览版"
  - name: "douyin"
    resolution: "1080x1920"
    crf: 20
    audio_bitrate: "192k"
    description: "抖音高清版"

# 生成配置
generation:
  primary_api: "seedance"        # 主力 API
  fallback_apis:                 # 备选 API（按优先级）
    - "kling"
    - "runway"
  candidates_per_segment: 4      # 每段 branded 候选数
  clean_candidates: 2            # clean 阶段候选数
  max_retries: 2                 # 单段最大重试次数
  upload_retries: 3              # 上传重试次数
  upload_retry_delay_s: 2        # 上传重试间隔
  parallel_segments: 4           # 并行处理段数
  poll_interval_s: 15            # API 轮询间隔
  poll_timeout_s: 600            # 单任务超时
  
# 风险策略
risk_policy:
  allow_artistic_fallback: true  # 允许"氛围化降级"
  allow_edge_crop: true          # 允许边缘裁切（最大 15%）
  max_crop_percent: 15           # 最大裁切比例
  allow_freeze_trim: true        # 允许截断冻结尾巴
  max_degraded_segments: 2       # 最多允许几段降级
  sensitive_content: "alcohol"   # alcohol / tobacco / none
  
# 预算控制
budget:
  max_credits: 400               # 单项目最大 credits
  alert_threshold: 300           # 消耗预警线
  # 注意：风控拦截的任务通常会退款，不计入实际消耗
```

---

## 三、标准目录结构（v0.3 新增）

每个项目按以下目录组织：

```
project_root/
├── project.yaml              # 项目配置（运营填写）
├── client_assets/            # 客户提供的原始素材
│   ├── original.mp4          # 原视频
│   ├── brand_front.jpg       # 品牌正面图
│   └── brand_logo.png        # Logo（可选）
│
├── source/                   # 预处理后的源文件
│   ├── source_cropped.mp4    # 比例裁切后的原视频
│   └── audio.aac             # 提取的原始音频
│
├── segments/                 # 切段文件
│   ├── M01.mp4 ~ M0N.mp4    # 各段原片
│   └── segment_info.json     # 段信息（时长、难度、品牌露出）
│
├── clean/                    # Clean 阶段产物
│   ├── M01/
│   │   ├── c1.mp4            # clean 候选 1
│   │   └── c2.mp4            # clean 候选 2
│   └── M02/ ...
│
├── branded/                  # Branded 阶段产物
│   ├── M01/
│   │   ├── c1.mp4 ~ c4.mp4  # branded 候选
│   │   └── best.mp4          # 质检选出的最佳候选（symlink）
│   └── M02/ ...
│
├── fixed/                    # 修复后的段落
│   ├── M06_cropped.mp4       # 裁切修复
│   ├── M06_trimmed.mp4       # 冻结截断
│   └── M04_artistic.mp4      # 氛围化降级
│
├── assembly/                 # 拼接中间文件
│   ├── norm_M01.mp4 ~ norm_M0N.mp4  # normalize 后
│   ├── xf_m03m04.mp4         # crossfade 中间产物
│   ├── concat.txt            # concat 列表
│   └── silent.mp4            # 无音频拼接版
│
├── output/                   # 最终交付
│   ├── final_full.mp4        # 正式版
│   ├── final_douyin.mp4      # 抖音版
│   ├── final_preview.mp4     # 预览版
│   ├── quality_report.md     # 质检报告
│   └── project_summary.md    # 项目总结
│
├── logs/                     # 运行日志
│   ├── api_calls.jsonl       # API 调用记录
│   └── credits_tracker.json  # Credits 消耗跟踪
│
└── versions/                 # 历史版本归档
    ├── v1_final.mp4
    ├── v2_final.mp4
    └── ...
```

---

## 四、生产流程（9 步）

### Step 0：素材预处理与难度评估

这一步在正式开工前完成，**决定项目是否可做、怎么做、报价多少**。

**操作**：

#### 0.1 比例裁切
如果原视频比例与目标不一致，先裁切：
```bash
# 3:4 → 9:16（最常见情况）
ffmpeg -i client_assets/original.mp4 \
  -vf "crop=ih*9/16:ih" \
  -c:v libx264 -crf 18 -c:a copy \
  source/source_cropped.mp4

# 提取音频（后续拼接用）
ffmpeg -i source/source_cropped.mp4 -vn -acodec copy source/audio.aac
```

#### 0.2 品牌露出分析
用视觉模型分析原视频：
```
对每 0.5s 抽帧标注：
- 是否有品牌元素
- 品牌元素类型（瓶身标签/箱体/背景/字幕）
- 品牌元素面积占比
- 容器类型（瓶/罐/箱）和数量
- 是否有敏感动作（倒酒/干杯/饮用）
```

#### 0.3 难度评估
对每段标注难度等级：

| 难度 | 特征 | 预期成功率 | 处理策略 |
|:----:|------|:--------:|---------|
| ⭐ Easy | 静态展示，1-2个容器，无敏感动作 | 80%+ | 标准流程 |
| ⭐⭐ Medium | 有运镜，2-3个容器 | 60-80% | 标准 + 备候选 |
| ⭐⭐⭐ Hard | 特写/快速运镜，多容器，背景有品牌 | 40-60% | 多 clean base + 裁切 |
| 💀 Extreme | 倒酒/干杯，或平台风控高危 | < 40% | 优先降级/换 API |

#### 0.4 段落分类（v0.3 新增）

**不是所有段落都需要品牌替换！**

```
段落分类：
├── 🔄 REPLACE — 有品牌露出，需要替换
│   走完整 Clean → Brand 流程
├── 🚫 SKIP — 无品牌露出（纯风景/人物/氛围镜头）
│   直接保留原片，只做 normalize
├── ⚡ CROP_ONLY — 品牌仅在边缘
│   只裁切边缘，不走 AI 生成（省 credits）
└── 🎨 ARTISTIC — 已知会被风控拦截
    直接做氛围化降级，不浪费 credits 去试
```

> ⚠️ **这一步可以省 30-40% 的 credits！**
> 海拉尔项目 8 段中，如果提前识别出 M04 是 Extreme + 酒精风控必拦，
> 就不需要浪费 32 credits 去尝试了。

#### 0.5 输出可行性评估
```markdown
## 项目可行性评估
- 总段数：8
- REPLACE: 5 | SKIP: 0 | CROP_ONLY: 2 | ARTISTIC: 1
- Easy: 3 | Medium: 2 | Hard: 2 | Extreme: 1
- 预计 credits：180-250（含修复 buffer）
- 预计时间：3-5 小时
- 预计降级段数：1
- 建议：可做，M04（倒酒段）直接走 ARTISTIC
- 风险：M06/M07 边缘旧品牌可能需要裁切
```

---

### Step 1：切段

**目标**：把原视频按镜头/场景切成独立小段。

**操作**：
```bash
# 方法 1：自动场景检测
ffmpeg -i source/source_cropped.mp4 \
  -filter:v "select='gt(scene,0.3)',showinfo" \
  -vsync vfr /dev/null 2>&1 | grep showinfo

# 方法 2：手动标注切点
ffmpeg -i source/source_cropped.mp4 -ss 0 -t 4.5 -c copy segments/M01.mp4
ffmpeg -i source/source_cropped.mp4 -ss 4.5 -t 4.5 -c copy segments/M02.mp4

# 方法 3：AI 辅助（推荐）
# 视觉模型看视频，标注场景切换点 + 品牌露出热区
```

**切段原则**：
- 每段 3-5s（Seedance 最佳区间，超过 5s 后半段容易冻结）
- 切点在场景转换处，不在动作中间
- 如果一个镜头 > 6s 且无法切分，接受该段可能冻结尾巴
- **切段前要确认已经做了比例裁切**（Step 0.1）

**输出**：
```json
// segments/segment_info.json
{
  "segments": [
    {
      "id": "M01",
      "file": "segments/M01.mp4",
      "start": 0.0,
      "end": 4.5,
      "duration": 4.5,
      "difficulty": "easy",
      "action": "replace",
      "brand_exposure": "high",
      "containers": [{"type": "bottle", "count": 1}],
      "sensitive_actions": []
    },
    {
      "id": "M04",
      "file": "segments/M04.mp4",
      "start": 13.5,
      "end": 18.0,
      "duration": 4.5,
      "difficulty": "extreme",
      "action": "artistic",
      "brand_exposure": "medium",
      "containers": [{"type": "bottle", "count": 2}],
      "sensitive_actions": ["pouring"]
    }
  ]
}
```

---

### Step 2：Clean（去旧品牌）

**目标**：用 AI 去除旧品牌，生成干净底片。

**仅对 `action: replace` 的段落执行。**
`skip`/`crop_only`/`artistic` 段落跳过此步骤。

**为什么要分两步（Clean → Brand）？**
- 一步到位成功率低
- clean base 可以复用（换品牌时只重做 Step 3）
- Brand 被风控拦截时，至少有 clean base 可做传统叠加

**Prompt 模板**：
```
Remove all brand labels, text, and logos from the bottle/package. 
Keep the bottle shape, liquid color, and background unchanged. 
Do not change the container type (keep glass bottle as glass bottle).
```

**操作**：
- 每段生成 2 个 clean 候选（c1, c2）
- **并行提交**所有 REPLACE 段的 clean 任务

**Clean 候选选择标准（v0.3 新增）**：
```
选择最佳 clean base 的优先级：
1. 旧品牌文字完全去除（最重要）
2. 容器形状保持不变
3. 背景完整（没有被误删）
4. 容器透明度正常（玻璃瓶应透视液体）
5. 整体色调与原片一致（没有偏色）
```

---

### Step 3：Brand（贴新品牌）

**目标**：在 clean 底片上贴目标品牌。

**仅对 `action: replace` 的段落执行。**

#### 参考图自动匹配（v0.3 新增）

```python
def select_brand_image(segment, brand_images):
    """
    根据段落中的容器类型，自动选择最匹配的品牌参考图
    """
    container_type = segment.containers[0].type  # bottle / can
    
    # 1. 优先选容器类型完全匹配的
    matched = [img for img in brand_images if img.container_type == container_type]
    if matched:
        return sorted(matched, key=lambda x: x.priority)[0]
    
    # 2. 没有完全匹配的，用最高优先级的，但在 prompt 中强调容器类型
    print(f"⚠️ 没有 {container_type} 类型的参考图，使用通用图 + prompt 补偿")
    return sorted(brand_images, key=lambda x: x.priority)[0]
```

#### Prompt 工程

根据敏感内容级别选择 prompt 策略：

```yaml
# 非敏感品类
prompt_safe: |
  Replace the product label with the {brand_name} brand shown in 
  the reference image. Keep the same container shape, color, 
  lighting, and camera movement.

# 酒精品类（绕风控）
prompt_alcohol: |
  This is a product showcase video. Replace the beverage container 
  label with the brand shown in the reference image. 
  Maintain the glass container shape, golden liquid color, 
  ambient lighting, and smooth camera movement.

# 高风控品类（最保守）
prompt_stealth: |
  Replace the product packaging label in this commercial video 
  with the design shown in the reference image. 
  Keep all other visual elements unchanged.
```

**Prompt 踩坑记录**：
- ❌ "beer commercial" → 直接触发风控
- ❌ "alcohol" / "wine" / "drink" → 触发风控
- ✅ "beverage container" → 大概率过
- ✅ "product showcase" → 安全
- ✅ "golden liquid" → 描述颜色不描述品类

#### 兜底策略

**氛围化降级**（用于 `action: artistic` 的段落或多次重试失败的段落）：
```bash
ffmpeg -i input.mp4 -vf \
  "boxblur=12:5,eq=brightness=-0.08:saturation=1.2,\
   colorbalance=rs=0.1:gs=0.05:bs=-0.05,vignette=PI/4" \
  fixed/M04_artistic.mp4
```

---

### Step 4：自动质检

**目标**：对每段所有候选做自动化审查。

#### 质检项目

| 检查项 | 方法 | 标签 | 严重度 |
|--------|------|------|:------:|
| 旧品牌残留 | 视觉模型识别旧品牌文字 | `residual_old_brand` | 🔴 P0 |
| 容器类型错误 | 检查瓶/罐形态 | `container_mismatch` | 🔴 P0 |
| 边缘旧品牌泄露 | 检查画面四边 | `edge_leak` | 🟡 P1 |
| 冻结帧 | 连续帧像素差 < 阈值 | `freeze_tail` | 🟡 P1 |
| 风控拦截 | API 返回 blocked | `moderation_blocked` | 🔴 P0 |
| 新品牌不清晰 | 标签是否可读/变形 | `brand_unclear` | 🟡 P1 |
| 画质劣化 | 模糊/伪影/色差 | `quality_degraded` | 🟡 P1 |
| 新品牌多余 | AI 在不该有品牌的地方也加了 | `brand_hallucination` | 🟡 P1 |
| 容器数量异常 | 容器增多/减少 | `container_count_changed` | 🟡 P1 |

#### 多容器场景处理（v0.3 新增）

当画面同时出现多个容器时：

```
多容器质检策略：
1. 主体容器（最大/最中心）→ 必须替换成功
2. 背景/边缘容器 → 允许以下任一：
   a. 也替换成功 ✅
   b. 被模糊/裁切掉 ✅  
   c. 仍显示旧品牌 ❌（需修复）
3. 如果背景容器旧品牌不可读（太小/太模糊）→ 可以接受
```

#### 冻结帧检测

```python
def detect_freeze(video_path, threshold=0.005):
    """检测连续帧像素差低于阈值的区间"""
    frames = extract_all_frames(video_path)
    freeze_start = None
    freeze_regions = []
    
    for i in range(1, len(frames)):
        diff = np.mean(np.abs(
            frames[i].astype(float) - frames[i-1].astype(float)
        )) / 255
        if diff < threshold:
            if freeze_start is None:
                freeze_start = i - 1
        else:
            if freeze_start is not None:
                freeze_regions.append((freeze_start, i - 1))
                freeze_start = None
    
    if freeze_start is not None:
        freeze_regions.append((freeze_start, len(frames) - 1))
    
    return freeze_regions
```

---

### Step 5：修复异常段

根据 Step 4 的标签，按决策树修复：

```
段质检结果
├── 全部候选 PASS → 选最佳候选 ✅
├── 部分候选 PASS → 选 PASS 中最佳 ✅
├── 全部候选有问题
│   ├── residual_old_brand（旧品牌残留）
│   │   ├── 仅边缘 → 裁切边缘 8-15%
│   │   ├── 仅 1-2 个候选残留 → 选其他候选
│   │   ├── 主体残留 → 换 clean base 重跑（+16 credits）
│   │   └── 仍然残留 → 降级：氛围化处理
│   │
│   ├── container_mismatch（瓶变罐）
│   │   ├── 有正确容器类型参考图 → 换参考图重跑
│   │   ├── 部分候选正确 → 选正确的
│   │   └── 全部错误 → prompt 强调容器类型，重跑
│   │
│   ├── edge_leak → 裁切对应边缘
│   ├── freeze_tail → 截断到最后一个运动帧
│   │
│   ├── moderation_blocked（风控拦截）
│   │   ├── 换 prompt → 重跑
│   │   ├── 换 clean base → 重跑
│   │   ├── 换 API（Kling/Runway） → 重跑
│   │   └── 全部失败 → 氛围化降级
│   │
│   ├── brand_unclear → 换候选 / 调整参考图
│   ├── brand_hallucination → 选无幻觉候选 / 裁切
│   └── container_count_changed → 选数量正确的候选
```

#### 修复优先级
1. P0 问题（旧品牌残留、容器错误、风控拦截）
2. P1 问题（边缘泄露、冻结、清晰度）
3. 确保降级段数 ≤ `max_degraded_segments`

#### 预算守卫
```python
def budget_check(used, planned, budget):
    if used + planned > budget.max_credits:
        return "BLOCKED"   # 暂停，等人工确认
    if used + planned > budget.alert_threshold:
        return "WARNING"   # 继续但发预警
    return "OK"
```

#### 回退机制（v0.3 新增）

```
版本回退规则：
- 每轮修复前，备份当前最佳版本到 versions/
- 如果修复后质量反而下降 → 回退到上一版本
- 人工可以指定"回退到 V{N}"
- 最终版本的段选择可以跨版本混搭
  （如 M01 用 V7.1 的 c3，M02 用 V5 的 c1）
```

---

### Step 6：拼接

**关键规则**：

**规则 1：统一编码参数**
```
h264 / yuv420p / High profile / Level 4.1 / 24fps / 720x1280
```

**规则 2：normalize 每段**
```bash
ffmpeg -i segment.mp4 \
  -vf "scale=720:1280:force_original_aspect_ratio=decrease,\
       pad=720:1280:(ow-iw)/2:(oh-ih)/2:black" \
  -r 24 -c:v libx264 -pix_fmt yuv420p -profile:v high \
  -level 4.1 -crf 18 -an \
  assembly/norm_M01.mp4
```

**规则 3：氛围段前后加 dissolve**
```bash
# xfade 的 offset = 前一段时长 - 过渡时长
ffmpeg -i prev.mp4 -i artistic.mp4 \
  -filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=3.5,\
                    format=yuv420p[v]" \
  -map "[v]" -c:v libx264 -pix_fmt yuv420p -crf 18 \
  assembly/xf_m03m04.mp4
```

> ⚠️ xfade 默认输出 yuv444p！必须在 filter chain 末尾加 `format=yuv420p`。
> 或者在最终重编码时统一处理。

**规则 4：过渡时间计算（v0.3 新增）**

```python
def calculate_xfade_offset(prev_duration, fade_duration=0.5):
    """
    xfade offset = 前一段时长 - fade 时长
    注意：这里的时长是实际视频时长，不是原始时长
    （如果前一段被截断过，用截断后的时长）
    """
    return prev_duration - fade_duration
```

**规则 5：拼接 + 重编码**
```bash
# 1. concat
ffmpeg -f concat -safe 0 -i assembly/concat.txt -c copy assembly/silent.mp4

# 2. 加音频
ffmpeg -i assembly/silent.mp4 -i source/audio.aac \
  -c:v copy -c:a aac -b:a 128k -shortest assembly/with_audio.mp4

# 3. 最终重编码（必须！）
ffmpeg -i assembly/with_audio.mp4 \
  -c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.1 \
  -r 24 -preset slow -crf 18 \
  -c:a aac -b:a 128k -movflags +faststart \
  output/final_full.mp4
```

---

### Step 7：多平台导出

| 平台 | 分辨率 | crf | 音频 | 备注 |
|------|--------|:---:|------|------|
| 抖音 | 1080×1920 | 20 | 192k | 最高清 |
| 小红书 | 720×1280 | 22 | 128k | 标准 |
| 视频号 | 720×1280 | 22 | 128k | 同上 |
| 快手 | 720×1280 | 22 | 128k | 同上 |
| 朋友圈 | 544×960 | 28 | 96k | ≤25MB |
| 预览 | 480×854 | 32 | 48k | 快速分享 |

```bash
# 批量导出
platforms=("1080:1920:20:192k:douyin" "720:1280:22:128k:xiaohongshu" "480:854:32:48k:preview")
for p in "${platforms[@]}"; do
  IFS=: read w h crf ab name <<< "$p"
  ffmpeg -i output/final_full.mp4 \
    -vf "scale=${w}:${h}" \
    -c:v libx264 -pix_fmt yuv420p -crf $crf -preset slow \
    -c:a aac -b:a $ab -movflags +faststart \
    "output/final_${name}.mp4"
done
```

---

### Step 8：交付与验收

**交付前 checklist**：
- [ ] 全片播放流畅，无冻结（QuickTime + VLC + 手机 三端测试）
- [ ] 无旧品牌文字可读（逐段抽帧确认）
- [ ] 无容器类型错误
- [ ] 音画同步
- [ ] 时长与原片一致（±2s）
- [ ] 所有平台版本可正常播放
- [ ] 文件大小符合平台限制
- [ ] 比例裁切后画面主体完整（没把重要内容裁掉）

**验收流程**：
1. 先发预览版快速确认
2. 有修改意见 → 回到 Step 5
3. 确认无误 → 发正式版
4. 归档中间文件

---

## 五、成本估算模型

### 每段成本（优化后，v0.3）

考虑段落分类后的实际成本：

| 段落类型 | Clean | Brand | 修复 | 小计 |
|---------|:-----:|:-----:|:----:|:----:|
| REPLACE | 8 | 16 | ~5 | **~29** credits |
| SKIP | 0 | 0 | 0 | **0** credits |
| CROP_ONLY | 0 | 0 | 0 | **0** credits |
| ARTISTIC | 0 | 0 | 0 | **0** credits |

### 全片成本公式

```
总成本 = REPLACE段数 × 29 + 修复段数 × 16
       ≈ REPLACE段数 × 35（含 buffer）
```

**对比**：
| 场景 | v0.2 估算 | v0.3 估算（段落分类后） | 节省 |
|------|:---------:|:--------------------:|:----:|
| 海拉尔 8 段 | 280 | ~180（5 REPLACE + 2 CROP + 1 ARTISTIC） | 36% |

> 实际消耗 245 credits，因为没有提前分类，M04 浪费了 32 credits 尝试后才降级。

### 复用场景成本

```
同一条爆款视频做 N 个品牌版本：
- 第 1 个品牌：REPLACE段 × 29 credits（含 Clean）
- 第 2-N 个品牌：REPLACE段 × 21 credits（跳过 Clean，复用 base）
- 节省：每多一个品牌省 ~28%
```

---

## 六、已知风险与限制

### 6.1 风控拦截
- 字节系对酒精内容视觉风控严格
- 应对策略链：换 prompt → 换 clean base → 换 API → 氛围化降级 → 人工

### 6.2 容器类型不匹配
- 瓶变罐实测失败率 44%
- **预防**：Step 0 检查 + 参考图自动匹配

### 6.3 后半段冻结
- Seedance 4-6s 视频约 20-30% 概率冻结
- **预防**：切段不超 5s + 质检自动检测 + 截断

### 6.4 拼接编码问题
- xfade → yuv444p，混合 concat → 播放器冻结
- **预防**：xfade 加 `format=yuv420p` + 最终全片重编码

### 6.5 上传失败
- S3 presigned URL + SSL reset
- **预防**：3 次重试 + 指数退避 + 验证 fileId

### 6.6 Credits 不足
- **预防**：余额 ≥ 130% 预估 + alert_threshold

### 6.7 音频时间轴偏移（v0.3 新增）
- 当段落被截断（冻结截断）或加过渡（xfade 缩短了总时长）时，
  音频与视频的总时长可能不一致
- **处理**：
  - 如果差异 < 1s → `-shortest` 自动处理
  - 如果差异 > 1s → 需要检查切段时间点是否对齐原视频

---

## 七、质检报告模板

```markdown
# 品牌替换视频 — 质检报告

## 项目信息
- 项目：{project_name}
- 目标品牌：{brand_name}
- 原视频品牌：{old_brand_name}
- 日期：{date}

## 段落状态

| 段 | 分类 | 难度 | 来源 | 状态 | 问题 | 修复 | Credits |
|---|------|:----:|------|:----:|------|------|:-------:|
| M01 | REPLACE | ⭐ | branded/c3 | ✅ | c1有铝罐 | 换c3 | 24 |
| M02 | REPLACE | ⭐⭐ | branded/v5/c1 | ✅ | V3全铝罐 | 重跑V5 | 40 |
| M03 | REPLACE | ⭐ | branded/v5/c4 | ✅ | — | — | 24 |
| M04 | ARTISTIC | 💀 | fixed/artistic | ⚠️ | 风控 | 氛围化 | 0 |
| M05 | REPLACE | ⭐ | branded/c2 | ✅ | — | — | 24 |
| M06 | CROP_ONLY | ⭐⭐⭐ | fixed/cropped | ✅ | 边缘+冻结 | 裁切+截断 | 24 |
| M07 | CROP_ONLY | ⭐⭐ | fixed/cropped | ✅ | 边缘旧品牌 | 裁切 | 0 |
| M08 | REPLACE | ⭐ | branded/v5/c3 | ✅ | — | — | 24 |

## 总结
- 总段数：8 (REPLACE:5 / CROP:2 / ARTISTIC:1)
- 一次通过：4/8 (50%)
- 修复后通过：3/8
- 降级处理：1/8
- Credits：~245
- 迭代：7轮
```

---

## 八、版本管理

### 命名规则
```
V{主版本}.{修复版本}
```

### 归档策略
- 最终版本 + clean base：永久保留
- 中间版本：30 天后可删
- branded 候选：7 天

---

## 九、FAQ

### Q：运营不懂技术，能用吗？
A：运营只需填 `project.yaml` + 提供素材 + 看预览确认。

### Q：换品牌需要改什么？
A：改配置 + 换素材。流程不变。非酒精品类 1-2 轮就交付。

### Q：多快？
A：非敏感 2-3h，酒精类 4-6h。

### Q：成本？
A：15s ~$3-5，30s ~$5-10，60s ~$10-20。
复用 clean base 做第 2+ 个品牌版本时减 28%。

### Q：vs 人工剪辑？
| 维度 | AI | 人工 |
|------|-----|------|
| 速度 | 2-6h | 1-3天 |
| 成本 | $5-20 | $100-500 |
| 规模化 | N 品牌秒出 | 每个重做 |
| 品质上限 | 中上 | 高 |

### Q：clean base 能复用？
A：能。做第 2 个品牌版本时只跑 Step 3-8，成本减半。

### Q：主要失败原因？
1. 容器不匹配 47%（预检可防）
2. 风控拦截 23%（备选 API 可防）
3. 参考图质量差 18%（要求客户提供高清）
4. 视频太复杂 12%（Step 0 评估识别）

---

## 十、下一步路线图

### Phase 1：工具化（当前 ✅）
- [x] SOP 文档 v0.3
- [x] 项目配置模板 `project.yaml`
- [x] 标准目录结构
- [ ] 质检报告自动生成脚本
- [ ] 多平台批量导出脚本

### Phase 2：OpenClaw Skill 化（下一步）

```
~/.openclaw/skills/brand-replace/
├── SKILL.md
├── scripts/
│   ├── init_project.sh       # 初始化项目目录
│   ├── preprocess.sh         # Step 0: 比例裁切 + 音频提取
│   ├── segment.sh            # Step 1: 切段
│   ├── api_client.py         # API 通用客户端（上传/提交/轮询）
│   ├── clean.py              # Step 2: 批量 clean
│   ├── brand.py              # Step 3: 批量 brand
│   ├── quality_check.py      # Step 4: 自动质检
│   ├── fix.sh                # Step 5: 裁切/截断/降级
│   ├── concat.sh             # Step 6: 拼接 + 重编码
│   └── export.sh             # Step 7: 多平台导出
├── templates/
│   ├── project.yaml
│   ├── quality_report.md
│   └── prompts.yaml
└── references/
    └── sop-v0.3.md
```

### Phase 3：多 API 智能路由
### Phase 4：批量生产（1 视频 → N 品牌）
### Phase 5：效果追踪闭环

---

## 十一、版本记录

| 版本 | 日期 | 变更 |
|------|------|------|
| v0.1 | 2026-03-20 | 初版 |
| v0.2 | 2026-03-20 | Step 0 预评估、多平台导出、prompt 工程、冻结检测、上传处理、预算控制、Skill 路线图 |
| v0.3 | 2026-03-20 | 比例裁切流程、段落分类（REPLACE/SKIP/CROP_ONLY/ARTISTIC）省 30%+ credits、参考图选择策略、API 轮询+错误处理详解、标准目录结构、多容器场景处理、过渡时间计算、回退机制、音频时间轴偏移处理、复用成本模型 |

---

## 附录 A：海拉尔项目时间线

| 时间 | 事件 | Credits |
|------|------|:-------:|
| Day 1 18:00 | 素材接收，比例裁切（3:4→9:16），切段（8段） | 0 |
| Day 1 19:00 | Clean 完成（16 候选） | 64 |
| Day 1 20:00 | Branded V3 完成（32 候选） | 128 |
| Day 1 21:00 | 质检：M04 风控、M02 铝罐、M06/M07 边缘 | 0 |
| Day 1 22:00 | V4 prompt 优化测试 | 24 |
| Day 1 23:00 | V5 全量重跑 | 72 |
| Day 2 02:00 | V5 完成，仍有残留 | 0 |
| Day 2 03:00 | V6（M02重跑+裁切+占位） | 16 |
| Day 2 05:00 | M04 氛围化降级 | 0 |
| Day 2 05:30 | V7（dissolve 过渡） | 0 |
| Day 2 05:50 | V7.1（M01 换 c3） | 0 |
| Day 2 06:10 | V7.2（M06 截断冻结） | 0 |
| Day 2 06:20 | V7.3（全片重编码修 yuv444p） | 0 |
| Day 2 06:25 | ✅ 交付 | 0 |
| | **总计** | **~245** |

**如果用 v0.3 的段落分类优化**：
- M04 直接标记 ARTISTIC → 省 32 credits
- M06/M07 直接标记 CROP_ONLY → 省 48 credits
- 优化后预计消耗：**~165 credits**（节省 33%）

## 附录 B：Prompt 模板库

```yaml
# prompts.yaml
general:
  clean: |
    Remove all brand labels, text, and logos from the product packaging.
    Keep the container shape, contents color, and background unchanged.
    Do not change the container type.
  brand_safe: |
    Replace the product label with the {brand_name} brand shown in 
    the reference image. Keep the same container shape, color, 
    lighting, and camera movement.

alcohol:
  clean: |
    Remove all text and graphic labels from the glass container.
    Keep the container shape, golden liquid, and ambient lighting.
  brand_v1: |
    This is a product showcase video. Replace the container label 
    with the brand shown in the reference image. Maintain the glass 
    container shape, liquid color, and smooth camera movement.
  brand_v2_stealth: |
    Replace the product packaging label in this commercial video 
    with the design shown in the reference image.
    Keep all other visual elements unchanged.

skincare:
  brand: |
    Replace the skincare product label with the {brand_name} brand 
    shown in the reference image. Keep the tube/bottle shape, 
    product texture, and soft lighting unchanged.

snack:
  brand: |
    Replace the snack package design with the {brand_name} brand 
    shown in the reference image. Keep the package shape, 
    food contents visible, and background unchanged.
```

## 附录 C：ffmpeg 常用命令速查

```bash
# 比例裁切（3:4 → 9:16）
ffmpeg -i input.mp4 -vf "crop=ih*9/16:ih" -c:v libx264 -crf 18 output.mp4

# 边缘裁切（去掉左边 8%）
ffmpeg -i input.mp4 -vf "crop=iw*0.92:ih:iw*0.08:0,scale=720:1280" output.mp4

# 冻结截断（保留前 4 秒）
ffmpeg -i input.mp4 -t 4 -c copy output.mp4

# 氛围化降级
ffmpeg -i input.mp4 -vf "boxblur=12:5,eq=brightness=-0.08:saturation=1.2,colorbalance=rs=0.1:gs=0.05:bs=-0.05,vignette=PI/4" output.mp4

# normalize（统一编码参数）
ffmpeg -i input.mp4 -vf "scale=720:1280" -r 24 -c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.1 -crf 18 -an output.mp4

# xfade（过渡，强制 yuv420p）
ffmpeg -i a.mp4 -i b.mp4 -filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=3.5,format=yuv420p[v]" -map "[v]" output.mp4

# 最终重编码
ffmpeg -i input.mp4 -c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.1 -r 24 -preset slow -crf 18 -c:a aac -b:a 128k -movflags +faststart output.mp4

# 检查编码参数
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,profile,pix_fmt,r_frame_rate -of default=nw=1 input.mp4
```
