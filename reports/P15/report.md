# P15 關卡報告：檢查更新、關於說明、原地升級（ADR-0036）

> 依 spec §11 範本。CI 證據與實機證據分開記錄。

## 1. 階段／commit／日期

- 階段：P15（2026-12-03 追加）　分支：`p15-update-check`（從 main `76b45c5` 分出）　實作 commit：`857c504`～`b8fb8e0`；核對修正見 §11
- 日期：2026-12-03
- 撰寫：Claude Code；審查：工程師；獨立核對：見 §11

工程師決定（2026-12-03）：有新版時提示並以瀏覽器開啟下載頁（程式不下載、不安裝）；啟動自動檢查、可關閉；來源 GitHub Releases；不做管理者強制停用。
追加：「關於」加「簡易的 PDF 編輯工具」（只要這幾個字）；重新執行安裝檔應原地升級、自訂資料夾也不裝成兩套。

## 2. 環境

| 環境 | 版本 | 說明 |
| --- | --- | --- |
| 本工作環境 | Linux 容器、Python 3.13、鎖定相依 | 自動測試；Qt offscreen；更新檢查以假回應測試（不實際連網） |
| CI | GitHub Actions windows-latest、macos-15 | run 47063402182（`b8fb8e0`）test 與 release 雙平台 success；`LUMICAT_LIVE_UPDATE=1` 實際連 GitHub API |
| Windows 實機 | 工程師本機 | 清單 P15a～P15e PASS（2026-12-03 16:59～17:01 台北時間；工程師自填、無備註、無截圖）。安裝包推定為 `b8fb8e0`（P15e 在該版才加入清單） |
| macOS 實機 | — | NOT RUN（ADR-0003） |

## 3. 需求 → test ID → 結果

見 `docs/traceability.md` P15-01～P15-06。

| 需求 | test ID | 結果 |
| --- | --- | --- |
| P15-01 更新模組（固定網址、系統憑證庫、不轉址、單次與總時間上限、大小上限、只接受本帳號發布頁路徑、純文字說明、版本比較、查詢次數限制） | `tests/unit/test_update.py`、`tests/unit/test_version_consistency.py`、`tests/integration/test_update_live.py` | PASS（本機假回應；CI 雙平台實際連線，只證明 TLS 驗證與收到 GitHub 回應；尚無正式版，成功解析新版的路徑只有假回應測試）；實機 P15b PASS |
| P15-02 網路模組只在 `update.py` | `tests/security/test_offline_guard.py` | PASS（本機、CI） |
| P15-03 介面（啟動 3 秒後背景檢查、可關閉並保存、新版對話框、手動檢查訊息、自動檢查安靜失敗、不疊在其他對話框上） | `tests/gui/test_update_ui.py` | PASS（本機、CI）；`run()` 的 3 秒計時與設定載入接線沒有自動測試，只有實機 P15a；實機 P15a、P15c PASS |
| P15-04 發布流程（推 `vX.Y.Z` 標籤 → GitHub Release） | CI `publish` job | NOT RUN：尚未推送任何版本標籤；`publish` 在分支建置為 skipped |
| P15-05 關於說明 | `tests/gui/test_about.py` | PASS（本機、CI）；實機 P15d PASS |
| P15-06 原地升級 | `tests/unit/test_installer_upgrade.py`；`build_release.py` 檢查 `_internal` | PASS（本機、CI；Windows release 建置通過檢查並以 Inno Setup 編譯）；實機 P15e PASS（同版重裝） |

## 4. 執行命令、exit code、測試數

```
uv run ruff check . && uv run ruff format --check .   → exit 0
uv run pytest -q --deselect tests/integration/test_fixtures.py::test_generator_reproduces_committed_bytes
  → 804 passed, 6 skipped（@ 6966e1a）；核對修正後 811 passed, 6 skipped
```

略過的一項是既有的環境差異，CI 雙平台通過。這不是 Windows 實機證據。

## 5. 真修改證據

不適用（未改 PDF 處理）。

## 6. 資料完整性與資源／出站紀錄

- **出站（ADR-0036）**：唯一連線為 `GET https://api.github.com/repositories/1415124000/releases/latest`，只帶 Accept 與 `User-Agent: LUMICAT/<版本>`；
  不送文件、檔名或使用者資料。關閉「啟動時自動檢查更新」後，只有使用者按「檢查更新…」才連線。
- 相依只新增 `truststore` 0.10.4（MIT，無相依），既有版本不變；`exclude-newer` 未改。授權列入 `packaging/build_release.py` 的 `LICENSED`。
- 使用者設定 `settings.json` 存在既有的本機資料夾（`%LOCALAPPDATA%\LUMICAT`），只有兩個欄位；讀取失敗用預設值。
- 安裝程式升級時只刪 `{app}\_internal` 與 `{app}\licenses`，不刪整個安裝資料夾、不碰使用者資料。

