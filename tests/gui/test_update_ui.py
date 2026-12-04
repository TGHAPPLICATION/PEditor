"""ADR-0036：檢查更新的介面（以假的 fetch，不實際連網）。"""

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QLabel

from lumicat import __version__
from lumicat.core import settings as user_settings
from lumicat.ui.update_ui import UpdateDialog
from lumicat.update import Release, UpdateError

NEW = Release(tag="v9.0.0", version=(9, 0, 0), notes="新功能",
              url="https://github.com/TGHAPPLICATION/LUMICAT/releases/tag/v9.0.0")  # fmt: skip


def prepared(qtbot, make_window, tmp_path, result, choice="later", auto=True):
    window = make_window()
    path = tmp_path / "settings.json"
    window.apply_settings(path, user_settings.Settings(auto_update_check=auto))

    def fetch():
        if isinstance(result, Exception):
            raise result
        return result

    window.update_checker._fetch = fetch
    shown, messages = [], []

    def exec_dialog(dialog):
        shown.append(dialog)
        if isinstance(dialog, UpdateDialog):
            dialog._done(choice)

    window._exec_dialog = exec_dialog
    window._message = lambda title, text: messages.append(text)
    return window, path, shown, messages


def wait_checked(qtbot, window):
    qtbot.waitUntil(lambda: not window.update_checker.running, timeout=5000)


def test_auto_check_shows_dialog_and_skip_is_saved(qtbot, make_window, tmp_path):
    window, path, shown, _ = prepared(qtbot, make_window, tmp_path, NEW, choice="skip")
    window.check_updates_auto()
    wait_checked(qtbot, window)
    assert len(shown) == 1 and shown[0].release == NEW
    assert user_settings.load(path).skipped_version == "v9.0.0"
    shown.clear()
    window.check_updates_auto()  # 略過的版本不再自動提示
    wait_checked(qtbot, window)
    assert shown == []
    window.check_updates()  # 手動檢查仍顯示
    wait_checked(qtbot, window)
    assert len(shown) == 1


def test_auto_check_disabled_does_not_connect(qtbot, make_window, tmp_path):
    window, _, shown, _ = prepared(qtbot, make_window, tmp_path, NEW, auto=False)
    called = []
    window.update_checker._fetch = lambda: called.append(1) or NEW
    window.check_updates_auto()
    qtbot.wait(100)
    assert called == [] and shown == []
    assert not window.actions["auto_update"].isChecked()


def test_auto_check_silent_on_error_or_latest(qtbot, make_window, tmp_path):
    for result in (UpdateError("無法連線到 GitHub"),
                   Release("v0.0.0", (0, 0, 0), "", NEW.url)):  # fmt: skip
        window, _, shown, messages = prepared(qtbot, make_window, tmp_path, result)
        window.check_updates_auto()
        wait_checked(qtbot, window)
        assert shown == [] and messages == []


def test_manual_check_reports_latest_and_error(qtbot, make_window, tmp_path):
    current = Release(f"v{__version__}", tuple(int(p) for p in __version__.split(".")), "", NEW.url)
    window, _, _, messages = prepared(qtbot, make_window, tmp_path, current)
    window.check_updates()
    wait_checked(qtbot, window)
    assert messages == [f"目前已是最新版本（v{__version__}）。"]
    window, _, _, messages = prepared(
        qtbot, make_window, tmp_path, UpdateError("無法連線到 GitHub")
    )
    window.check_updates()
    wait_checked(qtbot, window)
    assert messages == ["無法檢查更新：無法連線到 GitHub"]


def test_toggle_auto_check_saved(qtbot, make_window, tmp_path):
    window, path, _, _ = prepared(qtbot, make_window, tmp_path, NEW)
    window.actions["auto_update"].trigger()
    assert user_settings.load(path).auto_update_check is False
    assert "不再自動連網" in window.statusBar().currentMessage()
    window.actions["auto_update"].trigger()
    assert user_settings.load(path).auto_update_check is True


def test_help_menu_items(make_window):
    window = make_window()
    help_menu = next(a.menu() for a in window.menuBar().actions() if a.text() == "說明")
    texts = [a.text() for a in help_menu.actions() if not a.isSeparator()]
    assert texts == ["檢查更新…", "啟動時自動檢查更新", "關於 LUMICAT"]
    assert window.actions["auto_update"].isCheckable()


def test_dialog_download_opens_release_page_only(qtbot):
    opened = []
    dialog = UpdateDialog(NEW, open_url=lambda url: opened.append(url) or True)
    qtbot.addWidget(dialog)
    labels = [label.text() for label in dialog.findChildren(QLabel)]
    assert f"LUMICAT v9.0.0 已發布（目前 v{__version__}）" in labels
    assert dialog.notes.toPlainText() == "新功能" and dialog.notes.isReadOnly()
    dialog.download_button.click()
    assert opened == [QUrl(NEW.url)] and dialog.choice == "download"


def test_toggle_reports_save_failure(qtbot, make_window, tmp_path, monkeypatch):  # P15 核對 低-3
    window, _, _, messages = prepared(qtbot, make_window, tmp_path, NEW)
    monkeypatch.setattr(user_settings, "save", lambda path, settings: False)
    window.toggle_auto_update(False)
    assert messages and "無法儲存設定" in messages[0]
    assert "不再自動連網" not in window.statusBar().currentMessage()


def test_auto_result_ignored_after_user_turns_it_off(qtbot, make_window, tmp_path):  # 低-4
    window, _, shown, _ = prepared(qtbot, make_window, tmp_path, NEW)
    window.settings.auto_update_check = False  # 檢查途中關閉
    window._update_checked(NEW)
    assert shown == []


def test_auto_dialog_waits_for_open_modal_dialog(qtbot, make_window, tmp_path, monkeypatch):
    """啟動時復原草稿的詢問還開著：新版通知延後，不疊在上面（P15 核對 低-4）。"""
    from lumicat.ui import app as app_module

    window, _, shown, _ = prepared(qtbot, make_window, tmp_path, NEW)
    monkeypatch.setattr(app_module, "UPDATE_RETRY_MS", 10)
    modal = [object()]
    monkeypatch.setattr(app_module.QApplication, "activeModalWidget", lambda: modal[0])
    window._update_checked(NEW)
    qtbot.wait(50)
    assert shown == []
    modal[0] = None
    qtbot.waitUntil(lambda: len(shown) == 1, timeout=2000)
