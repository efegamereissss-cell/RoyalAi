"""Donanim algilama: GPU (NVIDIA/AMD), VRAM ve sistem RAM'i."""
from __future__ import annotations

import ctypes
import os
import platform
import subprocess
import sys
from dataclasses import dataclass


@dataclass
class HardwareInfo:
    cpu_name: str = "Bilinmeyen islemci"
    cpu_threads: int = 4
    ram_gb: float = 0.0
    gpu_name: str = ""
    gpu_vendor: str = ""  # "nvidia" | "amd" | "intel" | ""
    vram_gb: float = 0.0
    backend: str = "cpu"  # "cuda" | "vulkan" | "cpu"
    gpu_layers: int = 0  # 0 = CPU, -1 = tumu
    summary: str = ""

    @property
    def has_gpu(self) -> bool:
        return self.backend != "cpu"


def _cpu_name() -> str:
    name = os.environ.get("PROCESSOR_IDENTIFIER", "") or platform.processor() or ""
    try:
        if os.name == "nt":
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                value, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                if value:
                    name = value
    except Exception:
        pass
    return " ".join(str(name).split()) or "Bilinmeyen islemci"


def _ram_gb() -> float:
    try:
        if os.name == "nt":
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            return round(stat.ullTotalPhys / (1024**3), 1)
    except Exception:
        pass
    return 0.0


def _detect_nvidia() -> tuple[str, float]:
    try:
        from pynvml import (
            nvmlDeviceGetHandleByIndex,
            nvmlDeviceGetMemoryInfo,
            nvmlDeviceGetName,
            nvmlInit,
            nvmlShutdown,
        )

        nvmlInit()
        handle = nvmlDeviceGetHandleByIndex(0)
        name = nvmlDeviceGetName(handle)
        if isinstance(name, bytes):
            name = name.decode("utf-8", "ignore")
        mem = nvmlDeviceGetMemoryInfo(handle)
        nvmlShutdown()
        return str(name), round(mem.total / (1024**3), 1)
    except Exception:
        return "", 0.0


def _detect_wmi_gpus() -> list[str]:
    if os.name != "nt":
        return []
    try:
        out = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_VideoController | "
                "Select-Object -ExpandProperty Name",
            ],
            capture_output=True,
            text=True,
            timeout=20,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return [line.strip() for line in out.stdout.splitlines() if line.strip()]
    except Exception:
        return []


def cuda_available() -> bool:
    """Paketle gelen llama-server ikilisi CUDA destekli mi (ggml-cuda.dll var mi)?"""
    from .llama_server import find_server_binary

    binary = find_server_binary()
    if binary is None:
        return False
    if (binary.parent / "ggml-cuda.dll").is_file():
        return True
    try:  # eski kutuphane yolu (yedek)
        from llama_cpp import llama_cpp as lc

        return bool(lc.llama_supports_gpu_offload())
    except Exception:
        return False


def detect_hardware(force_backend: str = "auto") -> HardwareInfo:
    """Donanimi algilar.

    force_backend: "auto" | "cuda" | "cpu"
    """
    info = HardwareInfo()
    info.cpu_name = _cpu_name()
    info.cpu_threads = max(2, min(16, os.cpu_count() or 4))
    info.ram_gb = _ram_gb()

    nvidia_name, nvidia_vram = _detect_nvidia()
    wmi = _detect_wmi_gpus()
    if not nvidia_name:
        for gpu in wmi:
            if "nvidia" in gpu.lower():
                nvidia_name = gpu
                break

    amd_name = ""
    intel_name = ""
    for gpu in wmi:
        low = gpu.lower()
        if "amd" in low or "radeon" in low:
            amd_name = amd_name or gpu
        elif "intel" in low:
            intel_name = intel_name or gpu

    backend = "cpu"
    if force_backend == "cuda":
        backend = "cuda"
    elif force_backend == "cpu":
        backend = "cpu"
    else:
        if nvidia_name and cuda_available():
            backend = "cuda"
        elif amd_name:
            # AMD icin CUDA yolu yok; llama.cpp Vulkan build'i gerekir.
            backend = "vulkan"
        else:
            backend = "cpu"

    if backend == "cuda":
        info.gpu_name = nvidia_name or "NVIDIA GPU"
        info.gpu_vendor = "nvidia"
        info.vram_gb = nvidia_vram
        info.gpu_layers = -1
    elif backend == "vulkan":
        info.gpu_name = amd_name
        info.gpu_vendor = "amd"
        info.gpu_layers = -1
    else:
        info.gpu_name = intel_name or ""
        info.gpu_vendor = "intel" if intel_name else ""
        info.gpu_layers = 0
        backend = "cpu"

    info.backend = backend

    if backend == "cuda":
        vram_txt = f", {info.vram_gb:.0f} GB VRAM" if info.vram_gb else ""
        info.summary = f"GPU hizlandirma acik: {info.gpu_name}{vram_txt}"
    elif backend == "vulkan":
        info.summary = f"GPU bulundu: {info.gpu_name} (Vulkan destegi sinirli, CPU'ya dusulebilir)"
    else:
        info.summary = f"CPU modu: {info.cpu_name} ({info.cpu_threads} cekirdek)"

    return info


def recommended_model(ram_gb: float, vram_gb: float) -> str:
    """Donanima gore varsayilan model anahtari."""
    usable = max(ram_gb, vram_gb)
    if usable >= 15:
        return "qwen3-8b"
    return "qwen3-4b"


def python_bits() -> str:
    return f"{platform.machine()} / Python {sys.version_info.major}.{sys.version_info.minor}"