## 7. 限制、阻擋、未測項目

- **P15-04 未驗證**：第一次推送版本標籤時才會實際建立 GitHub Release；在那之前，檢查更新一律顯示「目前沒有可下載的正式版」，新版通知對話框只有自動測試與截圖。
- **跨版本升級未實測**：P15e 是同一個安裝檔重裝；真正換版本的升級要等第一次正式發布。
- **GitHub 查詢次數**：未登入每個對外 IP 每小時 60 次。CI 首跑 macOS 即遇到 403；機關共用出口 IP、大量電腦時多數自動檢查可能被限制（安靜略過）。AD 派送的處理見 P16 規劃。
- 發布頁網址只接受 `https://github.com/TGHAPPLICATION/<repo>/releases/tag/<版本>`；repo 名稱不鎖（改名後網址會變），因此同帳號其他 repo 的發布頁也會被接受。
- CI 連網測試沒有記錄實際收到的是 404 還是 403／429（兩者都代表 TLS 驗證成功）。
- 核對修正（§11）在實機測試之後，只有自動測試與 CI 證據；`[InstallDelete]` 加了條件，P15e 實機未重測。
- 安裝檔未簽章；下載後應核對 SHA256SUMS（`install.md`）。
- macOS 實機 NOT RUN。
- repo 改名為 LUMICAT 仍待工程師手動操作；API 以 repo 編號定址，不受改名影響。

## 8. 安全審查

- THREAT_MODEL 新增 T19（偽造版本資訊、回應解析、資訊洩漏、代理攔截）。
- `/vuln-scan`、`/triage`：NOT RUN（不在 CLAUDE.md 的 P15 時點）；改由獨立子代理人核對（§11）。

## 9. 不確定性與人工確認項目

| # | 內容 | 處理 |
| --- | --- | --- |
| U1 | 實機安裝包版本依清單項目推定為 `b8fb8e0` | 工程師確認 |
| U2 | 本專案的離線原則加入第一個例外（檢查更新） | 已記入 ADR-0036，工程師 2026-12-03 決定 |
| U3 | 公務網路是否可連 `api.github.com` | P15b 實機 PASS（工程師本機）；其他機關網段未知 |
| U4 | `actions/download-artifact@37930b1…` 是否為 v7.0.0 | 實作時以 `git ls-remote` 核對；獨立核對者無權限重查，請工程師於 GitHub 確認 |

## 10. 關卡結果

- **PASS（Windows）**：自動化、CI 雙平台、Windows 實機 P15a～P15e 與獨立核對完成。P15-04（第一次發布）NOT RUN；macOS 實機 NOT RUN。

## 11. 獨立核對紀錄

- 2026-12-03，未參與實作的子代理人（只讀）核對 `76b45c5..6966e1a`。沒有高嚴重度問題。確認：轉址確實不跟隨（本機伺服器實測只收到一次請求）、
  truststore 為 `CERT_REQUIRED` 且檢查主機名稱、背景執行緒的訊號在主執行緒處理、publish job 權限與觸發條件、相依只新增 truststore、CI 數據與報告一致。
  指出並已修正：
  - （中）發布只比對 pyproject 版本，`__version__` 沒改時會發出自認舊版的安裝檔，使用者每次啟動都被提示 → publish 同時比對兩處，並加 `test_version_consistency.py`。
  - （低）發布頁網址只比對前綴，`../`、`%2e%2e` 可導到 github.com 其他頁 → 逐段核對主機與路徑（`test_release_url_must_be_this_accounts_release_page`）。
  - （低）只有單次讀取逾時，伺服器慢慢送可讓檢查卡很久 → 總時間上限 15 秒（`test_slow_response_hits_total_deadline`）；檢查進行中再按「檢查更新…」顯示「檢查更新中…」。
  - （低）關閉開關但設定寫入失敗時仍顯示已關閉；設定檔毀損時回到預設「連網」→ 寫入失敗時提示；檔案在但毀損時不自動連網。
  - （低）新版通知可能疊在復原草稿詢問上、預設鍵是「前往下載」；檢查途中關閉開關仍會顯示 → 有其他對話框時延後；關閉後不顯示。
  - （低）`v1.2.3rc1` 這類標籤會被當成正式版發布 → publish 只接受 `vX.Y.Z`。
  - （低）離線護欄沒擋 `fitz` 與其他本專案模組，也沒限制開瀏覽器 → `update.py` 只能匯入版本號；`QDesktopServices` 只允許在 `update_ui.py`。
  - （低）`[InstallDelete]` 首次安裝也會執行 → 只在資料夾已有 `LUMICAT.exe` 時清除。
  - （低）報告與 traceability 的證據描述不精確 → 已改正（§3、§7、P15-01～03）。
- 核對者另註記：核對途中工作目錄出現 P16 的未提交變更。已移到 `p16-ad-deploy` 分支，不在 P15 範圍內。
