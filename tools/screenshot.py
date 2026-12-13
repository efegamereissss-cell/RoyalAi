"""Arayuz onizlemesi olusturur (gelistirici araci)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from royal_ai import theme
from royal_ai.chat_store import Message, new_chat
from royal_ai.main_window import MainWindow, make_icon

app = QApplication(sys.argv)
app.setStyleSheet(theme.STYLESHEET)
app.setWindowIcon(make_icon())
win = MainWindow()
win.resize(1300, 840)
win.show()

chat = new_chat()
chat.title = "Python'da liste sıralama"
chat.messages = [
    Message("user", "Merhaba! Python'da bir listeyi nasıl tersten sıralarım? Kısa bir örnek verir misin?"),
    Message(
        "assistant",
        "Merhaba! Bunun birkaç yolu var:\n\n"
        "**1. `sorted()` ile**\n\n"
        "```python\n"
        "sayilar = [3, 1, 4, 1, 5, 9]\n"
        "buyukten_kucuge = sorted(sayilar, reverse=True)\n"
        "print(buyukten_kucuge)  # [9, 5, 4, 3, 1, 1]\n"
        "```\n\n"
        "**2. Yerinde sıralama**\n\n"
        "```python\n"
        "sayilar.sort(reverse=True)\n"
        "```\n\n"
        "- `sorted()` yeni bir liste döndürür\n"
        "- `sort()` listeyi yerinde değiştirir",
    ),
]
win.chat_screen.show_chat(chat)
win.chat_screen.set_model_status(
    True, "Qwen3-4B-Instruct-2507", "GPU • NVIDIA GeForce RTX 3060"
)


def shot() -> None:
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "onizleme.png")
    win.grab().save(out)
    app.quit()


QTimer.singleShot(1500, shot)
sys.exit(app.exec())
