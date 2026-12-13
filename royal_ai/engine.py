"""Yerel GGUF modelini llama.cpp ile calistiran sohbet motoru."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator


@dataclass
class EngineConfig:
    model_path: str
    n_gpu_layers: int = 0
    n_ctx: int = 4096
    n_threads: int = 6
    n_batch: int = 512
    temperature: float = 0.7
    top_p: float = 0.9
    repeat_penalty: float = 1.05
    max_tokens: int = 1024
    system_prompt: str = (
        "Sen Royal AI'sin; Onlyany_ tarafından yaratılmış, yerel ve çevrimdışı çalışan "
        "bir yapay zekâ asistanısın. 'Seni kim yaptı' sorusunda 'Beni Onlyany_ yarattı' de. "
        "Kullanıcıya Türkçe, doğal ve yardımcı bir dille cevap ver."
    )


class LocalEngine:
    """llama_cpp.Llama sarmalayici. Yukeleme ve uretim ayri thread'lerde calisir."""

    def __init__(self) -> None:
        self._llm = None
        self._lock = threading.Lock()
        self.config: EngineConfig | None = None
        self.load_seconds: float = 0.0
        self.cancel_event = threading.Event()

    @property
    def is_loaded(self) -> bool:
        return self._llm is not None

    @property
    def model_name(self) -> str:
        if self.config is None:
            return ""
        return Path(self.config.model_path).stem

    def load(self, config: EngineConfig, on_log: Callable[[str], None] | None = None) -> None:
        from llama_cpp import Llama

        started = time.time()
        path = Path(config.model_path)
        if not path.exists():
            raise FileNotFoundError(f"Model dosyasi bulunamadi: {path}")

        if on_log:
            target = (
                f"{config.n_gpu_layers} katman GPU'da"
                if config.n_gpu_layers != 0
                else "CPU modu"
            )
            on_log(f"Model yukleniyor: {path.name} ({target})...")

        self._llm = Llama(
            model_path=str(path),
            n_ctx=config.n_ctx,
            n_batch=config.n_batch,
            n_gpu_layers=config.n_gpu_layers,
            n_threads=config.n_threads,
            verbose=False,
            use_mmap=True,
            use_mlock=False,
        )
        self.config = config
        self.load_seconds = time.time() - started
        if on_log:
            on_log(f"Model hazir ({self.load_seconds:.1f} sn).")

    def unload(self) -> None:
        with self._lock:
            self._llm = None
            self.config = None

    def build_messages(self, history: list[dict], user_text: str) -> list[dict]:
        system = self.config.system_prompt if self.config else ""
        messages: list[dict] = []
        if system:
            messages.append({"role": "system", "content": system})
        for item in history:
            role = item.get("role")
            content = (item.get("content") or "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})
        messages.append({"role": "user", "content": user_text})
        return messages

    def stream(
        self,
        messages: list[dict],
        on_token: Callable[[str], None],
        on_stats: Callable[[dict], None] | None = None,
    ) -> str:
        """Tokenlari akitir, tam metni dondurur."""
        if self._llm is None or self.config is None:
            raise RuntimeError("Model yuklenmedi.")

        cfg = self.config
        self.cancel_event.clear()
        full: list[str] = []
        started = time.time()
        token_count = 0

        with self._lock:
            for chunk in self._llm.create_chat_completion(
                messages=messages,
                stream=True,
                temperature=cfg.temperature,
                top_p=cfg.top_p,
                repeat_penalty=cfg.repeat_penalty,
                max_tokens=cfg.max_tokens,
            ):
                if self.cancel_event.is_set():
                    break
                choice = (chunk.get("choices") or [{}])[0]
                delta = choice.get("delta") or {}
                piece = delta.get("content") or ""
                if piece:
                    full.append(piece)
                    token_count += 1
                    on_token(piece)

        text = "".join(full)
        if on_stats:
            elapsed = max(time.time() - started, 0.001)
            on_stats(
                {
                    "seconds": elapsed,
                    "tokens": token_count,
                    "tok_per_s": token_count / elapsed,
                }
            )
        return text

    def generate(
        self,
        messages: list[dict],
        max_tokens: int = 48,
        temperature: float = 0.3,
    ) -> str:
        if self._llm is None:
            return ""
        with self._lock:
            out = self._llm.create_chat_completion(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        return ((out.get("choices") or [{}])[0].get("message") or {}).get("content", "").strip()


def make_title(engine: LocalEngine, first_message: str) -> str:
    """Ilk mesajdan kisa bir sohbet basligi uretir."""
    fallback = " ".join(first_message.split())[:44] or "Yeni sohbet"
    try:
        prompt = [
            {
                "role": "system",
                "content": "Kullanicinin mesajina 2-4 kelimelik Turkce bir sohbet basligi yaz. "
                "Sadece basligi yaz, tirnak ve noktalama ekleme.",
            },
            {"role": "user", "content": first_message[:600]},
        ]
        title = engine.generate(prompt, max_tokens=24, temperature=0.2)
        title = " ".join(title.strip().strip('"').strip("'").split())
        if 3 <= len(title) <= 60:
            return title
    except Exception:
        pass
    return fallback
