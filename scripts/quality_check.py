#!/usr/bin/env python3
"""
quality_check.py — 品牌替换自动质检

对每段的所有候选视频进行自动审查：
1. 冻结帧检测（像素差分析）
2. 编码参数检查（yuv420p / profile / fps）
3. 时长验证
4. 视觉质检（需配合视觉模型 API，可选）

Usage:
    # 单文件冻结检测
    python quality_check.py freeze video.mp4

    # 检查编码参数
    python quality_check.py codec video.mp4

    # 批量质检一个段的所有候选
    python quality_check.py batch branded/M01/ --expected-duration 4.5

    # 生成质检报告
    python quality_check.py report project_root/ -o quality_report.md
"""

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


# ─── Data Models ─────────────────────────────────────────────

@dataclass
class Issue:
    tag: str          # residual_old_brand, container_mismatch, freeze_tail, etc.
    severity: str     # P0, P1, P2
    frame: Optional[int] = None
    timestamp: Optional[float] = None
    detail: str = ""

    def __str__(self):
        loc = f"@{self.timestamp:.1f}s" if self.timestamp else ""
        return f"[{self.severity}] {self.tag}{loc}: {self.detail}"


@dataclass
class CandidateReport:
    segment_id: str
    candidate: str       # c1, c2, c3, c4
    path: str
    duration: float = 0
    codec: str = ""
    pix_fmt: str = ""
    profile: str = ""
    fps: float = 0
    issues: list = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not any(i.severity == "P0" for i in self.issues)

    @property
    def score(self) -> int:
        """越低越好：P0=100, P1=10, P2=1"""
        return sum(
            {"P0": 100, "P1": 10, "P2": 1}.get(i.severity, 0)
            for i in self.issues
        )


# ─── Freeze Detection ───────────────────────────────────────

def detect_freeze_ffmpeg(video_path: str, threshold: float = 0.005,
                         min_freeze_frames: int = 3) -> list[dict]:
    """
    用 ffmpeg 的 freezedetect 滤镜检测冻结区间

    比逐帧 numpy 比较高效得多，适合批量使用。
    """
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vf", f"freezedetect=n={threshold}:d=0.1",
        "-f", "null", "/dev/null"
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    stderr = result.stderr

    freezes = []
    current_start = None

    for line in stderr.split("\n"):
        if "freeze_start" in line:
            try:
                start = float(line.split("freeze_start:")[1].strip().split()[0])
                current_start = start
            except (IndexError, ValueError):
                pass
        elif "freeze_end" in line and current_start is not None:
            try:
                end = float(line.split("freeze_end:")[1].strip().split()[0])
                duration = end - current_start
                freezes.append({
                    "start": round(current_start, 3),
                    "end": round(end, 3),
                    "duration": round(duration, 3),
                })
                current_start = None
            except (IndexError, ValueError):
                pass

    # 如果最后一段冻结到结尾
    if current_start is not None:
        video_dur = get_duration(video_path)
        freezes.append({
            "start": round(current_start, 3),
            "end": round(video_dur, 3),
            "duration": round(video_dur - current_start, 3),
        })

    return freezes


def detect_freeze_numpy(video_path: str, threshold: float = 0.005,
                        sample_interval: int = 3) -> list[dict]:
    """
    逐帧 numpy 像素差检测（更精确但更慢）

    用于 ffmpeg freezedetect 结果不确定时的二次验证。
    """
    try:
        import cv2
        import numpy as np
    except ImportError:
        print("⚠️ OpenCV not available, falling back to ffmpeg freezedetect")
        return detect_freeze_ffmpeg(video_path, threshold)

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    freeze_regions = []
    freeze_start = None
    prev_frame = None

    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % sample_interval == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(float)
            if prev_frame is not None:
                diff = np.mean(np.abs(gray - prev_frame)) / 255.0
                if diff < threshold:
                    if freeze_start is None:
                        freeze_start = frame_idx - sample_interval
                else:
                    if freeze_start is not None:
                        freeze_regions.append({
                            "start": round(freeze_start / fps, 3),
                            "end": round((frame_idx - sample_interval) / fps, 3),
                            "duration": round((frame_idx - sample_interval - freeze_start) / fps, 3),
                        })
                        freeze_start = None
            prev_frame = gray

        frame_idx += 1

    if freeze_start is not None:
        freeze_regions.append({
            "start": round(freeze_start / fps, 3),
            "end": round(frame_idx / fps, 3),
            "duration": round((frame_idx - freeze_start) / fps, 3),
        })

    cap.release()
    return [f for f in freeze_regions if f["duration"] > 0.3]


# ─── Codec Check ─────────────────────────────────────────────

