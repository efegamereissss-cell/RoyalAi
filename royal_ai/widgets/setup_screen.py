"""Kurulum / ilk acilis ekrani: model indirme ve donanim ozeti."""
from __future__ import annotations

import threading

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .. import theme
from ..hardware import HardwareInfo
from ..model_manager import MODELS, DownloadCancelled, ModelSpec, download_model, find_installed_models


class DownloadWorker(QThread):
    progress = Signal(float, int, int, float)
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, spec: ModelSpec, parent=None) -> None:
        super().__init__(parent)
        self.spec = spec
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    def run(self) -> None:  # noqa: D401
        try:
            path = download_model(
                self.spec,
                on_progress=lambda p, d, t, s: self.progress.emit(p, d, t, s),
                cancel_event=self._cancel,
            )
            self.finished_ok.emit(str(path))
        except DownloadCancelled:
            self.failed.emit("İndirme iptal edildi.")
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(f"İndirme başarısız: {exc}")


class SetupScreen(QWidget):
    """Model yoksa gosterilen kurulum ekrani."""

    start_ready = Signal(str)      # model yolu
    model_ready = Signal(str)      # indirme bitti -> dogrudan basla
    quit_requested = Signal()

    def __init__(self, hw: HardwareInfo, default_key: str, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Root")
        self.hw = hw
        self.worker: DownloadWorker | None = None
        self._selected: ModelSpec = MODELS.get(default_key, MODELS["qwen3-4b"])

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)

        card = QFrame()
        card.setObjectName("SetupCard")
        card.setFixedWidth(640)
        card.setStyleSheet(
            f"""
            QFrame#SetupCard {{
                background: {theme.SURFACE};
                border: 1px solid {theme.BORDER_HI};
                border-radius: 20px;
            }}
            """
        )
        col = QVBoxLayout(card)
        col.setContentsMargins(34, 30, 34, 30)
        col.setSpacing(14)

        crown = QLabel("R")
        crown.setAlignment(Qt.AlignCenter)
        crown.setFixedSize(56, 56)
        crown.setStyleSheet(
            f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 {theme.ACCENT_HI}, stop:1 {theme.ACCENT_DEEP});
            color: white; border-radius: 16px; font-size: 26px; font-weight: 800;
            """
        )
        col.addWidget(crown, alignment=Qt.AlignHCenter)

        title = QLabel("Royal AI")
        title.setAlignment(Qt.AlignHCenter)
        title.setStyleSheet("color:#ffffff;font-size:26px;font-weight:800;letter-spacing:0.5px;")
        col.addWidget(title)

        sub = QLabel(
            "Cihazınızda çalışan, tamamen çevrimdışı yapay zekâ. "
            "Başlamak için bir model seçin ve indirin."
        )
        sub.setWordWrap(True)
        sub.setAlignment(Qt.AlignHCenter)
        sub.setStyleSheet(f"color:{theme.TEXT_DIM};font-size:12.5px;")
        col.addWidget(sub)

        # --- donanim karti ---
        hw_box = QFrame()
        hw_box.setStyleSheet(
            f"""
            background: {theme.BG_DEEP};
            border: 1px solid {theme.BORDER};
            border-radius: 12px;
            """
        )
        hw_layout = QVBoxLayout(hw_box)
        hw_layout.setContentsMargins(14, 12, 14, 12)
        hw_layout.setSpacing(4)
        hw_title = QLabel("SİSTEM")
        hw_title.setStyleSheet(
            f"color:{theme.TEXT_FAINT};font-size:10px;font-weight:700;letter-spacing:1px;"
        )
        hw_layout.addWidget(hw_title)
        hw_label = QLabel(
            f"{hw.cpu_name}\n"
            f"RAM: {hw.ram_gb:.0f} GB   •   "
            + (
                f"GPU: {hw.gpu_name} ({hw.vram_gb:.0f} GB VRAM) — hızlandırma açık"
                if hw.backend == "cuda"
                else "GPU hızlandırma yok — CPU modu"
            )
        )
        hw_label.setWordWrap(True)
        hw_label.setStyleSheet(f"color:{theme.TEXT};font-size:12px;")
        hw_layout.addWidget(hw_label)
        col.addWidget(hw_box)

        # --- model secimi ---
        pick_label = QLabel("MODEL")
        pick_label.setStyleSheet(
            f"color:{theme.TEXT_FAINT};font-size:10px;font-weight:700;letter-spacing:1px;"
        )
        col.addWidget(pick_label)

        self.model_combo = QComboBox()
        for spec in MODELS.values():
            self.model_combo.addItem(
                f"{spec.label}  —  {spec.size_gb:.1f} GB", spec.key
            )
        keys = list(MODELS.keys())
        if self._selected.key in keys:
            self.model_combo.setCurrentIndex(keys.index(self._selected.key))
        self.model_combo.currentIndexChanged.connect(self._on_model_changed)
        col.addWidget(self.model_combo)

        self.model_desc = QLabel(self._selected.description)
        self.model_desc.setWordWrap(True)
        self.model_desc.setStyleSheet(f"color:{theme.TEXT_DIM};font-size:11.5px;")
        col.addWidget(self.model_desc)

        # --- ilerleme ---
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        col.addWidget(self.progress)

        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet(f"color:{theme.TEXT_DIM};font-size:11.5px;")
        col.addWidget(self.status)

        # --- dugmeler ---
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.download_btn = QPushButton("Modeli indir ve başla")
        self.download_btn.setObjectName("Primary")
        self.download_btn.clicked.connect(self._on_download_clicked)
        btn_row.addWidget(self.download_btn, 1)

        self.skip_btn = QPushButton("Mevcut modeli kullan")
        self.skip_btn.setObjectName("GhostBtn")
        self.skip_btn.clicked.connect(self._on_skip)
        self.skip_btn.setVisible(bool(find_installed_models()))
        btn_row.addWidget(self.skip_btn)
        col.addLayout(btn_row)

        note = QLabel(
            "İndirme yalnızca bir kez yapılır. Model bilgisayarınızda saklanır; "
            "sohbetleriniz hiçbir sunucuya gönderilmez."
        )
        note.setWordWrap(True)
        note.setAlignment(Qt.AlignHCenter)
        note.setStyleSheet(f"color:{theme.TEXT_FAINT};font-size:10.5px;")
        col.addWidget(note)

        row.addWidget(card)
        row.addStretch(1)
        root.addLayout(row)
        root.addStretch(1)

        existing = find_installed_models()
        if existing:
            self.status.setText(f"Bu bilgisayarda hazır model bulundu: {existing[0].name}")

    # ---- olaylar ----
    def _on_model_changed(self, index: int) -> None:
        key = self.model_combo.itemData(index)
        self._selected = MODELS.get(key, MODELS["qwen3-4b"])
        self.model_desc.setText(self._selected.description)

    def _on_download_clicked(self) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            return
        self.download_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.progress.setValue(0)
        self.status.setText("Bağlantı kuruluyor...")
        self.worker = DownloadWorker(self._selected, self)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished_ok.connect(self._on_done)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()
        self.download_btn.setText("İptal et")
        self.download_btn.setEnabled(True)

    def _on_progress(self, pct: float, done: int, total: int, speed: float) -> None:
        self.progress.setValue(int(pct))
        gb_done = done / (1024**3)
        gb_total = total / (1024**3) if total else self._selected.size_gb
        self.status.setText(
            f"İndiriliyor: {gb_done:.2f} / {gb_total:.2f} GB  •  "
            f"%{pct:.1f}  •  {speed:.1f} MB/s"
        )

    def _on_done(self, path: str) -> None:
        self.status.setText("Model indirildi. Royal AI başlatılıyor...")
        self.progress.setValue(100)
        self.download_btn.setEnabled(False)
        self.model_ready.emit(path)

    def _on_failed(self, message: str) -> None:
        self.status.setText(message)
        self.status.setStyleSheet(f"color:{theme.RED};font-size:11.5px;")
        self.download_btn.setText("Tekrar dene")
        self.download_btn.setEnabled(True)
        self.progress.setVisible(False)

    def _on_skip(self) -> None:
        existing = find_installed_models()
        if existing:
            self.start_ready.emit(str(existing[0]))

    def closeEvent(self, event) -> None:  # noqa: N802
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(1500)
        super().closeEvent(event)
