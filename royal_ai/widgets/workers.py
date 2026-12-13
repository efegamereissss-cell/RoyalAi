"""Arka plan is parcaciklari: model yukleme ve akisli yanit uretimi."""
from __future__ import annotations

import time

from PySide6.QtCore import QThread, Signal

from ..llama_server import LlamaServer


class ServerLoadWorker(QThread):
    """llama-server'i baslatir; hazir olunca ready sinyali gonderir."""

    log = Signal(str)
    ready = Signal(str)          # kullanilan cihaz metni
    failed = Signal(str)

    def __init__(
        self,
        server: LlamaServer,
        model_path: str,
        n_gpu_layers: int,
        n_ctx: int,
        n_threads: int,
        device_label: str,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.server = server
        self.model_path = model_path
        self.n_gpu_layers = n_gpu_layers
        self.n_ctx = n_ctx
        self.n_threads = n_threads
        self.device_label = device_label

    def run(self) -> None:  # noqa: D401
        try:
            self.server.start(
                model_path=self.model_path,
                n_gpu_layers=self.n_gpu_layers,
                n_ctx=self.n_ctx,
                n_threads=self.n_threads,
                on_log=self.log.emit,
            )
            self.ready.emit(self.device_label)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class ChatWorker(QThread):
    """Tek bir kullanici mesajina akisli yanit uretir."""

    token = Signal(str)
    finished_ok = Signal(str, float, int)   # metin, sure, token sayisi
    failed = Signal(str)

    def __init__(
        self,
        server: LlamaServer,
        messages: list[dict],
        temperature: float,
        top_p: float,
        max_tokens: int,
        top_k: int = 20,
        repeat_penalty: float = 1.05,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.server = server
        self.messages = messages
        self.temperature = temperature
        self.top_p = top_p
        self.max_tokens = max_tokens
        self.top_k = top_k
        self.repeat_penalty = repeat_penalty
        self._stop = False

    def request_stop(self) -> None:
        self._stop = True

    def run(self) -> None:  # noqa: D401
        started = time.time()
        tokens = 0

        def on_token(piece: str) -> None:
            nonlocal tokens
            tokens += 1
            self.token.emit(piece)

        try:
            text = self.server.stream_chat(
                self.messages,
                temperature=self.temperature,
                top_p=self.top_p,
                top_k=self.top_k,
                repeat_penalty=self.repeat_penalty,
                max_tokens=self.max_tokens,
                stop_flag=lambda: self._stop,
                on_token=on_token,
            )
            self.finished_ok.emit(text, time.time() - started, tokens)
        except Exception as exc:  # noqa: BLE001
            if self._stop:
                self.finished_ok.emit("", time.time() - started, tokens)
            else:
                self.failed.emit(f"Yanit alinamadi: {exc}")


class TitleWorker(QThread):
    """Ilk mesajdan sohbet basligi uretir."""

    title_ready = Signal(str, str)  # chat_id, baslik

    def __init__(self, server: LlamaServer, chat_id: str, first_message: str, parent=None) -> None:
        super().__init__(parent)
        self.server = server
        self.chat_id = chat_id
        self.first_message = first_message

    def run(self) -> None:  # noqa: D401
        prompt = [
            {
                "role": "system",
                "content": (
                    "Kullanicinin mesajina 2-4 kelimelik Turkce bir sohbet basligi yaz. "
                    "Sadece basligi yaz; tirnak, emoji ve noktalama ekleme."
                ),
            },
            {"role": "user", "content": self.first_message[:500]},
        ]
        title = self.server.complete(prompt, max_tokens=24, temperature=0.2)
        title = " ".join(title.strip().strip('"').strip("'").split())
        title = title.splitlines()[0] if title else ""
        if 3 <= len(title) <= 60:
            self.title_ready.emit(self.chat_id, title)
