"""實機回報（2026-12-01，Windows 深色模式）：檔案選單「開啟…」「另存新檔…」與工具列文字消失。
系統深色模式下 Qt 改用深色調色盤（白字），而本程式的 QSS 把背景設成白色 → 白字白底。
LUMICAT 固定用淺色主題：調色盤與 QSS 都明確指定前景色。"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPalette
from PySide6.QtWidgets import QApplication, QMenu

from lumicat.ui import theme


def dark_palette() -> QPalette:
    palette = QPalette()
    for role in (QPalette.ColorRole.Window, QPalette.ColorRole.Base, QPalette.ColorRole.Button):
        palette.setColor(role, QColor("#202020"))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
                 QPalette.ColorRole.ButtonText):  # fmt: skip
        palette.setColor(role, QColor("#FFFFFF"))
    return palette


def dark_pixels(image: QImage) -> int:
    count = 0
    for y in range(0, image.height(), 2):
        for x in range(0, image.width(), 2):
            if QColor(image.pixel(x, y)).lightness() < 110:
                count += 1
    return count


def test_menu_text_visible_when_system_is_dark(qtbot):
    app = QApplication.instance()
    original = app.palette()
    try:
        app.setPalette(dark_palette())  # 模擬 Windows 深色模式
        theme.apply(app)
        menu = QMenu()
        qtbot.addWidget(menu)
        menu.addAction(theme.icon("open"), "開啟…")
        menu.addAction(theme.icon("save"), "另存新檔…")
        menu.addAction("開新視窗")
        menu.adjustSize()
        image = menu.grab().toImage()
        for action in menu.actions():
            rect = menu.actionGeometry(action).adjusted(40, 2, -4, -2)  # 圖示右邊的文字區
            assert dark_pixels(image.copy(rect)) > 5, action.text()
        for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text,
                     QPalette.ColorRole.ButtonText):  # fmt: skip
            assert app.palette().color(role).lightness() < 100
        assert app.styleHints().colorScheme() != Qt.ColorScheme.Dark
    finally:
        app.setPalette(original)
        theme.apply(app)


def test_disabled_text_is_grey():
    """獨立核對（P14）：QSS 的 QWidget 前景色不得蓋過停用狀態的灰色。"""
    sheet = theme.stylesheet()
    assert f"QWidget:disabled {{ color: {theme.TOKENS['disabled']}; }}" in sheet
    palette = theme.light_palette()
    grey = palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text)
    assert grey.name().upper() == theme.TOKENS["disabled"]
