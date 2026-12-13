"""Sohbet balonlari: rol etiketi, parcali metin, kod bloklari ve Kopyala dugmeleri.

Metin parcalari ve kod bloklari ayri widget'lar olarak dizilir; boylece uzun
kod bloklari kesilmez ve her blogun kendi Kopyala dugmesi olur.
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .. import theme
from ..markdown_render import code_block_html, extract_code_blocks, render_markdown, split_segments

MONO = "Consolas, 'Cascadia Mono', monospace"


class CopyButton(QPushButton):
    """Kisa sure 'Kopyalandi' yazip eski haline donen kopyalama dugmesi."""

    def __init__(self, text_provider, label: str = "Kopyala", parent=None) -> None:
        super().__init__(label, parent)
        self._provider = text_provider
        self._base_label = label
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(23)
        self.setStyleSheet(
            f"""
            QPushButton {{
                background: {theme.SURFACE_HI};
                border: 1px solid {theme.BORDER_HI};
                border-radius: 7px;
                color: {theme.TEXT_DIM};
                font-size: 11px;
                padding: 1px 10px;
            }}
            QPushButton:hover {{
                background: {theme.BORDER_HI};
                color: {theme.TEXT};
            }}
            """
        )
        self.clicked.connect(self._copy)

    def _copy(self) -> None:
        text = self._provider() or ""
        if not text:
            return
        QGuiApplication.clipboard().setText(text)
        self.setText("Kopyalandi ✓")
        QTimer.singleShot(1500, lambda: self.setText(self._base_label))


class RichText(QTextBrowser):
    """Kaydirma cubugu olmayan, icerige gore boyutlanan zengin metin alani."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setOpenExternalLinks(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet(
            f"""
            QTextBrowser {{
                background: transparent;
                border: none;
                color: {theme.TEXT};
                font-size: 13.5px;
            }}
            """
        )
        self.document().setDocumentMargin(0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)

    def fit_height(self, width: int) -> int:
        width = max(width, 240)
        self.document().setTextWidth(width)
        height = int(self.document().size().height()) + 4
        self.setFixedHeight(height)
        return height


class CodeBlock(QFrame):
    """Tek bir kod blogu: dil etiketi, Kopyala dugmesi ve vurgulanmis kod."""

    def __init__(self, code: str, language: str, parent=None) -> None:
        super().__init__(parent)
        self._code = code
        self.setObjectName("CodeBlock")
        self.setStyleSheet(
            f"""
            QFrame#CodeBlock {{
                background: #12151c;
                border: 1px solid {theme.BORDER};
                border-radius: 10px;
            }}
            """
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 10)
        layout.setSpacing(4)

        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        lang = QLabel((language or "kod").lower())
        lang.setStyleSheet(
            f"color:{theme.TEXT_FAINT};font-size:10.5px;font-family:{MONO};"
        )
        head.addWidget(lang)
        head.addStretch(1)
        head.addWidget(CopyButton(lambda: self._code, "Kopyala"))
        layout.addLayout(head)

        self.body = RichText()
        self.body.setHtml(code_block_html(code, language))
        self.body.setStyleSheet(
            f"""
            QTextBrowser {{
                background: transparent;
                border: none;
                color: {theme.TEXT};
                font-family: {MONO};
                font-size: 12.5px;
            }}
            """
        )
        layout.addWidget(self.body)
        self.body.fit_height(self.width() - 28)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.body.fit_height(self.width() - 30)


