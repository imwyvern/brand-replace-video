#!/usr/bin/env python3
"""
api_client.py — 品牌替换通用 API 客户端

支持：
- TopView/Seedance API（主力）
- 文件上传（含 S3 presigned URL 重试逻辑）
- 任务提交 + 分阶段轮询
- Credits 追踪
- errorMsg 解析

Usage:
    from api_client import TopViewClient
    client = TopViewClient(api_key="...", uid="...")
    fid = client.upload("video.mp4")
    task_id = client.submit_clean(fid, prompt="...", duration=4)
    result = client.poll(task_id)
    paths = client.download(result, output_dir="clean/M01")
"""

import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import requests


# ─── Exceptions ──────────────────────────────────────────────

class BudgetError(Exception):
    """Credits 不足"""
    pass


class ModerationError(Exception):
    """风控拦截"""
    pass


class UploadError(Exception):
    """上传失败"""
    pass


class TaskTimeoutError(Exception):
    """任务超时"""
    pass


# ─── Credits Tracker ─────────────────────────────────────────

@dataclass
class CreditsTracker:
    """追踪 credits 消耗"""
    total_used: float = 0
    total_refunded: float = 0
    by_step: dict = field(default_factory=lambda: {"clean": 0, "brand": 0, "fix": 0})
    by_segment: dict = field(default_factory=dict)
    budget_max: Optional[float] = None
    budget_alert: Optional[float] = None
    _path: Optional[Path] = None

    @classmethod
    def load(cls, path: str | Path) -> "CreditsTracker":
        p = Path(path)
        if p.exists():
            data = json.loads(p.read_text())
            tracker = cls(**{k: v for k, v in data.items() if not k.startswith("_")})
        else:
            tracker = cls()
        tracker._path = p
        return tracker

    def save(self):
        if self._path:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "total_used": self.total_used,
                "total_refunded": self.total_refunded,
                "by_step": self.by_step,
                "by_segment": self.by_segment,
                "budget_max": self.budget_max,
                "budget_alert": self.budget_alert,
            }
            self._path.write_text(json.dumps(data, indent=2, ensure_ascii=False))

    def add(self, credits: float, step: str, segment: str):
        self.total_used += credits
        self.by_step[step] = self.by_step.get(step, 0) + credits
        self.by_segment[segment] = self.by_segment.get(segment, 0) + credits
        self.save()

    def check_budget(self, planned: float) -> str:
        """返回 OK / WARNING / BLOCKED"""
        if self.budget_max and self.total_used + planned > self.budget_max:
            return "BLOCKED"
        if self.budget_alert and self.total_used + planned > self.budget_alert:
            return "WARNING"
        return "OK"

    @property
    def net_used(self) -> float:
        return self.total_used - self.total_refunded


# ─── TopView Client ──────────────────────────────────────────

