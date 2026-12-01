# P14 關卡報告：作業系統內建 OCR（ADR-0035）

> 依 spec §11 範本。CI 證據與實機證據分開記錄。

## 1. 階段／commit／日期

- 階段：P14（2026-11-25 追加）　分支：`p14-os-ocr`（從 `p13-lumicat` 分出）　實作 commit：`338fcd7`～`406b13f`
- 日期：2026-11-25～2026-12-01
- 撰寫：Claude Code；審查：工程師；獨立核對：見 §11

## 2. 環境

| 環境 | 版本 | 說明 |
| --- | --- | --- |
| 本工作環境 | Linux 容器、Python 3.13、鎖定相依 | 自動測試；Qt offscreen；Linux 無作業系統 OCR（只測參數與不支援路徑） |
| CI | GitHub Actions windows-latest（安裝 zh-TW OCR 選用功能）、macos-15 | run 45603141069（`d1e4e3e`）、46615272058（`406b13f`）、46624048289（`c3e095c`，含核對修正）test 與 release 雙平台 success；OCR 實際辨識 |
| Windows 實機 | 工程師本機（非沙箱；深色模式） | 清單 P14a～P14d PASS（2026-12-01 17:54～17:59 台北時間；工程師自填、無截圖；安裝包推定 `406b13f`）。P14b 備註：「OCR 只錯 1 個字，速度幾乎即時辨識完成」 |
| macOS 實機 | — | NOT RUN（ADR-0003；工程師詢問可否以 iPad 代替：不行，iPadOS 不能執行 macOS 程式） |

## 3. 需求 → test ID → 結果

見 `docs/traceability.md` P14-01～P14-06。

| 需求 | test ID | 結果 |
| --- | --- | --- |
| P14-01 OS OCR、相依、錯誤碼、授權、T18 | `tests/unit/test_protocol_codes.py`、`tests/unit/test_release_licenses.py` | PASS（本機、CI） |
| P14-02 worker `ocr_page` | `tests/unit/test_ocr_helpers.py`、`tests/integration/test_ocr_page.py` | PASS（本機：參數與不支援；CI：Windows、macOS 實際辨識）；實機 P14b PASS |
| P14-03 文字擷取「辨識圖片文字」 | `tests/gui/test_text_extract.py::test_ocr_*` | PASS（本機、CI）；實機 P14a、P14c PASS |
| P14-04 合成掃描頁量測（T05 ≥80%） | `test_recognizes_scanned_traditional_chinese`、`scripts/ocr_benchmark.py` | PASS（CI，見下表） |
| P14-05 打包與 `ocr-probe` | CI release | PASS（CI run 46624048289：macOS 以 T05 掃描頁辨識出 99 字；Windows 建置機未裝繁中辨識語言 `OCR_LANGUAGE_MISSING`，只證明元件能載入，打包後的實際辨識由實機 P14b 證明） |
| P14-06 深色模式文字消失（實機回報） | `tests/gui/test_dark_mode.py`（移除修正時失敗） | PASS（本機、CI）；實機 P14d PASS |

**CI 量測（合成掃描 200 dpi；字元正確率＝1 − 編輯距離／參考字數；T01、F02 原檔在 MuPDF 畫面空白，不計；run 46624048289）**

| 平台 | T02 | T03 | T04 | T05 | 合計（157 字） | 每頁秒數 |
| --- | --- | --- | --- | --- | --- | --- |
| Windows（Windows.Media.Ocr） | 97.6% | 100% | 100% | 98.9% | 98.7% | 約 0.2 |
| macOS（Vision） | 100% | 100% | 100% | 100% | 100% | 約 1.7～2.2 |

合成頁為乾淨列印字，真實掃描（歪斜、雜點、印章、表格線）會較低；工程師未提供真實掃描樣本（2026-11-25 決定用合成）。

## 4. 執行命令、exit code、測試數

```
uv run ruff check . && uv run ruff format --check .   → exit 0
uv run pytest -q --deselect tests/integration/test_fixtures.py::test_generator_reproduces_committed_bytes
  → 787 passed, 5 skipped（@ c3e095c，含 P13 與核對修正）
```

略過的一項是既有的環境差異，CI 雙平台通過。這不是 Windows 實機證據。

## 5. 真修改證據

