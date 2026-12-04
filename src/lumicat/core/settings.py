"""使用者設定（ADR-0036）：本機資料夾的 settings.json。目前只有更新檢查相關兩項。

沒有檔案時用預設值；檔案在卻讀不了或毀損時，寧可不自動連網。寫入先寫暫存再換上。
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Settings:
    auto_update_check: bool = True  # 啟動時自動檢查更新（工程師 2026-12-03：預設開啟、可關閉）
    skipped_version: str | None = None  # 「略過此版本」


def load(path: Path) -> Settings:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return Settings()
    except (OSError, ValueError):
        return Settings(auto_update_check=False)  # 檔案在但讀不了：不自動連網（獨立核對 P15 低-3）
    if not isinstance(data, dict):
        return Settings(auto_update_check=False)
    settings = Settings()
    if isinstance(data.get("auto_update_check"), bool):
        settings.auto_update_check = data["auto_update_check"]
    if isinstance(data.get("skipped_version"), str) and len(data["skipped_version"]) <= 32:
        settings.skipped_version = data["skipped_version"]
    return settings


def save(path: Path, settings: Settings) -> bool:
    temp = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp.write_text(json.dumps(asdict(settings), ensure_ascii=False), encoding="utf-8")
        os.replace(temp, path)
    except OSError:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass
        return False
    return True
