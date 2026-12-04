"""檢查更新（ADR-0036）：LUMICAT 唯一的網路連線。

- 只連 GitHub API 的固定網址（以 repo 編號定址，repo 改名後仍有效），
  只讀取最新正式版的版本號、說明與發布頁網址。
- 不送出任何文件、檔名或使用者資料；只帶 User-Agent「LUMICAT/版本」。
  不跟隨轉址、回應上限 512 KB、每次讀取逾時 5 秒且整個查詢最多 15 秒。
- 不下載、不執行安裝檔：介面只提供「前往下載」，以瀏覽器開啟 github.com 上本專案的發布頁
  （工程師 2026-12-03 決定）。
- 本模組不匯入任何處理 PDF 的程式；連線失敗時呼叫端安靜略過（自動檢查）或顯示原因（手動檢查）。
"""

from __future__ import annotations

import json
import re
import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urlsplit

from lumicat import __version__

REPO_ID = 1415124000  # TGHAPPLICATION/LUMICAT（原 PEditor）
LATEST_URL = f"https://api.github.com/repositories/{REPO_ID}/releases/latest"
RELEASE_PAGE_PREFIX = "https://github.com/TGHAPPLICATION/"
# 發布頁路徑：/TGHAPPLICATION/<repo>/releases/tag/vX.Y.Z（repo 名稱可能改，帳號固定）
_RELEASE_PATH = re.compile(
    r"/TGHAPPLICATION/[A-Za-z0-9_-][A-Za-z0-9_.-]*/releases/tag/v?\d{1,4}\.\d{1,4}\.\d{1,4}"
)
TIMEOUT_S = 5
TOTAL_S = 15
CHUNK = 16 * 1024
MAX_BYTES = 512 * 1024
MAX_NOTES = 4000
_VERSION = re.compile(r"v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


# GitHub 未登入查詢每個對外 IP 每小時 60 次；機關共用出口 IP 可能用完，回 403 或 429
RATE_LIMITED = "GitHub 暫時限制查詢次數，請稍後再試"
_HTTP_MESSAGES = {404: "目前沒有可下載的正式版", 403: RATE_LIMITED, 429: RATE_LIMITED}


class UpdateError(Exception):
    """檢查失敗；訊息可直接顯示（不含網址以外的細節）。"""


@dataclass(frozen=True)
class Release:
    tag: str
    version: tuple[int, int, int]
    notes: str
    url: str


def parse_version(text: str) -> tuple[int, int, int] | None:
    match = _VERSION.fullmatch(text.strip()) if isinstance(text, str) else None
    return tuple(int(part) for part in match.groups()) if match else None  # type: ignore[return-value]


def parse_release(payload: object) -> Release:
    """GitHub「最新正式版」的回應 → Release；格式不符或網址不在本專案的發布頁就拒絕。"""
    if not isinstance(payload, dict) or payload.get("draft") or payload.get("prerelease"):
        raise UpdateError("更新資訊格式不正確")
    tag, url, notes = payload.get("tag_name"), payload.get("html_url"), payload.get("body") or ""
    version = parse_version(tag) if isinstance(tag, str) else None
    if version is None or not isinstance(url, str) or not isinstance(notes, str):
        raise UpdateError("更新資訊格式不正確")
    if not _release_page(url):
        raise UpdateError("更新資訊的下載網址不正確")
    notes = _CONTROL.sub("", notes.replace("\r\n", "\n"))
    if len(notes) > MAX_NOTES:
        notes = notes[:MAX_NOTES] + "\n…（以下省略，請至下載頁查看）"
    return Release(tag=tag.strip(), version=version, notes=notes.strip(), url=url)


def _release_page(url: str) -> bool:
    """只接受 https://github.com/TGHAPPLICATION/<repo>/releases/tag/<版本>：主機、帳號、路徑逐段核對；
    不接受 ..、百分比編碼、反斜線、帳密、連接埠、查詢字串或控制字元（獨立核對 P15 低-1）。"""
    if not url.isascii() or not url.isprintable() or not url.startswith(RELEASE_PAGE_PREFIX):
        return False
    parts = urlsplit(url)
    return (
        parts.scheme == "https"
        and parts.netloc == "github.com"
        and not parts.query
        and not parts.fragment
        and ".." not in parts.path
        and _RELEASE_PATH.fullmatch(parts.path) is not None
    )


def is_newer(release: Release, current: str = __version__, skipped: str | None = None) -> bool:
    mine = parse_version(current)
    if mine is None or release.version <= mine:
        return False
    return skipped is None or parse_version(skipped) != release.version


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # 不跟隨轉址：只接受固定網址的直接回應
        return None


def _context() -> ssl.SSLContext:
    """以作業系統的憑證庫驗證（truststore，MIT）；macOS 的獨立 Python 沒有內建 CA 憑證，
    機關代理伺服器的根憑證也只在系統庫。主機名稱與憑證驗證照常啟用。"""
    import truststore

    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def _open(request: urllib.request.Request):
    opener = urllib.request.build_opener(
        _NoRedirect(), urllib.request.HTTPSHandler(context=_context())
    )
    return opener.open(request, timeout=TIMEOUT_S)


def _read(response, deadline: float, clock=time.monotonic) -> bytes:
    """分段讀取：總量上限 MAX_BYTES＋1、總時間上限 TOTAL_S。
    伺服器慢慢送也不會卡住（獨立核對 P15 低-2）。"""
    data = b""
    while len(data) <= MAX_BYTES:
        if clock() > deadline:
            raise UpdateError("連線逾時，請稍後再試")
        chunk = response.read(min(CHUNK, MAX_BYTES + 1 - len(data)))
        if not chunk:
            break
        data += chunk
    return data


def fetch_latest(opener=_open, clock=time.monotonic) -> Release:
    """向 GitHub 取最新正式版（在背景執行緒呼叫）。系統代理伺服器設定照用。"""
    request = urllib.request.Request(
        LATEST_URL,
        headers={"Accept": "application/vnd.github+json", "User-Agent": f"LUMICAT/{__version__}"},
    )
    try:
        with opener(request) as response:
            if getattr(response, "status", 200) != 200:
                raise UpdateError("無法取得更新資訊")
            data = _read(response, clock() + TOTAL_S, clock)
    except UpdateError:
        raise
    except urllib.error.HTTPError as exc:
        raise UpdateError(_HTTP_MESSAGES.get(exc.code, "無法取得更新資訊")) from None
    except (urllib.error.URLError, OSError, ValueError):
        raise UpdateError("無法連線到 GitHub，請確認網路或稍後再試") from None
    if len(data) > MAX_BYTES:
        raise UpdateError("更新資訊過大")
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise UpdateError("更新資訊格式不正確") from None
    return parse_release(payload)
