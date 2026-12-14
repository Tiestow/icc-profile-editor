from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication


def theme(window, mode):
    dark = mode == "Dark" or (
        mode == "System"
        and QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    )
    bg, side, panel, hover, selected, border, edge, text, accent, solid, warn = (
        (
            "#16181D",
            "#1B1E24",
            "#1F2229",
            "#2A2E38",
            "#303B55",
            "#353944",
            "#9099AA",
            "#E7E9EF",
            "#A0B4F5",
            "#536BC9",
            "#E5B567",
        )
        if dark
        else (
            "#F5F6F8",
            "#EEF0F3",
            "#FFFFFF",
            "#E4E7ED",
            "#E0E7FA",
            "#D5D9E1",
            "#626C7D",
            "#20242D",
            "#4258B5",
            "#4258B5",
            "#805500",
        )
    )
    check = Path(__file__).with_name("check.svg").as_posix()
    window.setStyleSheet(f"""
    QWidget {{color:{text}; background:{panel};selection-background-color:{selected};selection-color:{text}}}
    QMainWindow,QMenuBar,QMenuBar::item,QStatusBar,QToolBar,QTabBar {{background:{bg}}}
    #sidebar,#sidebar QLabel,#sidebar QCheckBox,#sidebar QListWidget {{background:{side}}}
    #heading {{font-weight:600; padding:4px 0}}
    #warning {{color:{warn}}}
    QPushButton,QLineEdit,QDoubleSpinBox,QComboBox {{border:1px solid {edge};border-radius:4px;padding:2px 6px;min-height:24px}}
    QPushButton:hover,QToolButton:hover,QMenuBar::item:selected,QMenu::item:selected {{background:{hover}}}
    QPushButton:pressed,QListWidget::item:selected,QToolButton:checked {{background:{selected}}}
    QListWidget::item {{min-height:30px}}
    QToolButton {{min-height:28px;padding:0 6px; border:1px solid transparent}}
    QToolBar,QListWidget,QPlainTextEdit,QTabWidget::pane,QMenu {{border:1px solid {border}}}
    QTabBar::tab {{height:30px;padding:0 10px;border-bottom:2px solid transparent}}
    QTabBar::tab:selected {{color:{accent};border-bottom:2px solid {accent};background:{panel}}}
    QSplitter::handle {{background:{border};width:1px}}
    QSlider::groove:horizontal {{height:4px;background:{edge}}}
    QSlider::sub-page:horizontal {{background:{accent}}}
    QSlider::handle:horizontal {{width:14px;margin:-5px 0;background:{accent};border-radius:6px}}
    QCheckBox {{min-height:24px}}
    QCheckBox::indicator:unchecked {{width:13px;height:13px;border:1px solid {edge};border-radius:2px}}
    QCheckBox::indicator:checked {{width:15px;height:15px;background:{solid};image:url("{check}");border-radius:2px}}
    QAbstractSpinBox {{min-height:26px}}
    #primary:enabled {{background:{solid};color:white}}
    #primary:hover {{background:#394DA2;color:white}}
    QStatusBar {{padding:0 6px}}
    QWidget:disabled {{color:{edge}}}
    QWidget:focus {{outline:2px solid {accent};outline-offset:-2px}}
    QLineEdit:focus,QPushButton:focus,QDoubleSpinBox:focus,QComboBox:focus,QToolButton:focus {{border:2px solid {accent}}}
    QLineEdit[duplicate="false"]:focus {{padding:1px 5px}}
    QLineEdit[duplicate="true"],QLineEdit[duplicate="true"]:focus {{border:2px solid {warn};padding:1px 5px}}
    """)
