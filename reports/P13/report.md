# P13 關卡報告：專案改名 LUMICAT、圖示與品牌配色（ADR-0034）

> 依 spec §11 範本。CI 證據與實機證據分開記錄。

## 1. 階段／commit／日期

- 階段：P13（2026-11-24 追加）　分支：`p13-lumicat`；與 P14 一併經 `p14-os-ocr` 合併　實作 commit：`36da742`
- 日期：2026-11-24～2026-12-01
- 撰寫：Claude Code；審查：工程師；獨立核對：見 §11

## 2. 環境

| 環境 | 版本 | 說明 |
| --- | --- | --- |
| 本工作環境 | Linux 容器、Python 3.13、鎖定相依 | 自動測試；Qt offscreen |
| CI | GitHub Actions windows-latest、macos-15 | run 45376461377（`36da742`）test 與 release 雙平台 success；之後 P14 各 run 亦含本段變更 |
| Windows 實機 | 工程師本機（非沙箱）安裝 | 清單 P13a、P13b PASS（2026-12-01 17:53～17:54 台北時間；工程師自填、無截圖；安裝包推定 `406b13f`，含 P14） |
| macOS 實機 | — | NOT RUN（ADR-0003） |

## 3. 需求 → test ID → 結果

| 需求 | test ID | 結果 |
| --- | --- | --- |
| P13-01 全部改名（套件、命令列、環境變數、執行檔、標題、關於、安裝程式、右鍵選單、機碼、CI 產物）；歷史紀錄與 fixture 不改 | 全部測試隨改名更新、`tests/gui/test_brand.py` | PASS（本機、CI）；實機 P13a PASS |
| P13-02 舊資料夾 PEditor 改名沿用；舊暫存檔名仍清除 | `tests/gui/test_brand.py::test_old_*` | PASS（本機、CI）；實機未特別驗證（工程師本機未裝過 PEditor 時無舊資料） |
| P13-03 圖示與品牌配色 | `tests/gui/test_brand.py`、`tests/gui/test_theme.py` | PASS（本機、CI）；實機 P13a、P13b PASS |

## 4. 執行命令、exit code、測試數

見 P14 報告 §4（同一分支、同一次執行：787 passed、5 skipped）。

## 5. 真修改證據

不適用（改名與外觀；編輯核心不變，既有真修改測試全部通過）。

## 6. 資料完整性與資源／出站紀錄

- uv.lock 只有專案名稱改變，相依版本不變（以 tomllib 比對：除 `peditor`→`lumicat` 外完全相同；lock 修訂號由 5 變 3，為同版 uv 0.11.32 重寫）。
- fixture 與產生器未改，fixture hash 不變。
- 新 AppId，不覆蓋 PEditor 測試版。

## 7. 限制、阻擋、未測項目

- GitHub repo 改名：本環境無權限，須工程師在 Settings 改為 `LUMICAT`；改名前文件中的新網址會 404。
- 品牌包說明圖示為 AI 生成、非向量原稿，名稱未做商標檢索（`docs/brand/TRADEMARK.md`）。
- 舊資料夾沿用（P13-02）沒有實機驗證。
- 舊的 PEditor 測試版若沒先解除安裝，其右鍵選單與「預設應用程式」登記會與 LUMICAT 並存（新 AppId 不會移除舊機碼；安裝說明已要求先解除安裝）。
- macOS 實機 NOT RUN（ADR-0003）。

## 8. 安全審查

- 不涉及 worker、IPC、parser；機碼名稱改變但範圍（HKCU）與移除方式不變。`/vuln-scan`、`/triage`：NOT RUN（不在 CLAUDE.md 的 P13 時點）；改由獨立子代理人核對（§11）。

## 9. 不確定性與人工確認項目

| # | 內容 | 處理 |
| --- | --- | --- |
| U1 | 實機安裝包版本依結果時間推定為 `406b13f`（含 P14） | 工程師確認 |
| U2 | 名稱與圖示保留（非 AGPL）；修改版須換名稱與圖示 | 工程師已決定（2026-11-24） |

## 10. 關卡結果

- **PASS（Windows）**：自動化、CI 雙平台、Windows 實機 P13a、P13b 與獨立核對完成。macOS 實機 NOT RUN。

## 11. 獨立核對紀錄

- 2026-12-01，未參與實作的子代理人（只讀）一併核對 P13 與 P14（`main..p14-os-ocr`）。確認：`scripts/`、`packaging/`、`.github/`、`src/` 無會出錯的舊名殘留
  （只剩 fixture 產生器、manifest 與刻意保留的相容程式）；沙箱腳本與安裝檔名一致；Inno 的 ProgID、Capabilities、RegisteredApplications 與設定頁連結一致；
  新 AppId；暫存檔新舊名稱都清除；uv.lock 既有版本不變；測試未被弱化（測試函式 375→395）。
  指出並已修正：
  - （中）同時開好幾個視窗時舊資料夾改名有競態：另一行程剛改好名，本行程改名失敗會回到已不存在的舊資料夾並重建，草稿分散 → 失敗時若新資料夾已存在就用新的；
    啟動時只決定一次資料夾（草稿與暫存紀錄同處）（`test_migration_race_uses_new_folder`）。
  - （低）遷移缺口（舊 PEditor 機碼並存）未列在報告 → §7。
  - 報告 §10 寫核對完成但 §11 待填 → 本節。
