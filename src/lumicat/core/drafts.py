"""復原草稿（主行程；spec P3、ADR-0020 §5）。

草稿是開啟中文件的 command log（含新文字，屬敏感內容），存在使用者本機資料目錄，
不放在文件旁。不自動開啟：只列出，由使用者選擇後才復原。保留 7 天，逾期即刪。
圖片替換的新圖另存為 `<draft_id>-<SHA-256>.img`（ADR-0022），與草稿一起刪除。
檔案系統錯誤一律轉成不含路徑的 SAVE_FAILED（CLAUDE.md；P3 獨立核對 V6）。
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import secrets
import sys
import time
from pathlib import Path

from lumicat.core.protocol import ProtocolError

RETENTION_S = 7 * 24 * 3600
_NAME = re.compile(r"^[0-9a-f]{16}\.json$")
_ASSET = re.compile(r"^(?P<draft>[0-9a-f]{16})-(?P<sha>[0-9a-f]{64})\.img$")
_LOCK = re.compile(r"^(?P<draft>[0-9a-f]{16})\.lock$")


def _try_lock(fd: int) -> bool:
    """非阻塞取得整個檔案的排他鎖（行程結束時由作業系統釋放）。"""
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _unlock(fd: int) -> None:
    try:
        if os.name == "nt":
            import msvcrt

            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    except OSError:
        pass
    finally:
        os.close(fd)


_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def default_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return _migrate(base) / "drafts"


def _migrate(base: Path) -> Path:
    """改名（ADR-0034）：舊的 PEditor 資料夾（草稿、暫存紀錄）在新資料夾不存在時整個改名沿用；
    改名失敗（例如另一個舊版仍在執行）就繼續用舊資料夾，不遺失草稿。"""
    new, old = base / "LUMICAT", base / "PEditor"
    if not new.exists() and old.is_dir():
        try:
            old.rename(new)
        except OSError:
            # 同時開好幾個視窗時，可能剛被另一個行程改好名（獨立核對 P13）；改不成才繼續用舊的
            return new if new.is_dir() else old
    return new


class DraftStore:
    def __init__(self, folder: str | os.PathLike | None = None, now=time.time) -> None:
        self.folder = Path(folder) if folder is not None else default_dir()
        self._now = now
        self._held: dict[str, int] = {}  # 本行程持有的草稿鎖（ADR-0030：多個視窗同時執行）
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ProtocolError("SAVE_FAILED", "無法使用復原草稿區") from exc
        self.purge()

    def new_id(self) -> str:
        return secrets.token_hex(8)

    # --- 多視窗（ADR-0030）：開啟中的文件持有草稿鎖；其他視窗不列出、不刪除 ----------
    def claim(self, draft_id: str) -> bool:
        """開啟文件時取得草稿鎖；當機或強制結束時由作業系統釋放，下次啟動即可復原。"""
        if draft_id in self._held:
            return True
        if not _NAME.match(f"{draft_id}.json"):
            return False
        try:
            fd = os.open(self._lock_file(draft_id), os.O_RDWR | os.O_CREAT, 0o600)
        except OSError:
            return False
        if not _try_lock(fd):
            os.close(fd)
            return False
        self._held[draft_id] = fd
        return True

    def release(self, draft_id: str) -> None:
        fd = self._held.pop(draft_id, None)
        if fd is None:
            return
        _unlock(fd)
        try:
            self._lock_file(draft_id).unlink(missing_ok=True)
        except OSError:
            pass  # 另一個行程正好在檢查：留給 purge

    def release_all(self) -> None:
        for draft_id in list(self._held):
            fd = self._held.pop(draft_id)
            _unlock(fd)

    def in_use(self, draft_id: str) -> bool:
        """另一個執行中的 LUMICAT 正開著這份草稿的文件（本行程持有的不算）。"""
        if draft_id in self._held:
            return False
        path = self._lock_file(draft_id)
        try:
            fd = os.open(path, os.O_RDWR)
        except FileNotFoundError:
            return False
        except OSError:
            return True  # 無法判斷時保守視為使用中，不刪
        locked = not _try_lock(fd)
        if locked:
            os.close(fd)
        else:
            _unlock(fd)
        return locked

    def save(self, draft_id: str, path: str, sha256: str, log: list[dict], position: int,
             assets: dict[str, bytes] | None = None) -> None:  # fmt: skip
        """以暫存檔＋原子取代寫入；POSIX 權限 0600。

        assets：log 用到的新圖；先寫圖片，草稿才指向它。
        """
        assets = assets or {}
        for asset_id, blob in assets.items():
            asset_file = self._asset_file(draft_id, asset_id)
            if not asset_file.exists():
                self._write_atomic(asset_file, blob)
        data = {"draft_id": draft_id, "path": path, "sha256": sha256, "log": log,
                "position": position, "saved_at": self._now()}  # fmt: skip
        self._write_atomic(self._file(draft_id), json.dumps(data, ensure_ascii=False).encode())
        for name in self._names():  # 不再用到的新圖
            match = _ASSET.match(name)
            if match and match["draft"] == draft_id and match["sha"] not in assets:
                try:
                    (self.folder / name).unlink(missing_ok=True)
                except OSError:
                    pass  # 7 天後由 purge 刪除

    def _write_atomic(self, target: Path, blob: bytes) -> None:
        temp = target.with_name(f".{target.name}.{secrets.token_hex(4)}.tmp")
        try:
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0),
                         0o600)  # fmt: skip
        except OSError as exc:
            raise ProtocolError("SAVE_FAILED", "無法寫入復原草稿") from exc
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(blob)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp, target)
        except BaseException as exc:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
            if isinstance(exc, OSError):
                raise ProtocolError("SAVE_FAILED", "無法寫入復原草稿") from exc
            raise

    def load(self, draft_id: str) -> dict | None:
        if not _NAME.match(f"{draft_id}.json"):
            return None
        try:
            data = json.loads(self._file(draft_id).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not _valid(data, draft_id) or self._expired(data):  # 損壞或逾期：刪除（P3 triage f001）
            self.discard(draft_id)
            return None
        assets = {}
        for entry in data["log"]:
            if entry.get("op") == "image":
                asset_id = entry["params"]["asset_id"]
                try:
                    blob = self._asset_file(draft_id, asset_id).read_bytes()
                except OSError:
                    blob = b""
                if hashlib.sha256(blob).hexdigest() != asset_id:  # 新圖遺失或損壞：草稿無法重播
                    self.discard(draft_id)
                    return None
                assets[asset_id] = blob
        data["assets"] = assets
        return data

    def list(self) -> list[dict]:
        """未逾期的草稿摘要（不含 command log 內容）；逾期或損壞的草稿一併刪除。"""
        self.purge()
        out = []
        for name in sorted(self._names()):
            if not _NAME.match(name):
                continue
            if self.in_use(name[:-5]):
                continue  # 另一個視窗正在編輯，不提供復原
            data = self.load(name[:-5])
            if data is None:
                continue
            out.append({"draft_id": data["draft_id"], "path": data["path"],
                        "sha256": data["sha256"], "operations": data["position"],
                        "saved_at": data["saved_at"]})  # fmt: skip
        return out

    def discard(self, draft_id: str) -> None:
        if self.in_use(draft_id):
            raise ProtocolError("SAVE_FAILED", "草稿正由另一個 LUMICAT 視窗使用")
        if _NAME.match(f"{draft_id}.json"):
            try:
                self._file(draft_id).unlink(missing_ok=True)
                for name in self._names():
                    match = _ASSET.match(name)
                    if match and match["draft"] == draft_id:
                        (self.folder / name).unlink(missing_ok=True)
                if draft_id not in self._held:  # 舊執行留下、已無人持有的鎖檔
                    self._lock_file(draft_id).unlink(missing_ok=True)
            except OSError as exc:
                raise ProtocolError("SAVE_FAILED", "無法刪除復原草稿") from exc

    def purge(self) -> None:
        for name in self._names():
            path = self.folder / name
            if name.endswith(".tmp") and name.startswith("."):
                self._remove_if_old(path)
            elif _ASSET.match(name):
                # 草稿已不存在的新圖（例如寫入中斷）；只刪舊檔，避免刪到另一個執行中程式剛寫的圖
                if not (self.folder / f"{_ASSET.match(name)['draft']}.json").exists():
                    self._remove_if_old(path)
            elif _LOCK.match(name):  # 沒有人持有、草稿也不在的鎖檔
                draft = _LOCK.match(name)["draft"]
                if not (self.folder / f"{draft}.json").exists() and not self.in_use(draft):
                    self._remove_if_old(path)
            elif _NAME.match(name):
                if self.in_use(name[:-5]):
                    continue
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    self._remove_if_old(path)
                    continue
                if not _valid(data, name[:-5]) or self._expired(data):
                    try:  # 連同新圖檔一起刪（P5 核對 N7）
                        self.discard(name[:-5])
                    except ProtocolError:
                        pass  # 下次列出或建立草稿區時再試

    def _names(self) -> list[str]:
        try:
            return os.listdir(self.folder)
        except OSError as exc:
            raise ProtocolError("SAVE_FAILED", "無法讀取復原草稿區") from exc

    def _expired(self, data: dict) -> bool:
        saved = data.get("saved_at")
        if not isinstance(saved, (int, float)) or not math.isfinite(saved):
            return True
        age = self._now() - saved
        return age > RETENTION_S or age < -60  # 未來時間（時鐘錯誤）視為無效，不得無限保留

    def _remove_if_old(self, path: Path) -> None:
        try:
            if self._now() - path.stat().st_mtime > RETENTION_S:
                path.unlink()
        except OSError:
            pass

    def _lock_file(self, draft_id: str) -> Path:
        return self.folder / f"{draft_id}.lock"

    def _file(self, draft_id: str) -> Path:
        return self.folder / f"{draft_id}.json"

    def _asset_file(self, draft_id: str, asset_id: str) -> Path:
        return self.folder / f"{draft_id}-{asset_id}.img"


def _valid(data, draft_id: str) -> bool:
    """草稿結構（P3 triage f001）：不符即視為損壞。"""
    if not isinstance(data, dict) or data.get("draft_id") != draft_id:
        return False
    log, position = data.get("log"), data.get("position")
    if not (isinstance(data.get("path"), str) and isinstance(data.get("sha256"), str)
            and _SHA256.match(data["sha256"]) and isinstance(log, list)
            and isinstance(position, int) and not isinstance(position, bool)
            and 0 <= position <= len(log)):  # fmt: skip
        return False
    return all(isinstance(e, dict) and isinstance(e.get("params"), dict)
               and isinstance(e.get("base_revision"), int)
               and not isinstance(e.get("base_revision"), bool) and e["base_revision"] >= 0
               and e.get("op", "text") in ("text", "image", "cell")
               and (e.get("op") != "image" or (isinstance(e["params"].get("asset_id"), str)
                                               and _SHA256.match(e["params"]["asset_id"])))
               for e in log)  # fmt: skip
