"""Uygulama penceresi: kurulum, sohbet, ayarlar ve model yukleme akisini yonetir."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from . import APP_NAME, theme
from .chat_store import Chat, Message, list_chats, load_chat, new_chat
from .hardware import HardwareInfo, detect_hardware, recommended_model
from .llama_server import LlamaServer
from .web_server import WebChatServer, state_path as web_state_path
from .model_manager import (
    DEFAULT_MODEL_KEY,
    MODELS,
    find_installed_models,
    first_installed_model,
    get_spec,
)
from .paths import app_dir, chats_dir
from .settings import Settings
from .widgets.chat_screen import ChatScreen
from .widgets.setup_screen import SetupScreen
from .widgets import workers as workers_module


def make_icon() -> QIcon:
    """Royal AI simgesi: mor zemin uzerinde altin 'R'."""
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.ACCENT_DEEP))
        radius = max(3, size // 4)
        painter.drawRoundedRect(0, 0, size, size, radius, radius)
        painter.setBrush(QColor(theme.ACCENT_HI))
        painter.drawRoundedRect(0, 0, size, int(size * 0.55), radius, radius)
        painter.setPen(QColor(theme.GOLD))
        font = painter.font()
        font.setBold(True)
        font.setPixelSize(int(size * 0.62))
        painter.setFont(font)
        painter.drawText(pix.rect(), Qt.AlignCenter, "R")
        painter.end()
        icon.addPixmap(pix)
    return icon


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, hw: HardwareInfo, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.hw = hw
        self.setWindowTitle("Royal AI — Ayarlar")
        self.setMinimumWidth(560)
        self.setStyleSheet(theme.STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(14)

        title = QLabel("Ayarlar")
        title.setStyleSheet("font-size:18px;font-weight:700;color:#fff;")
        root.addWidget(title)

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignLeft)

        self.model_combo = QComboBox()
        for spec in MODELS.values():
            self.model_combo.addItem(f"{spec.label}  ({spec.size_gb:.1f} GB)", spec.key)
        keys = list(MODELS.keys())
        if settings.model_key in keys:
            self.model_combo.setCurrentIndex(keys.index(settings.model_key))
        form.addRow("Model", self.model_combo)

        model_row = QHBoxLayout()
        self.model_path_edit = QLineEdit(settings.model_path or "")
        self.model_path_edit.setPlaceholderText("Boş = models/ klasöründeki model")
        browse = QPushButton("Gözat")
        browse.setObjectName("GhostBtn")
        browse.clicked.connect(self._pick_model)
        model_row.addWidget(self.model_path_edit, 1)
        model_row.addWidget(browse)
        form.addRow("Özel GGUF", model_row)

        self.backend_combo = QComboBox()
        self.backend_combo.addItem("Otomatik", "auto")
        self.backend_combo.addItem("GPU (CUDA)", "cuda")
        self.backend_combo.addItem("CPU", "cpu")
        idx = self.backend_combo.findData(settings.backend)
        self.backend_combo.setCurrentIndex(max(idx, 0))
        form.addRow("Hızlandırma", self.backend_combo)

        self.ctx_spin = QSpinBox()
        self.ctx_spin.setRange(1024, 32768)
        self.ctx_spin.setSingleStep(1024)
        self.ctx_spin.setValue(settings.n_ctx)
        form.addRow("Bağlam (token)", self.ctx_spin)

        self.temp_slider = QSlider(Qt.Horizontal)
        self.temp_slider.setRange(0, 150)
        self.temp_slider.setValue(int(settings.temperature * 100))
        self.temp_label = QLabel(f"{settings.temperature:.2f}")
        self.temp_label.setStyleSheet(f"color:{theme.TEXT_DIM};")
        self.temp_slider.valueChanged.connect(
            lambda v: self.temp_label.setText(f"{v / 100:.2f}")
        )
        temp_row = QHBoxLayout()
        temp_row.addWidget(self.temp_slider, 1)
        temp_row.addWidget(self.temp_label)
        form.addRow("Yaratıcılık", temp_row)

        self.max_tokens_spin = QSpinBox()
        self.max_tokens_spin.setRange(128, 4096)
        self.max_tokens_spin.setSingleStep(128)
        self.max_tokens_spin.setValue(settings.max_tokens)
        form.addRow("Maks. yanıt (token)", self.max_tokens_spin)

        self.threads_spin = QSpinBox()
        self.threads_spin.setRange(1, 32)
        self.threads_spin.setValue(settings.n_threads)
        form.addRow("CPU iş parçacığı", self.threads_spin)

        # Sistem komutu arayüzde gösterilmez (gizli alan). Varsayılan prompt
        # doğrudan Settings'ten okunur, kayıtlı ayar dosyasından değil.
        self.system_edit = QTextEdit()
        self.system_edit.setPlainText(Settings().system_prompt)
        self.system_edit.setFixedHeight(1)
        self.system_edit.setVisible(False)

        root.addLayout(form)

        hw_info = QLabel(
            f"Sistem: {hw.cpu_name} • RAM {hw.ram_gb:.0f} GB"
            + (f" • GPU {hw.gpu_name} ({hw.vram_gb:.0f} GB)" if hw.gpu_name else "")
        )
        hw_info.setWordWrap(True)
        hw_info.setStyleSheet(f"color:{theme.TEXT_FAINT};font-size:11px;")
        root.addWidget(hw_info)

        note = QLabel(
            "Model veya hızlandırma değişikliği kaydettikten sonra model yeniden yüklenir."
        )
        note.setWordWrap(True)
        note.setStyleSheet(f"color:{theme.GOLD};font-size:11px;")
        root.addWidget(note)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        cancel = QPushButton("Vazgeç")
        cancel.setObjectName("GhostBtn")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Kaydet")
        save.setObjectName("Primary")
        save.clicked.connect(self.accept)
        btn_row.addWidget(cancel)
        btn_row.addWidget(save)
        root.addLayout(btn_row)

    def _pick_model(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "GGUF model dosyası seç", str(app_dir() / "models"), "GGUF (*.gguf)"
        )
        if path:
            self.model_path_edit.setText(path)

    def result_settings(self) -> Settings:
        s = self.settings
        s.model_key = self.model_combo.currentData()
        s.model_path = self.model_path_edit.text().strip()
        s.backend = self.backend_combo.currentData()
        s.n_ctx = self.ctx_spin.value()
        s.temperature = round(self.temp_slider.value() / 100, 2)
        s.max_tokens = self.max_tokens_spin.value()
        s.n_threads = self.threads_spin.value()
        typed = self.system_edit.toPlainText().strip()
        s.system_prompt = typed if typed and typed != Settings().system_prompt else Settings().system_prompt
        return s


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — Yerel Yapay Zekâ")
        self.setWindowIcon(make_icon())
        self.resize(1300, 840)
        self.setMinimumSize(1000, 660)

        self.settings = Settings.load()
        self.hw: HardwareInfo = detect_hardware(self.settings.backend)
        self.server = LlamaServer()
        self.load_worker = None
        self.chat_worker = None
        self.title_worker = None
        self.model_ready = False
        self._current_path: str = ""

        # Tarayicidan sohbet icin kucuk kopru sunucu (yalniz 127.0.0.1)
        self.web = WebChatServer()
        self.web.upstream = lambda: self.server.base_url if self.model_ready else ""
        self.web.model_name = lambda: Path(self._current_path).stem if self._current_path else "royal-ai"
        self.web.start()

        self.stack = QStackedWidget()
        self.stack.setObjectName("Root")
        self.setCentralWidget(self.stack)

        self.chat_screen = ChatScreen()
        self._wire_chat_screen()
        self.stack.addWidget(self.chat_screen)

        self.setup_screen: SetupScreen | None = None
        self._install_theme()

        QTimer.singleShot(120, self._boot)

    # ------------------------------------------------------------ tema
    def _install_theme(self) -> None:
        self.setStyleSheet(theme.STYLESHEET)
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(theme.STYLESHEET)

    # ------------------------------------------------------------ acilis
    def _boot(self) -> None:
        if find_server_binary() is None:
            QMessageBox.critical(
                self,
                "Royal AI",
                "llama-server.exe bulunamadı.\n\n"
                "Uygulamanın 'bin/llama' klasörü eksik görünüyor. "
                "Kurulumu yeniden yapın veya klasörü uygulamanın yanına kopyalayın.",
            )
            self.close()
            return

        model = self._resolve_model_path()
        if model is None:
            self._show_setup()
        else:
            self._current_path = str(model)
            self._show_chat_and_load(str(model))

    def _resolve_model_path(self) -> Path | None:
        if self.settings.model_path:
            custom = Path(self.settings.model_path)
            if custom.exists():
                return custom
        spec = get_spec(self.settings.model_key)
        if spec.local_path.exists() and spec.local_path.stat().st_size > 100 * 1024 * 1024:
            return spec.local_path
        return first_installed_model()

    def _show_setup(self) -> None:
        recommended = recommended_model(self.hw.ram_gb, self.hw.vram_gb)
        if self.settings.model_key not in MODELS:
            self.settings.model_key = recommended
        self.setup_screen = SetupScreen(self.hw, self.settings.model_key)
        self.setup_screen.model_ready.connect(self._on_setup_model_ready)
        self.setup_screen.start_ready.connect(self._on_setup_model_ready)
        self.stack.addWidget(self.setup_screen)
        self.stack.setCurrentWidget(self.setup_screen)

    def _on_setup_model_ready(self, path: str) -> None:
        self._current_path = path
        for spec in MODELS.values():
            if str(spec.local_path) == path:
                self.settings.model_key = spec.key
                break
        self.settings.save()
        self._show_chat_and_load(path)

    def _show_chat_and_load(self, model_path: str) -> None:
        self.stack.setCurrentWidget(self.chat_screen)
        self.chat_screen.refresh_history()
        if not self.chat_screen.current_chat:
            self.chat_screen.start_new_chat()
        self.chat_screen.set_model_status(False, Path(model_path).name)
        self._load_model(model_path)

    # ------------------------------------------------------- model yukle
    def _load_model(self, model_path: str) -> None:
        if self.load_worker is not None and self.load_worker.isRunning():
            return
        hw = detect_hardware(self.settings.backend)
        self.hw = hw
        device = (
            f"GPU • {hw.gpu_name}" if hw.backend == "cuda" and hw.gpu_layers != 0
            else f"CPU • {hw.cpu_threads} iş parçacığı"
        )
        self.model_ready = False
        self.chat_screen.set_busy(True)
        self.chat_screen.set_model_status(False, Path(model_path).name, device)
        self.statusBar().showMessage("Model yükleniyor...")

        self.load_worker = workers_module.ServerLoadWorker(
            self.server,
            model_path=model_path,
            n_gpu_layers=hw.gpu_layers,
            n_ctx=self.settings.n_ctx,
            n_threads=min(self.settings.n_threads, hw.cpu_threads),
            device_label=device,
        )
        self.load_worker.ready.connect(self._on_model_ready)
        self.load_worker.failed.connect(self._on_model_failed)
        self.load_worker.start()

    def _on_model_ready(self, device: str) -> None:
        self.model_ready = True
        name = Path(self._current_path).stem
        self.chat_screen.set_model_status(True, name, device)
        self.chat_screen.set_busy(False)
        self.statusBar().showMessage(f"Model hazır — {device}")
        self.chat_screen.focus_input()
        self.chat_screen.set_web_status(self.web.running, self.web.url)

    def _on_model_failed(self, message: str) -> None:
        self.model_ready = False
        self.chat_screen.set_busy(False)
        self.statusBar().showMessage("Model yüklenemedi")
        QMessageBox.warning(
            self,
            "Model yüklenemedi",
            message
            + "\n\nİpucu: Ayarlar'dan 'CPU' hızlandırmayı seçip tekrar deneyin "
            "veya daha küçük bir model (Qwen3 4B) kullanın.",
        )

    # ------------------------------------------------------- sohbet akisi
    def _wire_chat_screen(self) -> None:
        cs = self.chat_screen
        cs.send_message.connect(self._on_user_message)
        cs.stop_requested.connect(self._on_stop)
        cs.new_chat_requested.connect(self._on_new_chat)
        cs.chat_selected.connect(self._on_chat_selected)
        cs.delete_chat_requested.connect(self._on_delete_chat)
        cs.settings_requested.connect(self._open_settings)

    def _on_new_chat(self) -> None:
        if self.chat_worker is not None and self.chat_worker.isRunning():
            return
        self.chat_screen.start_new_chat()

    def _on_chat_selected(self, chat_id: str) -> None:
        if self.chat_worker is not None and self.chat_worker.isRunning():
            return
        chat = load_chat(chats_dir() / f"{chat_id}.json")
        if chat is not None:
            self.chat_screen.show_chat(chat)

    def _on_delete_chat(self, chat_id: str) -> None:
        chat = load_chat(chats_dir() / f"{chat_id}.json")
        if chat is None:
            return
        answer = QMessageBox.question(
            self,
            "Sohbeti sil",
            f"'{chat.title}' sohbeti silinsin mi?\nBu işlem geri alınamaz.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        chat.delete()
        self.chat_screen.start_new_chat()

    def _on_stop(self) -> None:
        if self.chat_worker is not None:
            self.chat_worker.request_stop()

    def _on_user_message(self, text: str) -> None:
        if not self.model_ready:
            self.chat_screen.show_error(
                "Model henüz hazır değil. Lütfen yükleme tamamlanana kadar bekleyin."
            )
            return
        chat = self.chat_screen.current_chat
        if chat is None:
            chat = new_chat()
            self.chat_screen.show_chat(chat)

        chat.messages.append(Message(role="user", content=text))
        chat.save()
        self.chat_screen.add_user_message(text)

        if chat.title == "Yeni sohbet":
            chat.rename_from_first_message()
            self.chat_screen.title_label.setText(chat.title)
            self.chat_screen.refresh_history()

        history = [
            {"role": m.role, "content": m.content} for m in chat.messages[:-1][-12:]
        ]
        messages = [{"role": "system", "content": self.settings.system_prompt}] + history
        messages.append({"role": "user", "content": text})

        self.chat_screen.set_busy(True)
        self.chat_screen.begin_assistant()

        self.chat_worker = workers_module.ChatWorker(
            self.server,
            messages=messages,
            temperature=self.settings.temperature,
            top_p=self.settings.top_p,
            top_k=self.settings.top_k,
            repeat_penalty=self.settings.repeat_penalty,
            max_tokens=self.settings.max_tokens,
        )
        self.chat_worker.token.connect(self.chat_screen.append_stream)
        self.chat_worker.finished_ok.connect(
            lambda out, secs, toks: self._on_reply_done(chat, out, secs, toks)
        )
        self.chat_worker.failed.connect(self._on_reply_failed)
        self.chat_worker.start()

    def _on_reply_done(self, chat: Chat, text: str, seconds: float, tokens: int) -> None:
        self.chat_screen.end_assistant(text)
        self.chat_screen.set_busy(False)
        if text.strip():
            chat.messages.append(Message(role="assistant", content=text))
            chat.save()
            self.chat_screen.refresh_history()
            speed = tokens / seconds if seconds > 0 else 0
            self.statusBar().showMessage(
                f"{tokens} token • {seconds:.1f} sn • {speed:.1f} token/sn"
            )
        self.chat_screen.focus_input()

        if chat.title == "Yeni sohbet" and chat.messages:
            first = next((m.content for m in chat.messages if m.role == "user"), "")
            if first:
                self.title_worker = workers_module.TitleWorker(self.server, chat.id, first)
                self.title_worker.title_ready.connect(self._on_title_ready)
                self.title_worker.start()

    def _on_title_ready(self, chat_id: str, title: str) -> None:
        chat = load_chat(chats_dir() / f"{chat_id}.json")
        if chat is None:
            return
        chat.title = title
        chat.save()
        if self.chat_screen.current_chat and self.chat_screen.current_chat.id == chat_id:
            self.chat_screen.current_chat.title = title
            self.chat_screen.title_label.setText(title)
        self.chat_screen.refresh_history()

    def _on_reply_failed(self, message: str) -> None:
        self.chat_screen.show_error(message)
        self.chat_screen.set_busy(False)
        self.statusBar().showMessage("Yanıt alınamadı")

    # ------------------------------------------------------------ ayarlar
    def _open_settings(self) -> None:
        dialog = SettingsDialog(self.settings, self.hw, self)
        if dialog.exec() != QDialog.Accepted:
            return
        old_model = self._resolve_model_path()
        old_backend = self.settings.backend
        new_settings = dialog.result_settings()
        new_settings.save()
        self.settings = new_settings
        new_model = self._resolve_model_path()

        if new_model is None:
            self._show_setup()
            return

        if str(old_model) != str(new_model) or old_backend != new_settings.backend:
            self._current_path = str(new_model)
            self._load_model(str(new_model))
        else:
            self.hw = detect_hardware(self.settings.backend)
            self.chat_screen.set_model_status(
                self.model_ready,
                Path(self._current_path).stem if self._current_path else "",
                self.hw.summary,
            )

    # ------------------------------------------------------------- kapanis
    def closeEvent(self, event) -> None:  # noqa: N802
        if self.chat_worker is not None and self.chat_worker.isRunning():
            self.chat_worker.request_stop()
            self.chat_worker.wait(3000)
        if self.load_worker is not None and self.load_worker.isRunning():
            self.load_worker.wait(2000)
        self.web.stop()
        self.server.stop()
        self.settings.save()
        super().closeEvent(event)
