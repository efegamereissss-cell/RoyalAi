"""Royal AI - karanlik tema renkleri ve stil sayfasi."""
from __future__ import annotations

# Palet
BG = "#0d0f14"
BG_DEEP = "#0a0b10"
SIDEBAR = "#12151c"
SIDEBAR_ALT = "#171b24"
SURFACE = "#161a22"
SURFACE_HI = "#1d222c"
BORDER = "#252b37"
BORDER_HI = "#323a49"
TEXT = "#e8ebf2"
TEXT_DIM = "#98a1b3"
TEXT_FAINT = "#6b7488"
ACCENT = "#7c6cff"       # royal mor
ACCENT_HI = "#9487ff"
ACCENT_DEEP = "#5b4cdb"
GOLD = "#e7c168"
USER_BUBBLE = "#241f3d"
ASSIST_BUBBLE = "#171b24"
GREEN = "#4cd39a"
RED = "#ff6b81"


STYLESHEET = f"""
* {{
    font-family: 'Segoe UI', 'Inter', sans-serif;
    color: {TEXT};
}}

QMainWindow, QWidget#Root {{
    background: {BG};
}}

/* ---------- Kenar cubugu ---------- */
QFrame#Sidebar {{
    background: {SIDEBAR};
    border-right: 1px solid {BORDER};
}}
QLabel#BrandTitle {{
    color: #ffffff;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.5px;
}}
QLabel#BrandSub {{
    color: {TEXT_FAINT};
    font-size: 11px;
}}
QLabel#SectionLabel {{
    color: {TEXT_FAINT};
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
    padding: 4px 6px;
}}

QPushButton#NewChat {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {ACCENT}, stop:1 {ACCENT_DEEP});
    color: #ffffff;
    border: none;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton#NewChat:hover {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {ACCENT_HI}, stop:1 {ACCENT});
}}

QListWidget#ChatList {{
    background: transparent;
    border: none;
    outline: none;
    padding: 2px;
}}
QListWidget#ChatList::item {{
    background: transparent;
    border-radius: 9px;
    padding: 9px 10px;
    margin: 2px 0;
    color: {TEXT_DIM};
}}
QListWidget#ChatList::item:hover {{
    background: {SURFACE};
    color: {TEXT};
}}
QListWidget#ChatList::item:selected {{
    background: {SURFACE_HI};
    color: #ffffff;
    border-left: 2px solid {ACCENT};
}}

QPushButton#GhostBtn {{
    background: transparent;
    border: 1px solid {BORDER};
    border-radius: 9px;
    padding: 7px 12px;
    color: {TEXT_DIM};
    font-size: 12px;
}}
QPushButton#GhostBtn:hover {{
    background: {SURFACE};
    color: {TEXT};
    border-color: {BORDER_HI};
}}

QFrame#StatusCard {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 12px;
}}
QLabel#StatusDot {{
    font-size: 14px;
}}
QLabel#StatusTitle {{
    color: {TEXT};
    font-size: 12px;
    font-weight: 600;
}}
QLabel#StatusSub {{
    color: {TEXT_FAINT};
    font-size: 10.5px;
}}

/* ---------- Ust bar ---------- */
QFrame#TopBar {{
    background: {BG};
    border-bottom: 1px solid {BORDER};
}}
QLabel#ChatTitle {{
    color: {TEXT};
    font-size: 14px;
    font-weight: 600;
}}
QLabel#Chip {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 9px;
    padding: 4px 10px;
    color: {TEXT_DIM};
    font-size: 11px;
}}

/* ---------- Mesaj alani ---------- */
QScrollArea#ChatScroll {{
    background: {BG};
    border: none;
}}
QWidget#ChatCanvas {{
    background: {BG};
}}

QLabel#MsgText {{
    color: {TEXT};
    font-size: 13.5px;
}}

QFrame#UserBubble {{
    background: {USER_BUBBLE};
    border: 1px solid #332b57;
    border-radius: 14px;
}}
QFrame#AssistBubble {{
    background: {ASSIST_BUBBLE};
    border: 1px solid {BORDER};
    border-radius: 14px;
}}
QLabel#RoleTag {{
    color: {TEXT_FAINT};
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 1px;
}}
QLabel#RoleTagUser {{
    color: {GOLD};
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 1px;
}}

/* ---------- Giris alani ---------- */
QFrame#Composer {{
    background: {SURFACE};
    border: 1px solid {BORDER_HI};
    border-radius: 16px;
}}
QFrame#Composer:focus-within {{
    border: 1px solid {ACCENT};
}}
QTextEdit#Input {{
    background: transparent;
    border: none;
    color: {TEXT};
    font-size: 13.5px;
    padding: 4px 2px;
    selection-background-color: {ACCENT_DEEP};
}}
QPushButton#SendBtn {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {ACCENT_HI}, stop:1 {ACCENT_DEEP});
    border: none;
    border-radius: 11px;
    color: #ffffff;
    font-size: 15px;
    font-weight: 700;
    min-width: 42px;
    min-height: 42px;
}}
QPushButton#SendBtn:hover {{ background: {ACCENT_HI}; }}
QPushButton#SendBtn:disabled {{ background: {BORDER_HI}; color: {TEXT_FAINT}; }}
QPushButton#StopBtn {{
    background: {SURFACE_HI};
    border: 1px solid {BORDER_HI};
    border-radius: 11px;
    color: {RED};
    font-size: 13px;
    font-weight: 600;
    min-width: 42px;
    min-height: 42px;
}}
QPushButton#StopBtn:hover {{ border-color: {RED}; }}

QLabel#Hint {{
    color: {TEXT_FAINT};
    font-size: 10.5px;
}}

/* ---------- Genel ---------- */
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 4px 2px 4px 0;
}}
QScrollBar::handle:vertical {{
    background: #2b3140;
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: #3b4356; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ height: 9px; background: transparent; }}
QScrollBar::handle:horizontal {{ background: #2b3140; border-radius: 4px; }}

QProgressBar {{
    background: {SURFACE_HI};
    border: none;
    border-radius: 6px;
    height: 10px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    border-radius: 6px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {ACCENT}, stop:0.6 {ACCENT_HI}, stop:1 {GOLD});
}}

QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 6px 10px;
    color: {TEXT};
    font-size: 12.5px;
}}
QComboBox:hover, QLineEdit:hover {{ border-color: {BORDER_HI}; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: {SURFACE};
    border: 1px solid {BORDER_HI};
    border-radius: 8px;
    selection-background-color: {ACCENT_DEEP};
    color: {TEXT};
    padding: 4px;
}}

QPushButton#Primary {{
    background: {ACCENT};
    border: none;
    border-radius: 10px;
    padding: 11px 18px;
    color: #ffffff;
    font-weight: 600;
    font-size: 13px;
}}
QPushButton#Primary:hover {{ background: {ACCENT_HI}; }}
QPushButton#Primary:disabled {{ background: {BORDER_HI}; color: {TEXT_FAINT}; }}

QCheckBox {{ color: {TEXT_DIM}; font-size: 12.5px; spacing: 8px; }}
QCheckBox::indicator {{
    width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid {BORDER_HI}; background: {SURFACE};
}}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}

QSlider::groove:horizontal {{
    height: 4px; background: {BORDER_HI}; border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {ACCENT_HI}; width: 14px; margin: -6px 0; border-radius: 7px;
}}

QDialog, QMessageBox {{ background: {SURFACE}; }}
QLabel {{ background: transparent; }}
QToolTip {{
    background: {SURFACE_HI};
    color: {TEXT};
    border: 1px solid {BORDER_HI};
    border-radius: 6px;
    padding: 5px 8px;
}}
QSplitter::handle {{ background: transparent; width: 0px; }}
"""
