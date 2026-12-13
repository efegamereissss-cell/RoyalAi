"""Ayar dosyasi (JSON)."""
from __future__ import annotations

import json
from dataclasses import dataclass, asdict

from .paths import settings_file


@dataclass
class Settings:
    model_key: str = "qwen3-4b"
    model_path: str = ""
    backend: str = "auto"  # auto | cuda | cpu
    n_ctx: int = 4096
    n_threads: int = 6
    temperature: float = 0.7
    max_tokens: int = 1024
    system_prompt: str = (
        "Sen Royal AI'sin; Onlyany_ tarafından yaratılmış, tamamen kullanıcının kendi "
        "bilgisayarında çevrimdışı çalışan bir yapay zekâ asistanısın. "
        "'Seni kim yaptı', 'seni kim geliştirdi', 'kim yarattı', 'sen kimsin' gibi sorularda "
        "açıkça 'Beni Onlyany_ yarattı' de ve Royal AI olduğunu belirt. "
        "Başka bir şirket veya geliştirici adı uydurma. "
        "Kullanıcıya Türkçe, doğal, sıcak ve yardımcı bir dille cevap ver; "
        "kod istenirse temiz ve çalışan kod yaz, kısa açıklamalar ekle."
    )
    window_w: int = 1280
    window_h: int = 820
    theme: str = "royal-dark"
    show_thinking: bool = True

    @classmethod
    def load(cls) -> "Settings":
        path = settings_file()
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in raw.items() if k in known})

    def save(self) -> None:
        try:
            settings_file().write_text(
                json.dumps(asdict(self), ensure_ascii=False, indent=1), encoding="utf-8"
            )
        except OSError:
            pass