def get_codec_info(video_path: str) -> dict:
    """获取视频编码信息"""
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries",
        "stream=codec_name,profile,pix_fmt,r_frame_rate,width,height,level",
        "-of", "json",
        video_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    if result.returncode != 0:
        return {}
    data = json.loads(result.stdout)
    streams = data.get("streams", [{}])
    if not streams:
        return {}
    s = streams[0]
    fps_str = s.get("r_frame_rate", "24/1")
    try:
        num, den = fps_str.split("/")
        fps = float(num) / float(den)
    except (ValueError, ZeroDivisionError):
        fps = 24.0

    return {
        "codec": s.get("codec_name", ""),
        "profile": s.get("profile", ""),
        "pix_fmt": s.get("pix_fmt", ""),
        "width": s.get("width", 0),
        "height": s.get("height", 0),
        "fps": round(fps, 2),
        "level": s.get("level", 0),
    }


def get_duration(video_path: str) -> float:
    """获取视频时长(秒)"""
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1",
        video_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    try:
        return float(result.stdout.strip())
    except ValueError:
        return 0


# ─── Quality Check Pipeline ─────────────────────────────────

def check_candidate(video_path: str, segment_id: str, candidate_name: str,
                    expected_duration: Optional[float] = None,
                    expected_pix_fmt: str = "yuv420p",
                    expected_fps: float = 24.0) -> CandidateReport:
    """
    对单个候选视频执行全部自动质检
    """
    report = CandidateReport(
        segment_id=segment_id,
        candidate=candidate_name,
        path=video_path,
    )

    # 1. 编码参数检查
    codec_info = get_codec_info(video_path)
    if not codec_info:
        report.issues.append(Issue(
            tag="codec_error", severity="P0",
            detail="Cannot read codec info",
        ))
        return report

    report.codec = codec_info["codec"]
    report.pix_fmt = codec_info["pix_fmt"]
    report.profile = codec_info["profile"]
    report.fps = codec_info["fps"]
    report.duration = get_duration(video_path)

    # pix_fmt 检查
    if codec_info["pix_fmt"] != expected_pix_fmt:
        report.issues.append(Issue(
            tag="pix_fmt_mismatch", severity="P1",
            detail=f"Expected {expected_pix_fmt}, got {codec_info['pix_fmt']}. "
                   f"Will cause issues when concatenating with -c copy.",
        ))

    # FPS 检查
    if abs(codec_info["fps"] - expected_fps) > 0.5:
        report.issues.append(Issue(
            tag="fps_mismatch", severity="P1",
            detail=f"Expected {expected_fps}fps, got {codec_info['fps']}fps",
        ))

    # 2. 时长检查
    if expected_duration:
        diff = abs(report.duration - expected_duration)
        if diff > 2.0:
            report.issues.append(Issue(
                tag="duration_mismatch", severity="P1",
                detail=f"Expected ~{expected_duration:.1f}s, got {report.duration:.1f}s "
                       f"(diff={diff:.1f}s)",
            ))

    # 3. 冻结帧检测
    freezes = detect_freeze_ffmpeg(video_path)
    for f in freezes:
        # 仅在后半段的冻结算问题（Seedance 典型症状）
        if f["start"] > report.duration * 0.5 and f["duration"] > 0.5:
            report.issues.append(Issue(
                tag="freeze_tail", severity="P1",
                timestamp=f["start"],
                detail=f"Frozen from {f['start']:.1f}s to {f['end']:.1f}s "
                       f"({f['duration']:.1f}s). Trim to {f['start']:.1f}s.",
            ))

    return report


def check_segment_candidates(segment_dir: str | Path, segment_id: str,
                             expected_duration: Optional[float] = None,
                             prefix: str = "c") -> list[CandidateReport]:
    """检查一个段的所有候选"""
    segment_dir = Path(segment_dir)
    reports = []

    candidates = sorted(segment_dir.glob(f"{prefix}*.mp4"))
    if not candidates:
        # 也试试 branded_c*.mp4 / clean_c*.mp4 格式
        candidates = sorted(segment_dir.glob("*_c*.mp4"))

    for c in candidates:
        if "_mid" in c.name:
            continue  # 跳过中间帧预览图
        name = c.stem
        report = check_candidate(
            str(c), segment_id, name,
            expected_duration=expected_duration,
        )
        reports.append(report)

    return reports


def select_best(reports: list[CandidateReport]) -> Optional[CandidateReport]:
    """从候选列表中选最佳（分数最低 = 问题最少）"""
    if not reports:
        return None
    passed = [r for r in reports if r.passed]
    if passed:
        return min(passed, key=lambda r: r.score)
    # 没有完全通过的，选问题最少的
    return min(reports, key=lambda r: r.score)


