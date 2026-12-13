"""Sohbet ekrani: sol gecmis listesi, orta mesaj alani, alt giris kutusu."""
from __future__ import annotations

from PySide6.QtCore import QEvent, Qt, QTimer, Signal
from PySide6.QtGui import QFont, QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import theme
from .chat_bubble import MessageBubble, typing_bubble
from .welcome import WelcomePane
from ..chat_store import Chat, human_time, list_chats, new_chat


class ChatListWidget(QListWidget):
    """Sohbet gecmisi listesi (iki satirli baslik + zaman)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("ChatList")
        self.setSpacing(0)
        self.setUniformItemSizes(False)
        self.setWordWrap(True)


class InputBox(QTextEdit):
    send_requested = Signal()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            if event.modifiers() & Qt.ShiftModifier:
                super().keyPressEvent(event)
                return
            self.send_requested.emit()
            return
        super().keyPressEvent(event)


class ChatScreen(QWidget):
    send_message = Signal(str)
    stop_requested = Signal()
    new_chat_requested = Signal()
    chat_selected = Signal(str)
    delete_chat_requested = Signal(str)
    settings_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Root")
        self.current_chat: Chat | None = None
        self.bubbles: list[MessageBubble] = []
        self._typing: MessageBubble | None = None
        self._streaming_bubble: MessageBubble | None = None
        self._stream_buffer: list[str] = []
        self._flush_timer = QTimer(self)
        self._flush_timer.setInterval(45)
        self._flush_timer.timeout.connect(self._flush_stream)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_sidebar())
        root.addWidget(self._build_main(), 1)

    # ------------------------------------------------------------------ sol
    def _build_sidebar(self) -> QWidget:
        side = QFrame()
        side.setObjectName("Sidebar")
        side.setFixedWidth(268)
        col = QVBoxLayout(side)
        col.setContentsMargins(14, 16, 14, 14)
        col.setSpacing(12)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        mark = QLabel("R")
        mark.setAlignment(Qt.AlignCenter)
        mark.setFixedSize(36, 36)
        mark.setStyleSheet(
            f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 {theme.ACCENT_HI}, stop:1 {theme.ACCENT_DEEP});
            color: white; border-radius: 11px; font-size: 17px; font-weight: 800;
            """
        )
        brand.addWidget(mark)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        t = QLabel("Royal AI")
        t.setObjectName("BrandTitle")
        s = QLabel("yerel • çevrimdışı")
        s.setObjectName("BrandSub")
        brand_text.addWidget(t)
        brand_text.addWidget(s)
        brand.addLayout(brand_text)
        brand.addStretch(1)
        col.addLayout(brand)

        self.new_btn = QPushButton("+   Yeni sohbet")
        self.new_btn.setObjectName("NewChat")
        self.new_btn.setCursor(Qt.PointingHandCursor)
        self.new_btn.clicked.connect(self.new_chat_requested.emit)
        col.addWidget(self.new_btn)

        label = QLabel("SOHBETLER")
        label.setObjectName("SectionLabel")
        col.addWidget(label)

        self.chat_list = ChatListWidget()
        self.chat_list.currentItemChanged.connect(self._on_item_changed)
        self.chat_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.chat_list.customContextMenuRequested.connect(self._on_context_menu)
        col.addWidget(self.chat_list, 1)

        self.delete_btn = QPushButton("Sohbeti sil")
        self.delete_btn.setObjectName("GhostBtn")
        self.delete_btn.clicked.connect(self._delete_current)
        col.addWidget(self.delete_btn)

        # durum karti
        card = QFrame()
        card.setObjectName("StatusCard")
        card_col = QVBoxLayout(card)
        card_col.setContentsMargins(12, 10, 12, 10)
        card_col.setSpacing(3)
        row = QHBoxLayout()
        row.setSpacing(7)
        self.status_dot = QLabel("●")
        self.status_dot.setObjectName("StatusDot")
        self.status_dot.setStyleSheet(f"color:{theme.TEXT_FAINT};")
        row.addWidget(self.status_dot)
        self.status_title = QLabel("Model yükleniyor")
        self.status_title.setObjectName("StatusTitle")
        row.addWidget(self.status_title)
        row.addStretch(1)
        card_col.addLayout(row)
        self.status_sub = QLabel("")
        self.status_sub.setObjectName("StatusSub")
        self.status_sub.setWordWrap(True)
        card_col.addWidget(self.status_sub)
        col.addWidget(card)

        settings_btn = QPushButton("Ayarlar")
        settings_btn.setObjectName("GhostBtn")
        settings_btn.clicked.connect(self.settings_requested.emit)
        col.addWidget(settings_btn)

        return side

    # ---------------------------------------------------------------- orta
    def _build_main(self) -> QWidget:
        main = QWidget()
        main.setObjectName("Root")
        col = QVBoxLayout(main)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        top = QFrame()
        top.setObjectName("TopBar")
        top.setFixedHeight(54)
        top_row = QHBoxLayout(top)
        top_row.setContentsMargins(22, 0, 22, 0)
        top_row.setSpacing(10)
        self.title_label = QLabel("Yeni sohbet")
        self.title_label.setObjectName("ChatTitle")
        top_row.addWidget(self.title_label)
        top_row.addStretch(1)
        self.chip_device = QLabel("GPU")
        self.chip_device.setObjectName("Chip")
        self.chip_model = QLabel("model")
        self.chip_model.setObjectName("Chip")
        top_row.addWidget(self.chip_model)
        top_row.addWidget(self.chip_device)
        col.addWidget(top)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("ChatScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        canvas = QWidget()
        canvas.setObjectName("ChatCanvas")
        self.msg_layout = QVBoxLayout(canvas)
        self.msg_layout.setContentsMargins(26, 22, 26, 16)
        self.msg_layout.setSpacing(14)
        self.msg_layout.addStretch(1)
        self.scroll.setWidget(canvas)

        self.welcome = WelcomePane()
        self.welcome.prompt_chosen.connect(self._on_suggestion)
        col.addWidget(self.welcome, 1)
        col.addWidget(self.scroll, 1)

        col.addWidget(self._build_composer())
        col.addWidget(self._build_web_bar())
        return main

    def _build_web_bar(self) -> QWidget:
        """Tarayicidan sohbet icin yerel adres cubugu."""
        bar = QWidget()
        bar.setObjectName("WebBar")
        row = QHBoxLayout(bar)
        row.setContentsMargins(26, 0, 26, 10)
        row.setSpacing(8)

        self.web_dot = QLabel("●")
        self.web_dot.setStyleSheet(f"color:{theme.TEXT_FAINT};font-size:11px;")
        self.web_label = QLabel("Tarayıcı sohbeti: kapalı")
        self.web_label.setStyleSheet(f"color:{theme.TEXT_FAINT};font-size:11px;")
        row.addWidget(self.web_dot)
        row.addWidget(self.web_label)
        row.addStretch(1)

        self.web_copy = QPushButton("Adresi kopyala")
        self.web_copy.setObjectName("GhostSmall")
        self.web_copy.setCursor(Qt.PointingHandCursor)
        self.web_copy.setVisible(False)
        self.web_copy.clicked.connect(self._copy_web_url)
        row.addWidget(self.web_copy)
        return bar

    def set_web_status(self, running: bool, url: str) -> None:
        self._web_url = url
        if running:
            self.web_dot.setStyleSheet("color:#48d597;font-size:11px;")
            self.web_label.setText(f"Tarayıcı sohbeti açık — {url}")
            self.web_copy.setVisible(True)
        else:
            self.web_dot.setStyleSheet(f"color:{theme.TEXT_FAINT};font-size:11px;")
            self.web_label.setText("Tarayıcı sohbeti: kapalı (port kullanımda olabilir)")
            self.web_copy.setVisible(False)

    def _copy_web_url(self) -> None:
        url = getattr(self, "_web_url", "")
        if not url:
            return
        QApplication.clipboard().setText(url)
        self.web_copy.setText("Kopyalandı")
        QTimer.singleShot(1400, lambda: self.web_copy.setText("Adresi kopyala"))

    def _build_composer(self) -> QWidget:
        wrap = QWidget()
        wrap.setObjectName("Root")
        outer = QVBoxLayout(wrap)
        outer.setContentsMargins(26, 6, 26, 14)
        outer.setSpacing(6)

        box = QFrame()
        box.setObjectName("Composer")
        row = QHBoxLayout(box)
        row.setContentsMargins(14, 10, 10, 10)
        row.setSpacing(10)

        self.input = InputBox()
        self.input.setObjectName("Input")
        self.input.setPlaceholderText(
            "Royal AI'ye bir şey yaz...  (Enter: gönder, Shift+Enter: alt satır)"
        )
        self.input.setFixedHeight(52)
        self.input.send_requested.connect(self._on_send)
        self.input.textChanged.connect(self._autosize)
        self.input.installEventFilter(self)
        row.addWidget(self.input, 1)

        self.send_btn = QPushButton("↑")
        self.send_btn.setObjectName("SendBtn")
        self.send_btn.setCursor(Qt.PointingHandCursor)
        self.send_btn.setToolTip("Gönder (Enter)")
        self.send_btn.clicked.connect(self._on_send)
        row.addWidget(self.send_btn)

        self.stop_btn = QPushButton("■")
        self.stop_btn.setObjectName("StopBtn")
        self.stop_btn.setCursor(Qt.PointingHandCursor)
        self.stop_btn.setToolTip("Yanıtı durdur")
        self.stop_btn.setVisible(False)
        self.stop_btn.clicked.connect(self.stop_requested.emit)
        row.addWidget(self.stop_btn)

        outer.addWidget(box)
        hint = QLabel("Royal AI hata yapabilir. Önemli bilgileri doğrulayın.")
        hint.setObjectName("Hint")
        hint.setAlignment(Qt.AlignHCenter)
        outer.addWidget(hint)
        return wrap

    def eventFilter(self, obj, event) -> bool:  # noqa: N802
        if obj is self.input and event.type() == QEvent.Wheel:
            return False
        return super().eventFilter(obj, event)

    def _autosize(self) -> None:
        doc_h = int(self.input.document().size().height()) + 22
        self.input.setFixedHeight(max(52, min(doc_h, 180)))

    # ------------------------------------------------------------- gecmis
    def refresh_history(self) -> None:
        self.chat_list.blockSignals(True)
        self.chat_list.clear()
        for chat in list_chats():
            item = QListWidgetItem(f"{chat.title}\n{human_time(chat.updated_at)}")
            item.setData(Qt.UserRole, chat.id)
            item.setToolTip(chat.title)
            self.chat_list.addItem(item)
        self.chat_list.blockSignals(False)
        self._select_in_list(self.current_chat.id if self.current_chat else None)

    def _select_in_list(self, chat_id: str | None) -> None:
        if not chat_id:
            return
        for i in range(self.chat_list.count()):
            item = self.chat_list.item(i)
            if item.data(Qt.UserRole) == chat_id:
                self.chat_list.blockSignals(True)
                self.chat_list.setCurrentItem(item)
                self.chat_list.blockSignals(False)
                return

    def _on_item_changed(self, current, previous) -> None:
        if current is None:
            return
        chat_id = current.data(Qt.UserRole)
        if self.current_chat and chat_id == self.current_chat.id:
            return
        self.chat_selected.emit(chat_id)

    def _on_context_menu(self, pos) -> None:
        item = self.chat_list.itemAt(pos)
        if item is None:
            return
        self.chat_list.setCurrentItem(item)

    def _delete_current(self) -> None:
        if self.current_chat:
            self.delete_chat_requested.emit(self.current_chat.id)

    # -------------------------------------------------------------- sohbet
    def show_chat(self, chat: Chat) -> None:
        self.current_chat = chat
        self.title_label.setText(chat.title)
        self._clear_messages()
        for msg in chat.messages:
            bubble = MessageBubble(msg.role, msg.content)
            bubble.retry_requested.connect(self._on_retry)
            self._add_bubble(bubble)
        self._update_welcome()
        self.refresh_history()
        QTimer.singleShot(30, self._scroll_bottom)

    def start_new_chat(self) -> None:
        self.show_chat(new_chat())
        self.input.setFocus()

    def _clear_messages(self) -> None:
        for bubble in self.bubbles:
            bubble.setParent(None)
            bubble.deleteLater()
        self.bubbles.clear()
        self._typing = None
        self._streaming_bubble = None
        self._stream_buffer.clear()
        self._update_welcome()

    def _add_bubble(self, bubble: MessageBubble) -> None:
        self.msg_layout.insertWidget(self.msg_layout.count() - 1, bubble)
        self.bubbles.append(bubble)
        self._update_welcome()
        QTimer.singleShot(60, self._sync_bubble_heights)

    def _sync_bubble_heights(self) -> None:
        """Balon genisligi oturduktan sonra icerik yuksekligini yeniden hesapla."""
        for bubble in self.bubbles:
            bubble.updateGeometry()
            bubble._relayout()
            bubble.update()

    def _update_welcome(self) -> None:
        """Bos sohbette karsilama ekranini goster, mesaj varsa gizle."""
        empty = not self.bubbles
        self.welcome.setVisible(empty)
        self.scroll.setVisible(not empty)

    def _on_suggestion(self, prompt: str) -> None:
        self.input.setPlainText(prompt)
        self.input.setFocus()

    def _scroll_bottom(self) -> None:
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def add_user_message(self, text: str) -> None:
        bubble = MessageBubble("user", text)
        self._add_bubble(bubble)
        QTimer.singleShot(20, self._scroll_bottom)

    def begin_assistant(self) -> None:
        self._typing = typing_bubble()
        self._add_bubble(self._typing)
        self._stream_buffer.clear()
        self._streaming_bubble = None
        QTimer.singleShot(20, self._scroll_bottom)

    def append_stream(self, piece: str) -> None:
        if self._streaming_bubble is None:
            if self._typing is not None:
                self._typing.setParent(None)
                self._typing.deleteLater()
                if self._typing in self.bubbles:
                    self.bubbles.remove(self._typing)
                self._typing = None
            self._streaming_bubble = MessageBubble("assistant", "")
            self._add_bubble(self._streaming_bubble)
        self._stream_buffer.append(piece)
        if not self._flush_timer.isActive():
            self._flush_timer.start()

    def _flush_stream(self) -> None:
        if self._streaming_bubble is None or not self._stream_buffer:
            self._flush_timer.stop()
            return
        text = "".join(self._stream_buffer)
        self._stream_buffer.clear()
        self._streaming_bubble.append_text(text)
        bar = self.scroll.verticalScrollBar()
        at_bottom = bar.value() >= bar.maximum() - 80
        if at_bottom:
            QTimer.singleShot(10, self._scroll_bottom)

    def end_assistant(self, final_text: str | None = None) -> MessageBubble | None:
        self._flush_timer.stop()
        if self._streaming_bubble is None:
            if self._typing is not None:
                self._typing.setParent(None)
                self._typing.deleteLater()
                if self._typing in self.bubbles:
                    self.bubbles.remove(self._typing)
                self._typing = None
            if not (final_text or "").strip():
                return None
            self._streaming_bubble = MessageBubble("assistant", "")
            self._add_bubble(self._streaming_bubble)
        bubble = self._streaming_bubble
        if self._stream_buffer:
            bubble.append_text("".join(self._stream_buffer))
            self._stream_buffer.clear()
        bubble.finish(final_text)
        self._streaming_bubble = None
        QTimer.singleShot(20, self._scroll_bottom)
        return bubble

    def show_error(self, message: str) -> None:
        self._flush_timer.stop()
        bubble = self._streaming_bubble or self._typing
        if bubble is not None:
            bubble.set_error(message)
        else:
            bubble = MessageBubble("assistant", "")
            bubble.set_error(message)
            self._add_bubble(bubble)
        self._streaming_bubble = None
        self._typing = None
        QTimer.singleShot(20, self._scroll_bottom)

    def set_busy(self, busy: bool) -> None:
        self.send_btn.setVisible(not busy)
        self.stop_btn.setVisible(busy)
        self.input.setReadOnly(busy)

    def set_model_status(self, ready: bool, model_name: str = "", device: str = "") -> None:
        if ready:
            self.status_dot.setStyleSheet(f"color:{theme.GREEN};")
            self.status_title.setText("Model hazır")
            self.status_sub.setText(f"{model_name}\n{device}")
            self.chip_model.setText(model_name[:28])
            self.chip_device.setText(device)
        else:
            self.status_dot.setStyleSheet(f"color:{theme.GOLD};")
            self.status_title.setText("Yükleniyor")
            self.status_sub.setText(model_name or "Model hazırlanıyor...")

    # --------------------------------------------------------------- giris
    def _on_send(self) -> None:
        text = self.input.toPlainText().strip()
        if not text:
            return
        self.input.clear()
        self._autosize()
        self.send_message.emit(text)

    def _on_retry(self) -> None:
        """Son kullanici mesajini yeniden gonder."""
        if self.current_chat is None:
            return
        for msg in reversed(self.current_chat.messages):
            if msg.role == "user":
                self.send_message.emit(msg.content)
                return

    def focus_input(self) -> None:
        self.input.setFocus()
