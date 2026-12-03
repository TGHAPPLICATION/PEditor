"""離線原則的靜態護欄：產品原始碼不得匯入網路模組（P7 再以實機監測驗證）。

ADR-0036 起唯一例外是檢查更新的 `lumicat/update.py`（只連固定網址、可關閉），其內容另有限制。
"""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

FORBIDDEN = {
    "socket",
    "ssl",
    "http",
    "urllib",
    "ftplib",
    "smtplib",
    "requests",
    "httpx",
    "aiohttp",
    "truststore",  # ADR-0036：只給 update.py 驗證 HTTPS 用
    "PySide6.QtNetwork",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
}


def _imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            yield from (a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
            yield from (f"{node.module}.{a.name}" for a in node.names)


# ADR-0036：唯一可連網的模組（檢查更新）；其他產品程式仍不得匯入網路模組
NETWORK_ALLOWED = {Path("src/lumicat/update.py")}


def test_no_network_imports_in_product_code():
    violations = []
    for path in (ROOT / "src").rglob("*.py"):
        if path.relative_to(ROOT) in NETWORK_ALLOWED:
            continue
        for name in _imports(ast.parse(path.read_text(encoding="utf-8"))):
            if any(name == f or name.startswith(f + ".") for f in FORBIDDEN):
                violations.append(f"{path.relative_to(ROOT)}: {name}")
    assert not violations, violations


def test_update_module_only_contacts_fixed_github_api():
    """更新檢查模組只含一個連線網址（GitHub API、以 repo 編號定址）；
    不匯入 PDF 處理、worker 或 Qt。"""
    path = ROOT / "src" / "lumicat" / "update.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)]
    urls = {v for v in strings if isinstance(v, str) and v.startswith(("http://", "https://"))}
    fstrings = {ast.unparse(n) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr)}
    # 發布頁網址前綴（只用來核對）與 API 網址（f-string 的固定部分）
    assert urls == {"https://github.com/TGHAPPLICATION/", "https://api.github.com/repositories/"}
    assert {f for f in fstrings if "https://" in f} == {
        "f'https://api.github.com/repositories/{REPO_ID}/releases/latest'"
    }
    imported = set(_imports(tree))
    banned = ("pymupdf", "fitz", "pikepdf", "PySide6", "shiboken6")
    assert not any(name.startswith(banned) for name in imported)
    # 本專案只匯入版本號；不碰 worker、文件處理、匯出或介面（獨立核對 P15 低-6）
    own = {n for n in imported if n == "lumicat" or n.startswith("lumicat.")}
    assert own <= {"lumicat", "lumicat.__version__"}, own


def test_only_update_ui_opens_browser():
    """瀏覽器開網址（QDesktopServices）也是連外：只允許更新通知的「前往下載」（ADR-0036）。"""
    users = []
    for path in (ROOT / "src").rglob("*.py"):
        if "QDesktopServices" in path.read_text(encoding="utf-8"):
            users.append(path.relative_to(ROOT).as_posix())
    assert users == ["src/lumicat/ui/update_ui.py"]


def test_only_update_ui_uses_update_module():
    users = []
    for path in (ROOT / "src").rglob("*.py"):
        names = set(_imports(ast.parse(path.read_text(encoding="utf-8"))))
        if any(n == "lumicat.update" or n.startswith("lumicat.update.") for n in names):
            users.append(path.relative_to(ROOT).as_posix())
    assert sorted(users) == ["src/lumicat/ui/app.py", "src/lumicat/ui/update_ui.py"]
