"""Uygulamanin dosya yollari ve DLL on yukleme.

llama-cpp-python'in CUDA build'i cublas64_12.dll'i ilk denemede bulamiyor;
bu modul CUDA kitapliklarini dogru sirada, tekrar denemeli olarak on yukler.
"""
from __future__ import annotations

import ctypes
import glob
import os
import shutil
import sys
from pathlib import Path

APP_DIR_NAME = "Royal AI"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """Uygulamanin kok klasoru.

    Gelistirmede: proje kok klasoru.
    PyInstaller ile derlenmis .exe'de: .exe'nin bulundugu klasor
    (models/ ve sohbetler orada tutulur, boylece exe tek dosya olsa da
    veriler kullaniciya gorunur kalir).
    """
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_dir() -> Path:
    """Salt-okunur kaynaklar (PyInstaller'da _MEIPASS)."""
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return app_dir()


def user_data_root() -> Path:
    """Kullanici verisi icin yazilabilir kok klasor.

    Gelistirmede: proje kok klasoru.
    Kurulmus uygulamada: %APPDATA%\Royal AI  (Program Files yazilamaz).
    """
    if is_frozen():
        root = Path(os.environ.get("APPDATA", Path.home())) / APP_DIR_NAME
        root.mkdir(parents=True, exist_ok=True)
        return root
    return app_dir()


def data_dir() -> Path:
    """Sohbetlerin ve ayarlarin tutuldugu klasor."""
    base = user_data_root()
    try:
        base.mkdir(parents=True, exist_ok=True)
        probe = base / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return base
    except OSError:
        fallback = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_DIR_NAME
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def models_dir() -> Path:
    """Model klasoru: once kurulum klasorundeki models/, yoksa kullanici verisi.

    Kurulum klasorundeki models/ salt-okunur olabilir (Program Files);
    indirme hedefi her zaman yazilabilir olan user_data_root()/models olur.
    """
    bundled = app_dir() / "models"
    if bundled.is_dir():
        return bundled
    path = user_data_root() / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def download_dir() -> Path:
    """Model indirmelerinin yazilacagi klasor (her zaman yazilabilir)."""
    path = user_data_root() / "models"
    path.mkdir(parents=True, exist_ok=True)
    return path


def chats_dir() -> Path:
    path = data_dir() / "chats"
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_file() -> Path:
    return data_dir() / "royal_ai_settings.json"


def _iter_cuda_bin_dirs() -> list[str]:
    """nvidia-*-cu12 paketlerindeki DLL klasorleri (varsa)."""
    candidates: list[str] = []
    roots: list[Path] = []
    try:
        import site

        roots.extend(Path(p) for p in site.getsitepackages())
    except Exception:
        pass
    try:
        roots.append(Path(sys.prefix) / "Lib" / "site-packages")
        roots.append(Path(sys.base_prefix) / "Lib" / "site-packages")
    except Exception:
        pass
    if is_frozen():
        roots.append(Path(sys._MEIPASS))  # type: ignore[attr-defined]

    seen: set[str] = set()
    for root in roots:
        nvidia = root / "nvidia"
        if not nvidia.is_dir():
            continue
        for sub in sorted(nvidia.iterdir()):
            bin_dir = sub / "bin"
            if bin_dir.is_dir():
                key = str(bin_dir).lower()
                if key not in seen:
                    seen.add(key)
                    candidates.append(str(bin_dir))
    return candidates


def _llama_lib_dirs() -> list[str]:
    dirs: list[str] = []
    if is_frozen():
        dirs.append(str(Path(sys._MEIPASS) / "llama_cpp" / "lib"))  # type: ignore[attr-defined]
        dirs.append(str(Path(sys._MEIPASS)))  # type: ignore[attr-defined]
    try:
        import llama_cpp  # noqa: F401

        pkg = Path(llama_cpp.__file__).resolve().parent / "lib"
        if pkg.is_dir():
            dirs.append(str(pkg))
    except Exception:
        pass
    return [d for d in dirs if Path(d).is_dir()]


def preload_cuda() -> tuple[bool, str]:
    """CUDA/llama DLL'lerini yukler. (basarili, mesaj) dondurur."""
    if os.name != "nt":
        return False, "Windows disi platform: CUDA on yuklemesi atlandi."

    for directory in _iter_cuda_bin_dirs() + _llama_lib_dirs():
        try:
            os.add_dll_directory(directory)
        except (OSError, AttributeError):
            pass

    cuda_dirs = _iter_cuda_bin_dirs()
    dlls: list[str] = []
    for d in cuda_dirs:
        dlls.extend(sorted(glob.glob(os.path.join(d, "*.dll"))))

    # Kutuphaneler birbirine bagli: birkac tur denemek gerekiyor.
    loaded: set[str] = set()
    for _ in range(4):
        progressed = False
        for dll in dlls:
            name = os.path.basename(dll).lower()
            if name in loaded:
                continue
            try:
                ctypes.CDLL(dll, winmode=ctypes.RTLD_GLOBAL)
                loaded.add(name)
                progressed = True
            except OSError:
                continue
        if not progressed:
            break

    try:
        ctypes.CDLL("nvcuda.dll")
    except OSError:
        return False, "NVIDIA surucusu (nvcuda.dll) bulunamadi."

    if "cudart64_12.dll" not in loaded:
        return False, "CUDA calisma zamani (cudart64_12.dll) yuklenemedi."

    return True, "CUDA kitapliklari yuklendi."