不適用（OCR 只讀，不改 PDF）。

## 6. 資料完整性與資源／出站紀錄

- 相依只新增（PyWinRT 3.2.1、PyObjC 12.2.2 及其相依），既有版本不變；受 `exclude-newer` 冷卻期。安裝包：Windows onedir 177.5→180.1 MiB、macOS 160.7→163.8 MiB。
- OCR 在 worker 執行，系統 OCR 只收到灰階點陣（長邊 ≤3,500 px）；結果與錯誤不寫日誌；`ocr-probe` 只輸出狀態與字數。
- 沒有新增網路相關程式碼（offline guard 通過）。CI 的 Windows 安裝 OCR 語言需連網，只發生在 CI。

## 7. 限制、阻擋、未測項目

- 直書：Vision 已知幾乎辨識不出；Windows 未測。
- 真實掃描檔準確度未量測（無樣本）。
- Windows 沙箱離線時可能沒有繁中辨識語言；實機改在工程師本機測。
- macOS 實機 NOT RUN。
- 「移除頁碼」時 OCR 頁的「可能有錯字」註記與頁碼標題一起移除；複製出去的文字不帶提醒（辨識後的狀態列仍有提醒）。
- 獨立核對修正（§11）在實機測試之後，只有自動測試與 CI 證據。

## 8. 安全審查

- THREAT_MODEL T18。`/vuln-scan`、`/triage`：NOT RUN（不在 CLAUDE.md 的 P14 時點）；改由獨立子代理人核對（§11）。

## 9. 不確定性與人工確認項目

| # | 內容 | 處理 |
| --- | --- | --- |
| U1 | 實機安裝包版本依結果時間推定為 `406b13f` | 工程師確認 |
| U2 | T05 門檻 80% 為暫訂；CI 實測 98.9%～100% | 工程師可調整 |
| U3 | pyobjc-core 與 libffi 授權 | 已確認：pyobjc-core 12.2.2 的 `_objc` 連結系統 `/usr/lib/libffi.dylib`，wheel 內沒有 libffi，不需另附 |
| U4 | 深色模式問題自 P9 介面改版即存在，P14 才在實機發現 | 已修正，記錄 |

## 10. 關卡結果

- **PASS（Windows）**：自動化、CI 雙平台（含實際 OCR）、Windows 實機 P14a～P14d 與獨立核對完成。macOS 實機 NOT RUN。

## 11. 獨立核對紀錄

- 2026-12-01，未參與實作的子代理人（只讀）一併核對 P13 與 P14。確認：PDF 只在 worker 開啟、OCR 延遲載入、無網路模組、`ocr-probe` 只輸出狀態與字數、
  OCR 語言安裝只在 CI、`LUMICAT_REQUIRE_OCR=1` 使缺語言失敗而非略過、相依只新增、Vision 回傳形狀與座標換算正確、GRAY8 stride、授權清單一致。
  指出並已修正：
  - （中）辨識中 `processEvents` 期間仍可按「擷取」或再按「辨識」，結果可能寫到別頁或重複辨識 → 辨識中停用擷取、辨識與頁碼欄（`test_controls_disabled_while_ocr_runs`）。
  - （中）發布自我檢查用 T01（MuPDF 畫面空白），macOS 的 `ok` 可能是 0 字 → 改用 T05 掃描頁並要求 ≥20 字（CI 實測 99 字）；Windows 建置機仍只證明能載入（§3 已改寫）。
  - （低）`QWidget` 前景色蓋過停用狀態的灰色 → 加 `QWidget:disabled`（`test_disabled_text_is_grey`）。
  - （低）量測只算召回率，多出的雜字不扣分 → 改為 1 − 編輯距離／參考字數（數值不變：Windows 98.7%、macOS 100%）。
  - （低）拉丁標點後接字黏在一起（Dr.Smith）→ ASCII 字元之間留空白；macOS 同列判定只比第一個字 → 改比該列平均；docstring 與測試的長邊容許一致。
  - （低）T18 未註明 macOS 記憶體上限不強制 → 已補。
  - 報告 §10 寫核對完成但 §11 待填、P14-05「證明元件已打包」說法過強 → 已改正。
  - 未修（低，§7）：移除頁碼時 OCR 註記一併移除。