# ─── Report Generation ──────────────────────────────────────

def generate_report(all_reports: dict[str, list[CandidateReport]],
                    project_name: str = "",
                    brand_name: str = "") -> str:
    """生成 markdown 质检报告"""
    lines = [
        "# 品牌替换视频 — 质检报告\n",
        f"- 项目：{project_name}",
        f"- 品牌：{brand_name}",
        f"- 生成时间：{__import__('time').strftime('%Y-%m-%d %H:%M')}\n",
        "## 段落状态\n",
        "| 段 | 候选数 | 最佳 | 状态 | 问题 |",
        "|---|:------:|------|:----:|------|",
    ]

    total = 0
    passed = 0
    degraded = 0

    for seg_id in sorted(all_reports.keys()):
        reports = all_reports[seg_id]
        total += 1
        best = select_best(reports)
        if not best:
            lines.append(f"| {seg_id} | 0 | — | ❌ | 无候选 |")
            continue

        if best.passed:
            passed += 1
            status = "✅"
        else:
            degraded += 1
            status = "⚠️"

        issues_str = "; ".join(str(i) for i in best.issues[:3]) if best.issues else "—"
        lines.append(
            f"| {seg_id} | {len(reports)} | {best.candidate} | {status} | {issues_str} |"
        )

    lines.extend([
        "\n## 总结\n",
        f"- 总段数：{total}",
        f"- 通过：{passed}/{total} ({passed/total*100:.0f}%)" if total else "- 通过：0",
        f"- 需修复/降级：{degraded}/{total}",
    ])

    return "\n".join(lines)


# ─── CLI ─────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="品牌替换自动质检")
    sub = parser.add_subparsers(dest="cmd")

    # 冻结检测
    fr = sub.add_parser("freeze", help="Detect freeze in a video")
    fr.add_argument("video", help="Video path")
    fr.add_argument("--threshold", type=float, default=0.005)
    fr.add_argument("--numpy", action="store_true", help="Use numpy method")

    # 编码检查
    co = sub.add_parser("codec", help="Check codec info")
    co.add_argument("video", help="Video path")

    # 批量质检
    ba = sub.add_parser("batch", help="Check all candidates in a segment dir")
    ba.add_argument("dir", help="Segment directory")
    ba.add_argument("--segment-id", default="")
    ba.add_argument("--expected-duration", type=float, default=None)

    # 生成报告
    rp = sub.add_parser("report", help="Generate quality report for project")
    rp.add_argument("project_dir", help="Project root directory")
    rp.add_argument("-o", "--output", default="quality_report.md")

    args = parser.parse_args()

    if args.cmd == "freeze":
        if args.numpy:
            freezes = detect_freeze_numpy(args.video, args.threshold)
        else:
            freezes = detect_freeze_ffmpeg(args.video, args.threshold)
        if freezes:
            for f in freezes:
                print(f"❄️  {f['start']:.1f}s → {f['end']:.1f}s ({f['duration']:.1f}s)")
        else:
            print("✅ No freeze detected")

    elif args.cmd == "codec":
        info = get_codec_info(args.video)
        dur = get_duration(args.video)
        print(f"Codec:    {info.get('codec', '?')}")
        print(f"Profile:  {info.get('profile', '?')}")
        print(f"Pix fmt:  {info.get('pix_fmt', '?')}")
        print(f"Size:     {info.get('width', '?')}x{info.get('height', '?')}")
        print(f"FPS:      {info.get('fps', '?')}")
        print(f"Duration: {dur:.2f}s")

    elif args.cmd == "batch":
        seg_dir = Path(args.dir)
        seg_id = args.segment_id or seg_dir.name
        reports = check_segment_candidates(
            seg_dir, seg_id,
            expected_duration=args.expected_duration,
        )
        best = select_best(reports)
        for r in reports:
            marker = "👑" if best and r.candidate == best.candidate else "  "
            status = "✅" if r.passed else "⚠️"
            issues = f" — {', '.join(str(i) for i in r.issues)}" if r.issues else ""
            print(f"{marker} {r.candidate}: {status} {r.duration:.1f}s "
                  f"{r.pix_fmt} {r.fps}fps{issues}")

    elif args.cmd == "report":
        project = Path(args.project_dir)
        branded_dir = project / "branded"
        all_reports = {}
        if branded_dir.exists():
            for seg_dir in sorted(branded_dir.iterdir()):
                if seg_dir.is_dir():
                    reports = check_segment_candidates(seg_dir, seg_dir.name)
                    if reports:
                        all_reports[seg_dir.name] = reports
        md = generate_report(all_reports)
        out = project / "output" / args.output
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md)
        print(f"📊 Report written to {out}")
        print(md)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
