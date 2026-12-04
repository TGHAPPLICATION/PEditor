"""檢查更新的介面（ADR-0036）：背景執行緒查詢、新版通知對話框。

查詢在背景執行緒（不佔用處理 PDF 的 worker），結果以 Qt 訊號送回主執行緒。
「前往下載」以預設瀏覽器開啟本專案 GitHub 的發布頁；程式不下載、不執行安裝檔。
"""

from __future__ import annotations

import threading
from collections.abc import Callable

from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from lumicat import __version__
from lumicat.ui.screen import FittedDialog, fit_size
from lumicat.update import Release, UpdateError


class UpdateChecker(QObject):
    """在背景執行緒呼叫 fetch()；完成時發出 finished(Release | UpdateError)。同時只跑一個。"""

    finished = Signal(object)

    def __init__(self, fetch: Callable[[], Release], parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._fetch = fetch
        self.running = False

    def start(self) -> bool:
        if self.running:
            return False
        self.running = True
        threading.Thread(target=self._work, name="update-check", daemon=True).start()
        return True

    def _work(self) -> None:
        try:
            result: object = self._fetch()
        except UpdateError as exc:
            result = exc
        except Exception:  # noqa: BLE001 — 任何意外都不能讓程式中止；只回報無法檢查
            result = UpdateError("無法檢查更新")
        self.finished.emit(result)


class UpdateDialog(FittedDialog):
    """新版通知：版本、更新說明（純文字）、「前往下載」「略過此版本」「稍後再說」。
    choice：download／skip／later。"""

    def __init__(self, release: Release, open_url: Callable[[QUrl], bool] | None = None,
                 parent: QWidget | None = None) -> None:  # fmt: skip
        super().__init__(parent)
        self.setWindowTitle("有新版本")
        fit_size(self, 560, 460)
        self.release, self.choice = release, "later"
        self._open_url = open_url or QDesktopServices.openUrl
        title = QLabel(f"LUMICAT {release.tag} 已發布（目前 v{__version__}）")
        title.setObjectName("dialog_title")
        caption = QLabel("更新說明：")
        caption.setObjectName("caption")
        self.notes = QPlainTextEdit(release.notes or "（沒有說明）")
        self.notes.setReadOnly(True)  # 純文字顯示，不解析 HTML、不開連結
        hint = QLabel("按「前往下載」會用瀏覽器開啟 GitHub 的發布頁，下載安裝檔後執行安裝即可。")
        hint.setObjectName("caption")
        hint.setWordWrap(True)
        self.download_button = QPushButton("前往下載")
        self.download_button.setObjectName("primary")
        self.download_button.setDefault(True)
        self.skip_button = QPushButton("略過此版本")
        self.later_button = QPushButton("稍後再說")
        buttons = QHBoxLayout()
        buttons.addWidget(self.skip_button)
        buttons.addStretch(1)
        buttons.addWidget(self.later_button)
        buttons.addWidget(self.download_button)
        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(caption)
        layout.addWidget(self.notes, 1)
        layout.addWidget(hint)
        layout.addLayout(buttons)
        self.download_button.clicked.connect(self.download)
        self.skip_button.clicked.connect(lambda: self._done("skip"))
        self.later_button.clicked.connect(lambda: self._done("later"))

    def download(self) -> None:
        self._open_url(QUrl(self.release.url))
        self._done("download")

    def _done(self, choice: str) -> None:
        self.choice = choice
        self.accept()
