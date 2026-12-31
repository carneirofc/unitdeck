"""The Blob controls style, shipped in qml/Blob, on top of KDE's own style and colours."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtGui import QFont, QFontInfo
from PySide6.QtQml import QQmlEngine
from PySide6.QtQuickControls2 import QQuickStyle

QML_DIR = Path(__file__).resolve().parents[1] / "qml"
STYLE = "Blob"
COLOUR_PLUGIN = "org.kde.desktop"


def choose() -> None:
    if not os.environ.get("QT_QUICK_CONTROLS_STYLE"):
        QQuickStyle.setStyle(STYLE)


def display_font() -> str:
    """The serif family behind the generic name: under Plasma's platform theme QML shows "serif"
    in the user's sans-serif font."""
    return QFontInfo(QFont("serif")).family()


def dress(engine: QQmlEngine) -> None:
    """Kirigami picks its colour plugin by the style's name, and none is called Blob."""
    engine.addImportPath(str(QML_DIR))
    if QQuickStyle.name() == STYLE:
        engine.setProperty("_kirigamiTheme", COLOUR_PLUGIN)
