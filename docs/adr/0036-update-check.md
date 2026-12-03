# ADR-0036：檢查更新（產品第一個網路連線）

- 狀態：已接受（2026-12-03，工程師要求「開啟程式後如果有網路連線，就檢查是否有更新版本，提供更新機制和介面」；
  選擇：提示＋開瀏覽器下載、啟動自動檢查可關閉、GitHub Releases、不需系統管理員強制關閉）
- 日期：2026-12-03
- 決策者：工程師
- 修改：spec「產品執行不依賴網路」與 ADR-0024 的離線原則——編輯仍完全離線，新增唯一一個可關閉的連線

## 決策

1. **只查版本**：`GET https://api.github.com/repositories/1415124000/releases/latest`（以 repo 編號定址，repo 改名不影響）。
   只送 User-Agent「LUMICAT/版本」；不送文件、檔名或使用者資料。不跟隨轉址、單次讀取逾時 5 秒且整個查詢最多 15 秒、回應 ≤512 KB。系統代理伺服器設定照用。
   未登入查詢每個對外 IP 每小時 60 次；機關共用出口 IP 用完時 GitHub 回 403／429，手動檢查顯示「GitHub 暫時限制查詢次數，請稍後再試」，自動檢查安靜略過（CI 首跑 macOS 即遇到）。
2. **HTTPS 驗證**：以作業系統憑證庫驗證（新增相依 truststore 0.10.4，MIT）；macOS 的獨立 Python 沒有內建 CA，機關代理的根憑證也只在系統庫。
3. **回應處理**：只接受正式版（非 draft、非 prerelease）、`vX.Y.Z` 版本號、發布頁網址以 `https://github.com/TGHAPPLICATION/` 開頭；
   更新說明以純文字顯示、移除控制字元、截斷至 4,000 字。
4. **程式邊界**：網路模組只允許在 `src/lumicat/update.py`；它不匯入 PDF 處理、worker、核心或介面（`tests/security/test_offline_guard.py`）。查詢在背景執行緒，不佔用 worker。
5. **介面**：啟動 3 秒後自動檢查（預設開啟；「說明 → 啟動時自動檢查更新」可關閉，存在 `LUMICAT/settings.json`）；自動檢查失敗、已是最新或已略過的版本都不打擾。
   「說明 → 檢查更新…」手動檢查，一律顯示結果。新版對話框：版本、更新說明、「前往下載」（瀏覽器開啟發布頁）「略過此版本」「稍後再說」。
6. **不下載、不執行安裝檔**（工程師決定）：安裝檔未簽章，由使用者自行下載安裝；發布頁附 SHA256SUMS。
7. **發布流程**：推送 `vX.Y.Z` 標籤 → CI 建置兩平台安裝檔 → publish job 以 `gh release create` 發布（`contents: write` 只給該 job）；
   標籤須等於 `pyproject.toml` 的版本。發布步驟見 `docs/release/how-to-release.md`。

## 後果

- 「完全離線」改為「編輯完全離線；檢查更新可關閉」。P7 離線驗證（`scripts/p7_offline_check.ps1`）在斷網下執行，自動檢查會安靜失敗，不影響結果。
- 公務網路若擋 GitHub，自動檢查安靜失敗；手動檢查顯示「無法連線」。
- 目前沒有任何正式版，檢查會得到「目前沒有可下載的正式版」（手動）或不提示（自動），直到第一次發布。
- 測試：`tests/unit/test_update.py`、`tests/gui/test_update_ui.py`、`tests/security/test_offline_guard.py`、`tests/integration/test_update_live.py`（CI 設 `LUMICAT_LIVE_UPDATE=1` 實際連 GitHub）。

## 獨立核對後的補強（2026-12-03）

- 發布頁網址改為逐段核對：只接受 `https://github.com/TGHAPPLICATION/<repo>/releases/tag/<版本>`（repo 名稱不鎖，改名後仍有效）。
- 加整體時間上限（15 秒），伺服器慢慢送資料也不會讓檢查卡住。
- 設定檔存在但毀損或讀不到時，該次啟動不自動連網；關閉開關但設定寫不進去時，提示使用者而不宣稱已關閉。
- 自動檢查的新版通知不疊在其他對話框上（延後顯示）；檢查途中使用者關閉開關則不顯示。
- 發布只接受 `vX.Y.Z` 標籤，且 `pyproject.toml` 與 `__version__` 必須與標籤一致。
