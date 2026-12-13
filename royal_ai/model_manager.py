"""Model katalogu ve Hugging Face uzerinden ilerleme cubuklu indirme."""
from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import paths


@dataclass(frozen=True)
class ModelSpec:
    key: str
    label: str
    repo_id: str
    filename: str
    size_gb: float
    description: str
    min_ram_gb: float

    @property
    def local_path(self) -> Path:
        """Modelin diskteki yeri: once kurulum klasoru, yoksa indirme klasoru."""
        bundled = paths.app_dir() / "models" / self.filename
        if bundled.exists():
            return bundled
        return paths.download_dir() / self.filename


MODELS: dict[str, ModelSpec] = {
    "qwen3-4b": ModelSpec(
        key="qwen3-4b",
        label="Qwen3 4B Instruct (Q4_K_M)",
        repo_id="unsloth/Qwen3-4B-Instruct-2507-GGUF",
        filename="Qwen3-4B-Instruct-2507-Q4_K_M.gguf",
        size_gb=2.5,
        description="Hizli ve hafif. 8 GB RAM'i olan bilgisayarlarda da akici calisir.",
        min_ram_gb=6,
    ),
    "qwen3-8b": ModelSpec(
        key="qwen3-8b",
        label="Qwen3 8B Instruct (Q4_K_M)",
        repo_id="unsloth/Qwen3-8B-GGUF",
        filename="Qwen3-8B-Q4_K_M.gguf",
        size_gb=5.0,
        description="Daha yetenekli ve daha iyi Turkce. 16 GB RAM veya 8 GB VRAM onerilir.",
        min_ram_gb=12,
    ),
}

DEFAULT_MODEL_KEY = "qwen3-4b"


def get_spec(key: str) -> ModelSpec:
    return MODELS.get(key, MODELS[DEFAULT_MODEL_KEY])


def _model_roots() -> list[Path]:
    roots = [paths.app_dir() / "models", paths.download_dir()]
    unique: list[Path] = []
    for root in roots:
        if root not in unique:
            unique.append(root)
    return unique


def find_installed_models() -> list[Path]:
    """models/ klasorlerindeki .gguf dosyalari."""
    found: list[Path] = []
    for root in _model_roots():
        if root.is_dir():
            found.extend(root.glob("*.gguf"))
    # Yarim kalan indirmeleri (partial) listeleme
    return sorted(p for p in found if p.stat().st_size > 1024 * 1024)


def first_installed_model() -> Path | None:
    for spec in MODELS.values():
        if spec.local_path.exists() and spec.local_path.stat().st_size > 100 * 1024 * 1024:
            return spec.local_path
    installed = find_installed_models()
    return installed[0] if installed else None


class DownloadCancelled(Exception):
    pass


def download_model(
    spec: ModelSpec,
    on_progress: Callable[[float, int, int, float], None] | None = None,
    cancel_event: threading.Event | None = None,
) -> Path:
    """Modeli Hugging Face'ten indirir.

    on_progress(yuzde, indirilen_bayt, toplam_bayt, hiz_mb_s)
    """
    target = spec.local_path
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")

    if target.exists() and target.stat().st_size > 100 * 1024 * 1024:
        return target

    url = f"https://huggingface.co/{spec.repo_id}/resolve/main/{spec.filename}?download=true"

    import urllib.request

    request = urllib.request.Request(url, headers={"User-Agent": "RoyalAI/1.0"})
    resume_from = part.stat().st_size if part.exists() else 0
    if resume_from:
        request.add_header("Range", f"bytes={resume_from}-")

    last_report = 0.0
    window_start = time.time()
    window_bytes = 0
    total = 0
    done = resume_from

    with urllib.request.urlopen(request, timeout=60) as response:
        status = getattr(response, "status", 200)
        if status != 206 and resume_from:
            resume_from = 0
            done = 0
        length = int(response.headers.get("Content-Length") or 0)
        total = resume_from + length

        mode = "ab" if resume_from else "wb"
        with open(part, mode) as fh:
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    raise DownloadCancelled()
                chunk = response.read(1024 * 512)
                if not chunk:
                    break
                fh.write(chunk)
                done += len(chunk)
                window_bytes += len(chunk)
                now = time.time()
                if on_progress and (now - last_report > 0.25):
                    elapsed = max(now - window_start, 0.001)
                    speed = window_bytes / elapsed / (1024 * 1024)
                    pct = (done / total * 100.0) if total else 0.0
                    on_progress(pct, done, total, speed)
                    last_report = now
                    window_start = now
                    window_bytes = 0

    if on_progress:
        on_progress(100.0, done, total or done, 0.0)

    if part.exists():
        os.replace(part, target)
    return target


def model_disk_usage_gb() -> float:
    total = 0
    for root in _model_roots():
        if not root.is_dir():
            continue
        for path in root.glob("*.gguf*"):
            try:
                total += path.stat().st_size
            except OSError:
                pass
    return round(total / (1024**3), 2)
