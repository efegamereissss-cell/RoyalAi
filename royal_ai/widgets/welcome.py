"""Sohbet ekraninin ust kisminda gosterilen karsilama / bos durum ekrani."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from .. import theme

SUGGESTIONS = [
    ("Kod yaz", "Python ile bir klasördeki dosyaları listeleyen bir betik yaz."),
    ("Özet çıkar", "Bu metni üç maddede özetle: "),
    ("Türkçeye çevir", "Şu metni doğal bir Türkçeyle çevir: "),
    ("Fikir ver", "Küçük bir kafe için 5 isim ve slogan öner."),
]


class WelcomePane(QWidget):
    """Bos sohbette gosterilen karsilama ekrani."""

    prompt_chosen = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        col = QVBoxLayout(self)
        col.setContentsMargins(40, 40, 40, 30)
        col.setSpacing(14)
        col.addStretch(1)

        mark = QLabel("R")
        mark.setAlignment(Qt.AlignCenter)
        mark.setFixedSize(64, 64)
        mark.setStyleSheet(
            f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 {theme.ACCENT_HI}, stop:1 {theme.ACCENT_DEEP});
            color: white; border-radius: 19px; font-size: 30px; font-weight: 800;
            """
        )
        col.addWidget(mark, alignment=Qt.AlignHCenter)

        title = QLabel("Royal AI'ye hoş geldin")
        title.setAlignment(Qt.AlignHCenter)
        title.setStyleSheet("color:#ffffff;font-size:24px;font-weight:700;")
        col.addWidget(title)

        sub = QLabel(
            "Tamamen bu bilgisayarda çalışır, internet gerekmez. "
            "Onlyany_ tarafından yaratıldı."
        )
        sub.setAlignment(Qt.AlignHCenter)
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color:{theme.TEXT_DIM};font-size:12.5px;")
        col.addWidget(sub)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        for index, (headline, prompt) in enumerate(SUGGESTIONS):
            card = QPushButton(f"{headline}\n{prompt if len(prompt) < 62 else prompt[:59] + '…'}")
            card.setCursor(Qt.PointingHandCursor)
            card.setMinimumHeight(64)
            card.setStyleSheet(
                f"""
                QPushButton {{
                    background: {theme.SURFACE};
                    border: 1px solid {theme.BORDER};
                    border-radius: 12px;
                    color: {theme.TEXT};
                    font-size: 12px;
                    text-align: left;
                    padding: 10px 14px;
                }}
                QPushButton:hover {{
                    background: {theme.SURFACE_HI};
                    border-color: {theme.ACCENT};
                }}
                """
            )
            card.clicked.connect(lambda _=False, p=prompt: self.prompt_chosen.emit(p))
            grid.addWidget(card, index // 2, index % 2)

        holder = QWidget()
        holder.setMaximumWidth(760)
        inner = QVBoxLayout(holder)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.addLayout(grid)
        col.addWidget(holder, alignment=Qt.AlignHCenter)

        col.addStretch(1)

        footer = QLabel("Model: Qwen3 • Yerel • Çevrimdışı")
        footer.setAlignment(Qt.AlignHCenter)
        footer.setStyleSheet(f"color:{theme.TEXT_FAINT};font-size:10.5px;")
        col.addWidget(footer)
