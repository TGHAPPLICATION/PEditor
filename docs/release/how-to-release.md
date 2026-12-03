# 發布正式版（ADR-0036）

程式的「檢查更新」只讀取 GitHub Releases 的**最新正式版**。發布步驟：

1. 決定版本號（例如 `0.1.0`），同時修改兩處：`pyproject.toml` 的 `version` 與 `src/lumicat/__init__.py` 的 `__version__`。
2. 照一般流程開分支、PR、合併到 main（CI 雙平台通過）。
3. 在 main 的該 commit 打標籤並推送：
   ```bash
   git tag v0.1.0
   git push origin v0.1.0
   ```
4. CI 會建置兩平台安裝檔、跑自我檢查，最後的 `publish release` job 建立 GitHub Release，上傳 `LUMICAT-*-setup.exe`、`LUMICAT-*.dmg` 與 `SHA256SUMS.txt`，
   更新說明由 GitHub 依合併的 PR 自動產生（發布後可在 GitHub 網頁編輯）。標籤不是 `vX.Y.Z`、或與 `pyproject.toml`、`__version__` 任一處不一致時，publish 會失敗（`tests/unit/test_version_consistency.py` 也會在 PR 階段擋下兩處不一致）。
5. 已安裝的 LUMICAT 下次啟動（有網路且未關閉自動檢查）就會提示新版。

注意：
- 標籤只能用 `vX.Y.Z`；預先發布版（prerelease）不會被檢查更新讀到。
- 安裝檔未簽章：請在發布說明提醒使用者核對 SHA256SUMS。
