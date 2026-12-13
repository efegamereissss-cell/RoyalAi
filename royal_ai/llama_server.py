"""llama.cpp sunucu (llama-server) surecini yonetir ve OpenAI uyumlu API'ye baglanir.

Neden ayri surec: Python 3.12/3.13 icin onceden derlenmis llama-cpp-python CUDA
paketleri bazi sistemlerde (CPU'da bile) calisma aninda cokuyor. llama.cpp'nin
resmi hazir ikilisi (bin/llama/llama-server.exe) hem GPU'yu sorunsuz kullaniyor
hem de kurulum gerektirmiyor; uygulama onu kendi baslatip kendi kapatir.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

from .paths import app_dir, is_frozen


def _candidate_server_paths() -> list[Path]:
    roots: list[Path] = []
    if is_frozen():
        roots.append(Path(sys._MEIPASS))  # type: ignore[attr-defined]
        roots.append(Path(sys.executable).resolve().parent)
    roots.append(app_dir())
    roots.append(Path(__file__).resolve().parent.parent)
    roots.append(Path.cwd())

    names = ["llama-server.exe", "llama-server"]
    found: list[Path] = []
    for root in roots:
        for sub in ("bin/llama", "llama", "bin", "llama_bin", ""):
            base = (root / sub) if sub else root
            for name in names:
                path = base / name
                if path.is_file():
                    found.append(path)
    # ayni dosyayi tekrarlamadan dondur
    seen: set[str] = set()
    unique: list[Path] = []
    for path in found:
        key = str(path.resolve()).lower()
        if key not in seen:
            seen.add(key)
            unique.append(path)
    return unique


def find_server_binary() -> Path | None:
    for path in _candidate_server_paths():
        return path
    return None


def free_port(start: int = 8735) -> int:
    for port in range(start, start + 40):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("Bos port bulunamadi.")


class LlamaServer:
    """llama-server alt surecini baslatir, durdurur ve durumunu bildirir."""

    def __init__(self) -> None:
        self.process: subprocess.Popen | None = None
        self.port: int = 0
        self.model_path: str = ""
        self.gpu_layers: int = 0
        self._log_path: Path | None = None

    # ------------------------------------------------------------- durum
    @property
    def running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def is_ready(self, timeout: float = 1.5) -> bool:
        if not self.running:
            return False
        try:
            with urllib.request.urlopen(f"{self.base_url}/health", timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", "ignore") or "{}")
            return data.get("status") in ("ok", "no slot available")
        except (urllib.error.URLError, OSError, ValueError, json.JSONDecodeError):
            return False

    # ---------------------------------------------------------- baslatma
    def start(
        self,
        model_path: str,
        n_gpu_layers: int = -1,
        n_ctx: int = 4096,
        n_threads: int = 8,
        on_log: Callable[[str], None] | None = None,
        on_ready: Callable[[], None] | None = None,
        wait_seconds: int = 240,
    ) -> bool:
        binary = find_server_binary()
        if binary is None:
            raise FileNotFoundError(
                "llama-server.exe bulunamadi. 'bin/llama' klasorunun uygulamayla "
                "birlikte oldugundan emin olun."
            )

        self.stop()
        self.port = free_port()
        model_path = str(Path(model_path).resolve())
        self.model_path = model_path
        self.gpu_layers = n_gpu_layers

        args = [
            str(binary),
            "--model", model_path,
            "--host", "127.0.0.1",
            "--port", str(self.port),
            "--ctx-size", str(n_ctx),
            "--threads", str(n_threads),
            "--n-gpu-layers", str(n_gpu_layers if n_gpu_layers != 0 else 0),
            "--parallel", "1",
            "--no-webui",
            # CORS: bu surumde --cors bayragi yok; baslik/origin parametreleri kullanilir.
            "--cors-origins", "*",
            "--cors-methods", "GET, POST, OPTIONS",
            "--cors-headers", "*",
        ]

        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        log_dir = app_dir() / "logs"
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            self._log_path = log_dir / "llama-server.log"
            log_handle = open(self._log_path, "w", encoding="utf-8", errors="ignore")
        except OSError:
            self._log_path = None
            log_handle = subprocess.DEVNULL

        if on_log:
            mode = "GPU (CUDA)" if n_gpu_layers != 0 else "CPU"
            on_log(f"Model yukleniyor... ({mode})")

        self.process = subprocess.Popen(
            args,
            cwd=str(binary.parent),
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            creationflags=creationflags,
        )

        deadline = time.time() + wait_seconds
        while time.time() < deadline:
            if self.process.poll() is not None:
                tail = self._log_tail()
                raise RuntimeError(
                    "Model yuklenemedi. Sunucu beklenmedik sekilde kapandi.\n" + tail
                )
            if self.is_ready():
                if on_ready:
                    on_ready()
                return True
            time.sleep(0.4)

        self.stop()
        raise TimeoutError("Model yukleme zaman asimina ugradi.")

    def _log_tail(self, lines: int = 12) -> str:
        if not self._log_path or not self._log_path.exists():
            return ""
        try:
            text = self._log_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return ""
        return "\n".join(text.strip().splitlines()[-lines:])

    # ------------------------------------------------------------ durdur
    def stop(self) -> None:
        process = self.process
        self.process = None
        if process is None:
            return
        if process.poll() is not None:
            return
        try:
            process.terminate()
            process.wait(timeout=8)
        except Exception:
            try:
                process.kill()
            except Exception:
                pass

    # ------------------------------------------------------------ sohbet
    def stream_chat(
        self,
        messages: list[dict],
        temperature: float = 0.6,
        top_p: float = 0.95,
        top_k: int = 20,
        repeat_penalty: float = 1.05,
        max_tokens: int = 1536,
        stop_flag: Callable[[], bool] | None = None,
        on_token: Callable[[str], None] | None = None,
    ) -> str:
        """OpenAI uyumlu SSE akisindan tokenlari okur."""
        if not self.running:
            raise RuntimeError("Model sunucusu calismiyor.")

        payload = json.dumps(
            {
                "model": "royal-ai",
                "messages": messages,
                "temperature": temperature,
                "top_p": top_p,
                "top_k": top_k,
                "repeat_penalty": repeat_penalty,
                "max_tokens": max_tokens,
                "stream": True,
                "cache_prompt": True,
            }
        ).encode("utf-8")

        request = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
        )

        parts: list[str] = []
        with urllib.request.urlopen(request, timeout=300) as response:
            for raw in response:
                if stop_flag is not None and stop_flag():
                    break
                line = raw.decode("utf-8", "ignore").strip()
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                for choice in chunk.get("choices", []):
                    piece = (choice.get("delta") or {}).get("content") or ""
                    if piece:
                        parts.append(piece)
                        if on_token:
                            on_token(piece)
        return "".join(parts)

    def complete(
        self,
        messages: list[dict],
        max_tokens: int = 32,
        temperature: float = 0.2,
    ) -> str:
        if not self.running:
            return ""
        payload = json.dumps(
            {
                "model": "royal-ai",
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": False,
                "cache_prompt": True,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                data = json.loads(response.read().decode("utf-8", "ignore"))
            return (
                ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            ).strip()
        except Exception:
            return ""