class TopViewClient:
    """TopView/Seedance API 客户端"""

    BASE_URL = "https://api.topview.ai"

    def __init__(self, api_key: str, uid: str, tracker: Optional[CreditsTracker] = None):
        self.api_key = api_key
        self.uid = uid
        self.tracker = tracker or CreditsTracker()
        self._headers = {
            "Authorization": f"Bearer {api_key}",
            "Topview-Uid": uid,
        }
        self._headers_json = {
            **self._headers,
            "Content-Type": "application/json",
        }

    @classmethod
    def from_env(cls, tracker: Optional[CreditsTracker] = None) -> "TopViewClient":
        """从环境变量创建"""
        api_key = os.environ.get("TOPVIEW_API_KEY")
        uid = os.environ.get("TOPVIEW_UID")
        if not api_key or not uid:
            raise ValueError(
                "Set TOPVIEW_API_KEY and TOPVIEW_UID environment variables.\n"
                "Or pass api_key and uid directly to TopViewClient()."
            )
        return cls(api_key, uid, tracker)

    def _log(self, msg: str):
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    # ─── Upload ──────────────────────────────────────────────

    def upload(self, filepath: str | Path, max_retries: int = 3,
               retry_delay: float = 2.0) -> str:
        """
        上传文件到 TopView S3，返回 fileId

        ⚠️ 教训：
        1. S3 presigned URL 上传可能 SSL 握手被 reset
        2. presigned URL 不能带 Authorization header
        3. 上传成功后必须验证 fileId 有效性
        """
        filepath = Path(filepath)
        ext = filepath.suffix.lower().lstrip(".")
        fmt_map = {"jpg": "jpg", "jpeg": "jpg", "png": "png", "mp4": "mp4"}
        fmt = fmt_map.get(ext, ext)
        ct_map = {
            "mp4": "video/mp4",
            "jpg": "image/jpeg",
            "png": "image/png",
        }
        content_type = ct_map.get(fmt, "application/octet-stream")

        for attempt in range(max_retries):
            try:
                # 1. 获取上传凭证
                r = requests.get(
                    f"{self.BASE_URL}/v1/upload/credential",
                    params={"format": fmt},
                    headers=self._headers,
                    timeout=15,
                )
                r.raise_for_status()
                cred = r.json().get("data") or r.json().get("result")
                if not cred:
                    raise UploadError(f"No credential in response: {r.json()}")

                file_id = cred["fileId"]
                upload_url = cred["uploadUrl"]

                # 2. 上传到 S3 presigned URL
                # ⚠️ 用干净的 requests.Session()，不带 Authorization header！
                data = filepath.read_bytes()
                upload_session = requests.Session()  # 不带任何 auth
                r2 = upload_session.put(
                    upload_url,
                    data=data,
                    headers={"Content-Type": content_type},
                    timeout=300,
                )
                r2.raise_for_status()

                # 3. 等待上传确认
                for _ in range(10):
                    r3 = requests.get(
                        f"{self.BASE_URL}/v1/upload/check",
                        params={"fileId": file_id},
                        headers=self._headers,
                        timeout=15,
                    )
                    if r3.json().get("result"):
                        size_mb = len(data) / 1024 / 1024
                        self._log(f"✅ Uploaded {filepath.name} → {file_id} ({size_mb:.1f}MB)")
                        return file_id
                    time.sleep(2)

                # 确认超时但 fileId 存在，可能可用
                self._log(f"⚠️ Upload check timeout for {file_id}, using anyway")
                return file_id

            except (requests.exceptions.SSLError,
                    requests.exceptions.ConnectionError,
                    UploadError) as e:
                delay = retry_delay * (2 ** attempt)
                if attempt < max_retries - 1:
                    self._log(f"⚠️ Upload attempt {attempt + 1} failed: {e}, "
                              f"retrying in {delay:.0f}s...")
                    time.sleep(delay)
                else:
                    raise UploadError(
                        f"Failed to upload {filepath} after {max_retries} attempts: {e}"
                    )

        # Should not reach here
        raise UploadError(f"Upload failed: {filepath}")

    # ─── Submit ──────────────────────────────────────────────

    def submit(
        self,
        video_fid: str,
        prompt: str,
        negative_prompt: str = "",
        count: int = 4,
        duration: int = 4,
        reference_image_fid: Optional[str] = None,
        model: str = "Standard",
    ) -> str:
        """
        提交视频生成任务，返回 taskId

        Args:
            video_fid: 上传后的视频 fileId
            prompt: 正向 prompt
            negative_prompt: 反向 prompt
            count: 候选数量
            duration: 视频时长(秒)
            reference_image_fid: 品牌参考图 fileId（Step 3 用）
            model: 模型选择（Standard / Pro）
        """
        # 预算检查
        estimated_cost = count * 4.0  # Standard: 4 credits per candidate
        budget_status = self.tracker.check_budget(estimated_cost)
        if budget_status == "BLOCKED":
            raise BudgetError(
                f"预算不足！已用 {self.tracker.total_used}/{self.tracker.budget_max}, "
                f"本次需要 {estimated_cost} credits"
            )
        if budget_status == "WARNING":
            self._log(f"⚠️ 预算预警：已用 {self.tracker.total_used}/{self.tracker.budget_alert}")

        payload = {
            "model": model,
            "prompt": prompt,
            "negativePrompt": negative_prompt,
            "inputVideos": [{"fileId": video_fid, "name": "Video1"}],
            "aspectRatio": "9:16",
            "resolution": 720,
            "duration": duration,
            "generatingCount": count,
        }

        # 如果有品牌参考图，加入 inputImages
        if reference_image_fid:
            payload["inputImages"] = [
                {"fileId": reference_image_fid, "name": "Image1"}
            ]

        for attempt in range(3):
            try:
                r = requests.post(
                    f"{self.BASE_URL}/v1/common_task/omni_reference/task/submit",
                    headers=self._headers_json,
                    json=payload,
                    timeout=30,
                )
                r.raise_for_status()
                data = r.json()
                result = data.get("data") or data.get("result") or {}
                task_id = result.get("taskId")
                if task_id:
                    self._log(f"🚀 Task submitted: {task_id}")
                    return task_id
                self._log(f"Submit attempt {attempt + 1}: {data.get('message', str(data)[:200])}")
            except Exception as e:
                self._log(f"Submit error: {e}")
            time.sleep(5 * (2 ** attempt))

        raise RuntimeError("Failed to submit task after 3 attempts")

    # ─── Poll ────────────────────────────────────────────────

    def poll(self, task_id: str, label: str = "",
             timeout_s: int = 600) -> dict:
        """
        轮询任务状态，返回完成数据

        轮询策略：
        - 前 2 分钟：每 10s
        - 2-5 分钟：每 15s
        - 5-10 分钟：每 30s
        - 超时：抛异常

        ⚠️ 教训 #16：API 返回 fail 时必须先看 errorMsg！
        """
        start = time.time()
        last_data = {}

        while True:
            elapsed = time.time() - start
            if elapsed >= timeout_s:
                raise TaskTimeoutError(
                    f"Task {task_id} ({label}) timed out after {timeout_s}s"
                )

            try:
                r = requests.get(
                    f"{self.BASE_URL}/v1/common_task/omni_reference/task/query",
                    params={"taskId": task_id},
                    headers=self._headers,
                    timeout=20,
                )
                r.raise_for_status()
                data = r.json().get("data") or r.json().get("result") or {}
                last_data = data

                # ⚠️ 必须先检查 errorMsg！
                if data.get("status") == "fail":
                    error_msg = data.get("errorMsg", "unknown error")
                    if "credit not enough" in error_msg.lower():
                        raise BudgetError(f"Credits 不足: {error_msg}")
                    elif any(kw in error_msg.lower()
                             for kw in ("sensitive", "blocked", "违规", "审核")):
                        raise ModerationError(f"风控拦截: {error_msg}")
                    else:
                        raise RuntimeError(f"Task failed: {error_msg}")

                # 检查完成状态
                results = data.get("resultList") or data.get("videos") or []
                done = sum(1 for x in results if x.get("status") == "success")
                failed = sum(1 for x in results if x.get("status") == "fail")
                total = len(results)

                if data.get("status") == "success" or (
                    total > 0 and all(
                        x.get("status") in ("success", "fail") for x in results
                    )
                ):
                    self._log(f"✅ {label or task_id}: {done}/{total} success, {failed} failed")
                    return data

                # 进度日志（每 60s 一次）
                if int(elapsed) % 60 < 12:
                    self._log(f"⏳ {label or task_id}: {int(elapsed)}s ({done}/{total})")

            except (BudgetError, ModerationError, RuntimeError):
                raise
            except Exception as e:
                self._log(f"Poll error: {e}")

            # 动态间隔
            if elapsed < 120:
                time.sleep(10)
            elif elapsed < 300:
                time.sleep(15)
            else:
                time.sleep(30)

    # ─── Download ────────────────────────────────────────────

    def download(self, task_data: dict, output_dir: str | Path,
                 prefix: str = "c") -> list[dict]:
        """
        下载任务结果到本地

        Returns: [{"path": "...", "size_mb": 1.2}, ...]
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        results_list = task_data.get("resultList") or task_data.get("videos") or []
        downloaded = []

        for i, r in enumerate(results_list, 1):
            if r.get("status") != "success":
                continue

            url = r.get("resultUrl") or r.get("filePath") or ""
            if not url:
                continue

            try:
                dl = requests.get(url, timeout=120)
                dl.raise_for_status()
                path = output_dir / f"{prefix}{i}.mp4"
                path.write_bytes(dl.content)
                size_mb = len(dl.content) / 1024 / 1024
                self._log(f"📥 {path.name} ({size_mb:.1f}MB)")
                downloaded.append({
                    "path": str(path),
                    "size_mb": round(size_mb, 2),
                })

                # 提取中间帧预览
                mid_frame = output_dir / f"{prefix}{i}_mid.jpg"
                import subprocess
                subprocess.run(
                    ["ffmpeg", "-y", "-i", str(path), "-ss", "2",
                     "-frames:v", "1", "-q:v", "2", str(mid_frame)],
                    capture_output=True, timeout=30,
                )

            except Exception as e:
                self._log(f"Download #{i} error: {e}")

        return downloaded

    # ─── Convenience ─────────────────────────────────────────

    def submit_and_poll(
        self,
        video_fid: str,
        prompt: str,
        negative_prompt: str = "",
        count: int = 4,
        duration: int = 4,
        reference_image_fid: Optional[str] = None,
        label: str = "",
        timeout_s: int = 600,
    ) -> dict:
        """提交 + 轮询一步完成"""
        task_id = self.submit(
            video_fid=video_fid,
            prompt=prompt,
            negative_prompt=negative_prompt,
            count=count,
            duration=duration,
            reference_image_fid=reference_image_fid,
        )
        return self.poll(task_id, label=label, timeout_s=timeout_s)


# ─── CLI ─────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="TopView API Client")
    sub = parser.add_subparsers(dest="cmd")

    # Upload
    up = sub.add_parser("upload", help="Upload a file")
    up.add_argument("file", help="File to upload")

    # Submit
    sm = sub.add_parser("submit", help="Submit a task")
    sm.add_argument("--video-fid", required=True)
    sm.add_argument("--prompt", required=True)
    sm.add_argument("--neg-prompt", default="")
    sm.add_argument("--count", type=int, default=4)
    sm.add_argument("--duration", type=int, default=4)
    sm.add_argument("--image-fid", default=None)

    # Poll
    pl = sub.add_parser("poll", help="Poll a task")
    pl.add_argument("task_id")
    pl.add_argument("--timeout", type=int, default=600)

    args = parser.parse_args()
    client = TopViewClient.from_env()

    if args.cmd == "upload":
        fid = client.upload(args.file)
        print(fid)
    elif args.cmd == "submit":
        tid = client.submit(
            args.video_fid, args.prompt, args.neg_prompt,
            args.count, args.duration, args.image_fid,
        )
        print(tid)
    elif args.cmd == "poll":
        data = client.poll(args.task_id, timeout_s=args.timeout)
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        parser.print_help()
