"""「工具 → 文字擷取…」對話框（ADR-0033）：
輸入頁碼，把這些頁的文字合併顯示，可選取、搜尋、複製、另存 .txt。

文字由主視窗經 DocumentService 向 worker 取得（目前工作文件，含未另存的修改）；本檔不開啟 PDF。
畫面與錯誤訊息只顯示檔名，不顯示完整路徑；文件文字不寫入日誌。
"""

from __future__ import annotations

import os
from collections.abc import Callable

from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from lumicat.core import pages
from lumicat.core.limits import MAX_EXTRACT_TOTAL_CHARS
from lumicat.ui.screen import FittedDialog, fit_size

NO_TEXT = "（此頁沒有可擷取的文字，可能是掃描圖片）"
OCR_NOTE = "（以下為 OCR 辨識結果，可能有錯字，請核對）"
OCR_EMPTY = "（OCR 辨識不到文字）"
LIMITED = "（此頁內容超過處理上限，未擷取）"


def page_header(page_number: int) -> str:
    return f"—— 第 {page_number} 頁 ——"


def combine(results: list[tuple[int, dict]], headers: bool = True) -> str:
    """(頁索引, extract_text 結果) → 合併文字；每頁前加「第 N 頁」標題。
    headers=False（「移除頁碼」）：不加標題，也不放無文字頁的說明，只留文件文字，頁與頁之間空一行。"""
    parts = []
    for index, result in results:
        if not headers:
            if result["text"] and not result["limited"]:
                parts.append(result["text"])
            continue
        if result.get("ocr"):  # 作業系統 OCR 的結果另加註記（ADR-0035）
            body = f"{OCR_NOTE}\n{result['text']}" if result["text"] else OCR_EMPTY
        else:
            body = LIMITED if result["limited"] else (result["text"] or NO_TEXT)
        parts.append(f"{page_header(index + 1)}\n{body}")
    return "\n\n".join(parts)