class MessageBubble(QWidget):
    """Tek bir mesaj. Rol: 'user' veya 'assistant'."""

    retry_requested = Signal()

    def __init__(self, role: str, text: str = "", parent=None) -> None:
        super().__init__(parent)
        self.role = role
        self._text = text
        self._streaming = False
        self._segments: list[tuple[str, str, str]] = []
        self._code_widgets: dict[int, CodeBlock] = {}
        self._prose_widgets: dict[int, RichText] = {}

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        self._bubble = QFrame()
        self._bubble.setObjectName("UserBubble" if role == "user" else "AssistBubble")
        self._bubble.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        if role == "user":
            self._bubble.setMaximumWidth(780)
        else:
            self._bubble.setMinimumWidth(360)
            self._bubble.setMaximumWidth(980)

        self._col = QVBoxLayout(self._bubble)
        self._col.setContentsMargins(16, 12, 16, 13)
        self._col.setSpacing(6)

        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        tag = QLabel("SEN" if role == "user" else "ROYAL AI")
        tag.setObjectName("RoleTagUser" if role == "user" else "RoleTag")
        head.addWidget(tag)
        head.addStretch(1)
        self.copy_btn = CopyButton(lambda: self._text)
        self.copy_btn.setVisible(False)
        head.addWidget(self.copy_btn)
        if role == "assistant":
            self.retry_btn = CopyButton(lambda: None, "Yeniden dene")
            self.retry_btn.setVisible(False)
            self.retry_btn.clicked.disconnect()
            self.retry_btn.clicked.connect(self.retry_requested.emit)
            head.addWidget(self.retry_btn)
        self._col.addLayout(head)

        if role == "user":
            outer.addStretch(1)
            outer.addWidget(self._bubble, 4)
        else:
            outer.addWidget(self._bubble, 1)

        self.set_text(text)

    # ------------------------------------------------------------- icerik
    def _clear_content(self) -> None:
        for widget in list(self._code_widgets.values()) + list(self._prose_widgets.values()):
            self._col.removeWidget(widget)
            widget.setParent(None)
            widget.deleteLater()
        self._code_widgets.clear()
        self._prose_widgets.clear()

    def set_text(self, text: str, streaming: bool = False) -> None:
        self._text = text
        self._streaming = streaming
        self._segments = split_segments(text)

        # Son parca akis sirasinda buyuyebilir: onu her seferinde yeniden kur.
        self._clear_content()
        last_index = len(self._segments) - 1

        for index, (kind, lang, content) in enumerate(self._segments):
            if kind == "prose":
                cleaned = content
                while cleaned.endswith("\n") or cleaned.endswith("\r"):
                    cleaned = cleaned[:-1]
                if not cleaned.strip():
                    continue
                widget = RichText()
                html = render_markdown(cleaned)
                if streaming and index == last_index:
                    html += f'<span style="color:{theme.ACCENT_HI};font-size:14px;">▍</span>'
                widget.setHtml(html)
                self._prose_widgets[index] = widget
                self._col.addWidget(widget)
            else:
                if streaming and index == last_index:
                    # yarim kalan kod blogu: sade goster
                    widget = RichText()
                    widget.setStyleSheet(
                        f"QTextBrowser{{background:#12151c;border:1px solid {theme.BORDER};"
                        f"border-radius:10px;color:{theme.TEXT};font-family:{MONO};"
                        "font-size:12.5px;padding:8px;}"
                    )
                    widget.setHtml(code_block_html(content, lang))
                    self._prose_widgets[index] = widget
                    self._col.addWidget(widget)
                else:
                    block = CodeBlock(content, lang)
                    self._code_widgets[index] = block
                    self._col.addWidget(block)

        self._relayout()
        if not streaming and text.strip():
            self.copy_btn.setVisible(True)
            if self.role == "assistant" and hasattr(self, "retry_btn"):
                self.retry_btn.setVisible(True)

    def append_text(self, piece: str) -> None:
        self.set_text(self._text + piece, streaming=True)

    def finish(self, final_text: str | None = None) -> None:
        if final_text is not None:
            self._text = final_text
        self.set_text(self._text, streaming=False)

    def text(self) -> str:
        return self._text

    def set_error(self, message: str) -> None:
        self._text = message
        self._clear_content()
        widget = RichText()
        widget.setHtml(f'<span style="color:{theme.RED};">{message}</span>')
        self._prose_widgets[0] = widget
        self._col.addWidget(widget)
        self._relayout()

    def _relayout(self) -> None:
        width = max(self._bubble.width() - 34, 260)
        if self._bubble.width() < 300:  # henuz yerlesmedi
            width = 620 if self.role == "assistant" else 520
        for widget in self._prose_widgets.values():
            widget.fit_height(width)
        self.updateGeometry()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._relayout()


def typing_bubble() -> MessageBubble:
    bubble = MessageBubble("assistant", "")
    widget = RichText()
    widget.setHtml(
        f'<span style="color:{theme.TEXT_DIM};">Royal AI düşünüyor</span>'
        f'<span style="color:{theme.ACCENT_HI};font-size:14px;"> ▍</span>'
    )
    bubble._prose_widgets[0] = widget
    bubble._col.addWidget(widget)
    bubble._relayout()
    return bubble
