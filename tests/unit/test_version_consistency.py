"""ADR-0036（P15 核對 中-1）：版本號寫在 pyproject 與 __version__ 兩處，必須一致。
安裝檔檔名、程式顯示與更新比較都用 __version__；發布標籤由 CI 對照兩者。"""

import tomllib
from pathlib import Path

from lumicat import __version__

ROOT = Path(__file__).resolve().parents[2]


def test_pyproject_and_package_version_match():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["version"] == __version__