class TextExtractDialog(FittedDialog):
    """extract(頁索引) → extract_text 結果（失敗時丟出 ValueError，訊息可直接顯示）；
    ask_save() → .txt 路徑或 None；
    ocr(頁索引) → ocr_page 結果（None＝此平台不提供 OCR，ADR-0035）。"""

    def __init__(
        self,
        page_count: int,
        current_page: int,
        extract: Callable[[int], dict],
        ask_save: Callable[[], str | None],
        parent: QWidget | None = None,
        ocr: Callable[[int], dict] | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("文字擷取")
        fit_size(self, 680, 600)  # 小螢幕或高 DPI 時縮小，按鈕不超出畫面
        self.page_count, self._extract, self._ask_save = page_count, extract, ask_save
        self._ocr = ocr

        self.range = QLineEdit(str(current_page + 1))
        self.range.setPlaceholderText("例如 1-3,5")
        # 欄位已預填目前頁、看不到 placeholder：另以說明文字提示可自行輸入（工程師 2026-11-24）
        self.hint = QLabel(f"可自行輸入頁碼，例如「1-3,5」；整份請輸入「1-{page_count}」。"
                           "輸入後按 Enter 或「擷取」。")  # fmt: skip
        self.hint.setObjectName("caption")
        self.hint.setWordWrap(True)
        self.range.setToolTip(self.hint.text())
        self.extract_button = QPushButton("擷取")
        self.extract_button.setObjectName("primary")
        top = QHBoxLayout()
        caption = QLabel(f"頁碼（共 {page_count} 頁）")
        top.addWidget(caption)
        top.addWidget(self.range, 1)
        top.addWidget(self.extract_button)
        # 沒有文字的頁才出現；按下才辨識（每頁可能要幾秒，工程師 2026-11-25 選手動）
        self.ocr_button = QPushButton("辨識圖片文字")
        self.ocr_button.setToolTip("用作業系統內建的文字辨識（OCR）辨識沒有文字的頁")
        self.ocr_button.setVisible(False)
        top.addWidget(self.ocr_button)

        self.search = QLineEdit()
        self.search.setPlaceholderText("在擷取結果中搜尋")
        self.find_button = QPushButton("找下一個")
        search_row = QHBoxLayout()
        search_row.addWidget(self.search, 1)
        search_row.addWidget(self.find_button)

        self.text = QPlainTextEdit()
        self.text.setObjectName("extracted_text")
        self.text.setReadOnly(True)  # 可選取、可 Ctrl+C，不能改
        self.info = QLabel("")
        self.info.setObjectName("caption")
        self.info.setWordWrap(True)

        self.results: list[tuple[int, dict]] = []
        # 「移除頁碼」（工程師 2026-11-24）：按下後拿掉「第 N 頁」標題，再按一次加回
        self.headers_button = QPushButton("移除頁碼")
        self.headers_button.setCheckable(True)
        self.copy_button = QPushButton("複製全部")
        self.save_button = QPushButton("另存文字檔…")
        self.close_button = QPushButton("關閉")
        buttons = QHBoxLayout()
        buttons.addWidget(self.info, 1)
        buttons.addWidget(self.headers_button)
        buttons.addWidget(self.copy_button)
        buttons.addWidget(self.save_button)
        buttons.addWidget(self.close_button)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.hint)
        layout.addLayout(search_row)
        layout.addWidget(self.text, 1)
        layout.addLayout(buttons)

        self.extract_button.clicked.connect(self.run)
        self.range.returnPressed.connect(self.run)
        self.find_button.clicked.connect(self.find_next)
        self.search.returnPressed.connect(self.find_next)
        self.headers_button.toggled.connect(self._show)
        self.ocr_button.clicked.connect(self.run_ocr)
        self.copy_button.clicked.connect(self.copy_all)
        self.save_button.clicked.connect(self.save_text)
        self.close_button.clicked.connect(self.accept)
        self._refresh()
        self.run()

    def _refresh(self) -> None:
        has_text = bool(self.text.toPlainText())
        for button in (self.copy_button, self.save_button, self.find_button):
            button.setEnabled(has_text)
        # 只要有擷取結果就能切換（移除頁碼後若只剩空白頁，仍要能加回，P12 獨立核對）
        self.headers_button.setEnabled(bool(self.results))
        self.ocr_button.setVisible(self._ocr is not None and bool(self._pending_ocr()))

    def _pending_ocr(self) -> list[int]:
        """還沒辨識過、沒有文字、也沒有超過處理上限的頁。"""
        return [n for n, (_i, r) in enumerate(self.results)
                if not r["text"] and not r["limited"] and not r.get("ocr")]  # fmt: skip

    def run_ocr(self) -> None:
        """依序辨識沒有文字的頁；任一頁失敗即停止並顯示原因（已辨識的頁保留）。"""
        if self._ocr is None:
            return
        done, results = 0, self.results
        # 辨識中停用擷取與辨識：processEvents 期間按下會換掉 results（獨立核對 P14）
        controls = (self.extract_button, self.ocr_button, self.range)
        for widget in controls:
            widget.setEnabled(False)
        try:
            for n in self._pending_ocr():
                index, _result = results[n]
                self.info.setText(f"辨識第 {index + 1} 頁中…")
                QGuiApplication.processEvents()
                try:
                    found = self._ocr(index)
                except ValueError as exc:
                    self._show()
                    self.info.setText(str(exc))
                    return
                results[n] = (index, {"text": found["text"], "limited": False, "ocr": True})
                done += 1
            self._show()
            self.info.setText(f"已用 OCR 辨識 {done} 頁；辨識結果可能有錯字，請核對")
        finally:
            for widget in controls:
                widget.setEnabled(True)
            self._refresh()
        self._refresh()

    def run(self) -> None:
        # 失敗時清空舊結果，避免把上一次的內容誤認為這次頁碼的結果（P12 獨立核對）
        try:
            chosen = pages.parse_ranges(self.range.text(), self.page_count)
        except pages.RangeError as exc:
            self._fail(str(exc))
            return
        results, total = [], 0
        try:
            for index in chosen:
                result = self._extract(index)
                total += len(result["text"])
                if total > MAX_EXTRACT_TOTAL_CHARS:
                    self._fail("擷取的文字太多，請縮小頁碼範圍")
                    return
                results.append((index, result))
        except ValueError as exc:
            self._fail(str(exc))
            return
        self.results = results
        self._show()
        empty = [str(i + 1) for i, r in results if not r["limited"] and not r["text"]]
        note = f"；第 {','.join(empty)} 頁沒有文字（可能是掃描圖片）" if empty else ""
        chars = sum(len(r["text"]) for _, r in results)
        self.info.setText(f"共 {len(results)} 頁、{chars} 字{note}")
        self._refresh()

    def _fail(self, message: str) -> None:
        self.results = []
        self.text.clear()
        self.info.setText(message)
        self._refresh()

    def _show(self, *_args) -> None:
        removed = self.headers_button.isChecked()
        self.headers_button.setText("加回頁碼" if removed else "移除頁碼")
        self.text.setPlainText(combine(self.results, headers=not removed))

    def find_next(self) -> None:
        needle = self.search.text()
        if not needle:
            return
        if not self.text.find(needle):  # 到底了從頭找
            cursor = self.text.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            self.text.setTextCursor(cursor)
            if not self.text.find(needle):
                self.info.setText(f"找不到「{needle}」")
                return
        self.text.setFocus()

    def copy_all(self) -> None:
        QGuiApplication.clipboard().setText(self.text.toPlainText())
        self.info.setText("已複製到剪貼簿")

    def save_text(self) -> None:
        path = self._ask_save()
        if not path:
            return
        if not path.lower().endswith(".txt"):  # 只寫 .txt，不會覆寫 PDF
            path += ".txt"
            if os.path.exists(path):  # 補上的檔名沒經過存檔對話框的覆寫確認
                self.info.setText(f"{os.path.basename(path)} 已存在，請換一個名稱")
                return
        temp = f"{path}.~lumicat.tmp"
        try:
            # UTF-8 含 BOM：舊版記事本與 Excel 也能正確辨識中文；換行依作業系統
            with open(temp, "w", encoding="utf-8-sig") as fh:
                fh.write(self.text.toPlainText())
            os.replace(temp, path)  # 寫完才換上，失敗不留半個檔
        except OSError:
            try:
                os.remove(temp)
            except OSError:
                pass
            self.info.setText("無法寫入文字檔")
            return
        self.info.setText(f"已另存 {os.path.basename(path)}")
