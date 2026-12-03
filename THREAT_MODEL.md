# Threat Model: LUMICAT

## 1. System context

LUMICAT 是在 Windows x64 與 macOS arm64 上執行的離線桌面 PDF 文字編輯器，供機關承辦人修改既有 PDF 內文字（含繁體中文子集字型）並保留排版。以 Python 3.13 + PySide6（Qt 6）實作 UI，PDF 解析與改寫使用 PyMuPDF（MuPDF，C）與 pikepdf（qpdf，C++）。產品不需也不應有任何網路連線。

使用者開啟的 PDF 來源不受控（公文附件、外部來函、下載檔），因此 PDF 一律視為不可信輸入。依 ADR-0004，解析在獨立 worker 子行程進行，主行程只處理 worker 回傳的結構化資料；儲存以暫存檔 + 原子取代完成。產品以 AGPL-3.0 開源，GitHub repo 與 CI 日誌公開。

P0 時點只有空白 UI、fixture 產生器與 CI。P1（2026-10-21）實作 worker 子行程、JSON Lines IPC 與只讀分析器。

P2（2026-10-27，分支 `p2-text-edit`）加入文字編輯與另存，仍只有 CLI（`lumicat edit-text`），尚無編輯 UI：
- worker 新增 `find_text`、`plan_text_edit`、`apply_edit`、`export_document` 四個操作；編輯直接改寫 worker 記憶體中的工作文件（content stream、字型資源、標記 PDF 的 /ActualText）。
- **另存由 worker 直接寫入呼叫端指定的路徑**（`src/lumicat/worker/export.py`）：先完整重寫並驗證（無增量歷史、無不可達物件、qpdf 問題數不增、MuPDF 不需修復、頁數不變），通過後以 `open(..., "xb")` 寫入並 fsync；目的檔已存在即拒絕。P2 沒有覆寫原檔、暫存檔或原子取代，這些屬 P3 儲存交易。
- 模式 B 以 Noto Sans TC 重建新文字：字型檔從環境變數 `LUMICAT_MODE_B_FONT` 或套件內 `resources/fonts/` 讀取，並驗證 SHA-256（ADR-0008、ADR-0018）。
- CLI 在輸出資料夾另寫 `plan.json`（EditPlan）與 `validation.json`（含內容差異），兩者含被替換的原文。

P3（2026-10-29，分支 `p3-transaction`，ADR-0020）加入儲存交易、undo／redo 與復原草稿：
- 另存改用 `destination_token`：主行程解析實際路徑並記錄目的檔狀態；worker 只把驗證過的內容寫入主行程指定的同目錄暫存檔，主行程比對 hash、確認原檔與目的檔未被修改後原子取代（`src/lumicat/export/transaction.py`）。原檔永遠不被覆寫。
- command log 在主行程；undo、redo 與 worker 重啟後的還原都由 worker 從原始位元組重播。
- 復原草稿（command log，含新文字）存在使用者本機資料目錄，保留 7 天。

P4（2026-10-30，分支 `p4-desktop-ui`，ADR-0021）加入桌面編輯 UI：
- UI 只呼叫 DocumentService 公開 API（啟動時的本機儲存接線例外，見下）；送往 worker 的請求在單一背景執行緒依序執行，`cancel`、`history`、`list_drafts` 在主執行緒同步呼叫（不經 worker）；主行程仍不匯入 PDF 程式庫。
- worker 新增 `preview_edit(plan_id)`：在工作文件上套用計畫、渲染前後圖，再回滾到套用前的工作文件位元組（重新開啟一次）並以同一參數重新規劃；revision 不變、不提交，前後圖只在記憶體傳回 UI。
- worker 每次分析頁面（`inspect_page`）都以 fontTools 讀取 CID-keyed CFF 字型的 charset，頁面字碼不在 charset 即標 `PREVIEW_UNRELIABLE`（ADR-0021 §1）。
- 另存暫存檔的完整路徑記錄在本機資料目錄的 `pending-temps.json`；啟動時由主行程讀取並刪除上次中斷留下的暫存檔（`ui/app.py::prepare_storage`，ADR-0021 §2 例外）。
- 啟動時列出全部未逾期草稿，對話框只顯示檔名、編輯數與時間。

本模型於 P7 依實作更新（ADR-0024）。

## 2. Assets

| asset | description | sensitivity |
|---|---|---|
| 使用者文件內容 | 開啟與編輯中的 PDF 文字與影像，可能含公文、個資 | high |
| 原始檔完整性 | 使用者磁碟上的原 PDF；儲存失敗不得毀損 | high |
| 編輯正確性 | 改後文件只含使用者預期的變更，舊文字不殘留（模式 B） | high |
| 使用者主機 | 執行 LUMICAT 的使用者帳號權限與其他檔案 | critical |
| 離線保證 | 產品不產生任何出站連線 | high |
| 發佈產物 | 安裝包／離線升級包及其 hash | high |
| 原始碼與 CI | 公開 GitHub repo、Actions 工作流程 | medium |

## 3. Entry points & trust boundaries

| entry_point | description | trust_boundary | reachable_assets |
|---|---|---|---|
| 開啟 PDF 檔 | 使用者選取任意 PDF，交由 worker 以 MuPDF／qpdf 解析 | 不可信檔案 → worker 行程記憶體 | 使用者主機, 使用者文件內容 |
| worker → 主行程 IPC | worker 回傳 JSON Lines（文字框、點陣圖、capability report） | worker（可能已被攻陷）→ UI 主行程 | 使用者主機, 使用者文件內容, 原始檔完整性 |
| 編輯請求 | 使用者輸入搜尋文字、新文字、頁碼、occurrence、可改動區域；worker 依不可信 PDF 的字型與 ToUnicode 產生 EditPlan 並套用（P2）；P4 起 UI 點選文字目標送出 target_id，並以 `preview_edit` 套用後回滾取得前後圖 | 使用者輸入＋不可信檔案 → worker 工作文件 | 編輯正確性, 使用者文件內容 |
| 儲存 | P3：worker 驗證後寫入主行程指定的同目錄暫存檔；主行程比對 hash、檢查原檔與目的檔後原子取代 | worker 輸出 → 使用者檔案系統 | 原始檔完整性, 編輯正確性 |
| 復原草稿 | 主行程把 command log（含新文字）寫入使用者本機資料目錄；使用者選擇後才讀回重播 | 本機資料目錄 → 主行程 → worker | 使用者文件內容, 編輯正確性 |
| 暫存紀錄檔 | P4：`pending-temps.json`（本機資料目錄）記錄寫入中的暫存檔完整路徑；啟動時主行程讀取並刪除其中符合本程式命名的檔案 | 本機資料目錄 → 主行程 → 使用者檔案系統 | 原始檔完整性, 使用者文件內容 |
| 附屬輸出 | CLI 寫出的 `plan.json`、`validation.json`（含被替換的原文與內容差異） | worker 結果 → 使用者檔案系統 | 使用者文件內容, 編輯正確性 |
| 模式 B 字型檔 | 由環境變數 `LUMICAT_MODE_B_FONT` 或套件資源載入，於 worker 內子集化後嵌入輸出 | 本機檔案 → worker → 輸出 PDF | 編輯正確性, 發佈產物 |
| 新圖片檔 | P5：使用者選取 PNG／JPEG 替換圖片；主行程只讀位元組（≤32 MB）經 IPC 交 worker，worker 檢查檔頭後以 MuPDF 解碼並嵌入輸出；復原草稿另存一份新圖（ADR-0022） | 不可信檔案 → worker 行程記憶體 → 輸出 PDF／本機資料目錄 | 使用者主機, 使用者文件內容, 編輯正確性 |
| 檔名與路徑 | 中文、超長、特殊字元路徑；拖放 | 使用者輸入 → 檔案 API | 原始檔完整性 |
| 相依套件與建置 | PyPI wheel、GitHub Actions、PyInstaller | 第三方供應鏈 → 建置產物 | 發佈產物, 使用者主機 |
| 離線升級包 | 手動發佈的升級包與 hash | 傳遞媒介 → 使用者主機 | 發佈產物, 使用者主機 |
| 公開 repo 與 CI 日誌 | fixture、測試輸出、issue | repo 內容 → 公眾 | 使用者文件內容 |

## 4. Threats

| id | threat | actor | surface | asset | impact | likelihood | status | controls | evidence |
|---|---|---|---|---|---|---|---|---|---|
| T1 | 惡意 PDF 經 MuPDF／qpdf 解析造成記憶體破壞並在使用者權限下執行程式碼 | remote_unauth | 開啟 PDF 檔 | 使用者主機, 使用者文件內容 | critical | likely | partially_mitigated | P1：解析只在 worker 子行程（G1-01 測試主行程無 PDF 程式庫）；崩潰／逾時即終止並重啟；worker 以 `python -P` 啟動，不載入工作目錄中的同名模組（P1 安全掃描 f011）。非 OS 沙箱，worker 仍有使用者權限（P7 評估）。Pillow（pikepdf 相依）升至 13.0.0 修補 9 項 Dependabot 警示（ADR-0014）；產品仍不載入 Pillow。P5 起使用者提供的圖片檔也在 worker 內以 MuPDF 解碼，見 T15。P7（ADR-0024）：Windows 以 Job Object 包住 worker（暫停狀態建立、套用後才執行；記憶體 2 GB、worker 不得直接建立子行程、隨主行程終止、UI 限制；經由其他行程或系統服務間接啟動程式不在其內）；內容、字型、CMap 串流解壓前先檢查大小（64 MB），超限頁面不交給 MuPDF；影像宣告超過 50 MP 即拒絕。殘餘：非完整 OS 沙箱，worker 仍有使用者的檔案與網路權限（AppContainer、App Sandbox 不做，ADR-0024 §2）；macOS 無記憶體與子行程的 OS 強制 | MuPDF 與 qpdf 歷年記憶體安全 CVE（P1 vuln-scan 時補 CVE 編號） |
| T2 | 已被攻陷或異常的 worker 透過 IPC 送出畸形訊息，攻陷或癱瘓 UI 主行程 | remote_unauth | worker → 主行程 IPC | 使用者主機, 使用者文件內容 | critical | possible | partially_mitigated | P1：JSON Lines、單則 64 MiB 上限（主行程讀取時即限制）、逾時、畸形回應即重啟；尚未以 schema 驗證回應內容（P7 加 fuzz 與 schema）。P2：主行程直接使用 worker 回傳的 EditPlan 與驗證報告（triage f008，判為誤報：worker 已有使用者權限，可直接寫檔）；P2 起 worker 自行寫出另存檔，被攻陷的 worker 不需經主行程即可寫檔，與 T1 同一風險。P7（ADR-0024 §5）：主行程依 operation 驗證回應結構（欄位型別、錯誤碼清單、訊息長度），不符即重啟 worker 回 WORKER_FAILED；worker 端每種請求都有畸形輸入測試、主行程端以 open_document 測各類畸形回應（tests/security/test_ipc_fuzz.py，f006、f020、f021 已修）。殘餘：只驗證結構，不驗證巢狀內容語義 | reports/P2/security/TRIAGE.md |
| T6 | 相依套件或 CI action 遭供應鏈攻擊，於建置或執行時植入惡意程式 | supply_chain | 相依套件與建置 | 發佈產物, 使用者主機 | critical | rare | partially_mitigated | uv.lock 雜湊鎖定、exclude-newer 冷卻期、Actions commit SHA 鎖定、contents: read 權限 | |
| T8 | 竄改的安裝包或離線升級包被安裝至使用者主機 | supply_chain | 離線升級包 | 發佈產物, 使用者主機 | critical | rare | unmitigated | 規劃附 hash 發佈；簽章延至正式散布（P8） | |
| T3 | 儲存中斷、崩潰或磁碟滿導致原 PDF 毀損或遺失 | local_user | 儲存 | 原始檔完整性 | high | likely | mitigated | P3（ADR-0020 §3）：原檔永遠不被覆寫（目的檔為任何已開啟文件的原檔即拒絕）；worker 在目的目錄的隨機暫存檔寫入並 fsync，主行程比對 SHA-256、再次確認原檔與目的檔未變，才以 `os.replace` 原子取代；任一步失敗刪除暫存檔、目的檔不動；worker 寫入失敗刪除部分檔（f017 已修）。crash injection：在寫入、驗證、rename 前以 os._exit 中止主行程，原檔與既有目的檔皆完整（G3-03）；100 次另存循環（G3-04）；空間不足以模擬 ENOSPC 驗證（G3-06，真實磁碟填滿未測）。P4：UI 另存時暫存檔路徑寫入 `pending-temps.json`，下次啟動即刪除（P3 U9 已處理，G4-09；CLI 不設紀錄檔，維持 P3 行為）。殘餘：紀錄為盡力而為，資料目錄不可寫或紀錄檔損壞時退回 P3 行為（下次寫入同資料夾且超過 10 分鐘才清除）；刪除失敗的路徑保留到下次啟動；啟動清除不檢查暫存檔年齡、也沒有單一實例鎖，同時執行兩個 LUMICAT 時，後啟動者會刪掉前者寫入中的暫存檔，使該次另存失敗（原檔與目的檔不受影響）；紀錄檔讀改寫未加鎖，並行另存可能遺失紀錄（退回 P3 行為）；兩者列 P7（reports/P4/report.md §9 U10） | G3-03、G3-04、G3-06、G3-08、G4-09；ADR-0020、ADR-0021 §2 |
| T4 | 模式 B 只覆蓋未移除，舊文字仍可被擷取，造成資訊外洩 | insider | 儲存 | 編輯正確性, 使用者文件內容 | high | possible | partially_mitigated | P2：模式 B 先把原字型的目標字碼自 content stream 移除再以新字型重建，不使用白框或覆蓋（G2-05）；兩引擎擷取確認目標 occurrence 舊文已不存在（G2-02）；標記 PDF 同步 /ActualText，儲存後驗證其值完全等於新文字，不等則復原並回 VALIDATION_FAILED，重複 MCID 拒絕（G2-17，ADR-0017）。殘餘：/ParentTree 與 /K 不一致的結構樹未檢查（f006），舊文可能留在未被 /ParentTree 指到的 /ActualText、/Alt、/E；只處理目標 occurrence，同頁其他相同文字、書籤、註解、中繼資料中的舊文不在範圍（spec §8.1）；附屬輸出含原文見 T13 | G2-02、G2-05、G2-17；reports/P2/report.md §9 U4 |
| T9 | 真實公文、個資或文件原文經 fixture、日誌、錯誤回報進入公開 repo 或 CI 日誌 | insider | 公開 repo 與 CI 日誌 | 使用者文件內容 | high | possible | partially_mitigated | 只放合成 fixture、盲測樣本離線保管、日誌不含原文與路徑（CLAUDE.md） | |
| T7 | 產品或相依於執行時產生出站連線，破壞離線保證或外洩內容 | supply_chain | 相依套件與建置 | 離線保證, 使用者文件內容 | high | rare | partially_mitigated | test_offline_guard 禁止產品碼匯入網路模組；P7 實機零出站監測。P7（ADR-0024）：自動測試以 audit hook 禁止主行程與 worker 的 socket 完成完整流程（G7-01）、完整流程中與結束後無任何 socket（G7-02）；Windows 實機以 scripts/p7_offline_check.ps1 監測（輪詢，短於間隔的嘗試可能漏掉） | |
| T5 | 惡意 PDF 以資源耗盡（巨大頁數、壓縮炸彈、深層巢狀物件）癱瘓應用程式 | remote_unauth | 開啟 PDF 檔 | 使用者主機 | medium | likely | partially_mitigated | P1：讀檔前檢查檔案大小（200 MB）、開檔後解析頁面前檢查頁數（500）、每請求 30 秒逾時、Form 巢狀深度 8 與循環偵測；P1 安全掃描後另限運算子數、Form 呼叫數、q 深度、clip 數、CMap 大小與展開數、欄位／書籤節點數、渲染像素面積（reports/P1/security/TRIAGE.md）；P2：另存時內容差異比對先去除前後相同運算子，未改動的串流不進入平方級比對（triage f014 已修，G2-22）。未修：`parse_cmap` 對未結束的 bfchar／bfrange 區塊為平方級（f022）、ToUnicode／CIDToGIDMap／字型程式在限制前完整解壓（f024），目前只靠 30 秒逾時，列 P7；記憶體與解壓限制於 P7。P3：另存前視覺驗證的渲染上限 12 MP、遮罩內像素不逐點走訪、超標即停（triage f015 已修，G3-09）；undo／worker 重啟還原以單一請求重播整個 command log，步數多時可能超過 30 秒逾時（f008，判為設計取捨，P4 量測後再議）。P4：`preview_edit` 每次為一次套用、兩次渲染、一次重新開啟與一次重新規劃，受同一 30 秒逾時；`PREVIEW_UNRELIABLE` 偵測以 fontTools 解析 CID-keyed CFF 字型程式，與 P2 模式 A 判定共用同一讀取路徑（`fonts._cff_top`，同 f024，字型程式在限制前完整解壓），例外一律視為不判定。差別在觸發時機：P2 模式 A 只在規劃編輯時解析，P4 起每次 `inspect_page` 都解析且不快取，**只開檔檢視頁面就會讓不可信 CFF 進入 fontTools**。效能仍未量測（P4 報告 §7）。P6（ADR-0023）：表格格線偵測每頁最多記錄 20,000 筆直線段／填色矩形（超過即不偵測），單一表格最多 10,000 格；合併後水平線數×垂直線數（交會判定的工作量）超過 1,000,000 即不偵測（實作時實測 10,000×10,000 條線原需 8.9 秒，加上限後 0.04 秒）；不偵測時頁面沒有 cell_targets，人工選格回 RESOURCE_LIMIT。曲線細分後點數上限較早觸發（隨機曲線約 6,000 條）。儲存格編輯每次規劃多一次渲染（墨跡檢查）；大影像頁重播 40 筆儲存格編輯實測約 36 秒（墨跡檢查前約 30 秒，主因每筆重新開檔，即 P3 f008），會超過 30 秒逾時，replay 沒有筆數上限（第四輪核對 T7，列 P7）。P7（ADR-0024）：worker 記憶體 2 GB（Windows Job Object，超限回 RESOURCE_LIMIT）；串流解壓前限制 64 MB（f024 已修）、CMap 區塊線性解析（f022 已修）、影像 50 MP；重播每 10 筆一個請求、各自受逾時（f008、P6 T7 已修）；S03 壓縮炸彈、S04 深層巢狀物件受控拒絕。殘餘：MuPDF 自行解壓的註解外觀等串流只受記憶體上限保護（macOS 無） | reports/P2/security/TRIAGE.md；reports/P3/security/TRIAGE.md；reports/P4/report.md §8 |
| T10 | 特製路徑或檔名（路徑穿越、符號連結）使儲存覆寫非預期檔案 | local_user | 檔名與路徑 | 原始檔完整性 | medium | rare | partially_mitigated | P3：另存改用 `destination_token`（spec §7）：主行程以 `realpath` 解析實際路徑（含符號連結）、須為 .pdf 且上層目錄存在；既有檔只在明確 overwrite 時取代；目的檔與已開啟文件的原檔為同一檔（samefile）即拒絕；worker 只收到主行程產生的暫存檔名（G3-05）。殘餘：`overwrite=False` 時最後檢查與 `os.replace` 之間的極短窗口（P3 triage f009，判為理論性 TOCTOU，列 P7）；覆寫後權限／ACL 為暫存檔預設值（f012，列 P7）。P7：不覆寫時目的檔在最後檢查後才出現也不取代（P3 f009 已修；POSIX 不支援硬連結的檔案系統退回檢查後 rename）；覆寫保留權限位元（f012 已修，Windows ACL 不複製） | G3-05；ADR-0020 §3 |
| T11 | 特製 PDF 使一次編輯改到使用者未選取的內容，或新文字畫到可改動區域外，而變更報告未完整呈現 | remote_unauth | 編輯請求 | 編輯正確性 | medium | possible | partially_mitigated | P2：目標 content stream 被同頁重複、Form XObject、註解外觀或其他頁共用時拒絕（SHARED_RESOURCE_UNSAFE，f002／f012 已修）；模式 A 結尾插入位置與溢出檢查一致（f004 已修）；新文字外框超出可改動區域回 TEXT_OVERFLOW，不縮字（G2-06）；另存時輸出逐運算子內容差異與資源差異（G2-07）。殘餘：模式 A 依 PDF 自帶的 ToUnicode 選字碼，與渲染器實際字形可能不同（f005，判為預期行為）；溢出只檢查基線起訖點，負字寬或 Tc 可使中間字形越界（f011）；ToUnicode 字碼超出字型字碼空間時計畫通過但套用失敗（f023）；模式 B 兩字對到同一字形時 ToUnicode 只保留後者（f018）。P3：套用失敗以開啟自的位元組回滾，revision 與 target_id 不變（f003、R3-1 已修，G3-08）；另存前產品端文字與 MuPDF 視覺驗證（ADR-0020 §4）。殘餘：視覺驗證在 worker 內執行，對被攻陷的 worker 不構成邊界；ADR-0015 的 7 份 MuPDF 渲染空白檔視覺驗證無效；預設遮罩取字形外框，可被嵌入字型放大（P3 triage f013，同 P2 f013）。P4：UI 以 `inspect_page` 的 bbox 做點擊判定，送出的是 target_id，不以 bbox 定位內容；`preview_edit` 套用後回滾到套用前的工作文件位元組並以同一參數重新規劃，revision 不變、不提交（G4-08），同文件其他未套用計畫會失效（UI 一次只有一個計畫）；ADR-0015 類檔案預覽空白，只提示 `PREVIEW_UNRELIABLE`，前後對照對這類檔案無效。P5：圖片替換只改選定的 `Do`，新增圖片物件與新資源名稱，原圖物件不動、頁面資源寫時複製，目標 content stream 共用即拒絕；同頁其他地方（含沿用頁面資源的 Form 內）仍用原名稱時不移除原名稱（P5 獨立核對 N1 修正）；另存前驗證只有圖片替換的頁面擷取文字與原檔相同（G5-02、G5-03、ADR-0022 §4、§5）。P6（ADR-0023）：儲存格改字一次只改一行；可改動區域為格內緣中屬於該行的範圍，再裁到不碰任何障礙線（頁面與 Form 內所有水平、垂直線及 ≤6 pt 的細長填色框線），有線穿過該行文字即拒絕；合併格、跨格文字、空白格拒絕；人工選格框內有障礙線穿過即拒絕；另存前比對格線與障礙線完全不變；`plan_text_edit` 改到結構上不支援的格（合併格、跨格文字）內的文字也拒絕（U2），呼叫端給的可改動區域有垂直障礙線穿過即拒絕（第一輪核對 Q1、Q2、Q4 修正）。第二輪核對 R1–R3 修正：障礙線改取所有已繪製路徑的邊（填色多邊形、曲線控制點、點線短段；細長形狀視為一條線），區域內有斜邊即拒絕，裁切依線與文字的相對位置（底線、刪除線不擋）。第三輪核對 S1–S5 修正：儲存格編輯規劃時以 MuPDF 渲染該頁、以墨跡再裁一次可改動區域（涵蓋曲線、shading、註解外觀、Type3、影像、線帽等任何畫法），曲線細分成折線、線帽與斜線計入線寬、底線區的水平線不擋。第四輪核對 T1–T4 修正：除 Link、Popup 外所有註解的範圍一律當障礙（不看 Hidden／NoView／Print 旗標與 /OC 圖層，MuPDF 不畫的註解也擋；與文字重疊即拒絕），墨跡門檻由 48 降為 24，緊貼文字（外擴 1 pt 內）的直線也擋，渲染最外圈不看（L03 過度拒絕修正）。第五輪核對 F1–F3 修正：以 pikepdf 讀註解，間接參照的 Rect 與直接寫在 /Annots 裡的註解字典都當障礙，Rect 讀不出即拒絕。殘餘：與底色相差 ≤24 的極淡線條不算墨跡；區域邊界內側 1 像素（約 0.5 pt）內、與文字最後一欄同一像素欄的非向量墨跡看不到；底線區裡的小方塊或短直條可能壓到新文字的下伸部；格只認水平、垂直線；以底色區分、沒有線的格與旋轉表格不偵測；ADR-0015 的 7 份 MuPDF 渲染空白檔只有向量判斷；文字本身範圍內的非文字墨跡無法區分；人工框選判定只用向量（規劃時才做墨跡檢查）；字形墨跡可越過可改動區域邊 ≤2 pt（溢出只檢查基線起訖點，P2） | G2-06、G2-07、G2-22、G3-08、G4-08、G5-01～G5-03、G6-01～G6-04；reports/P2/security/TRIAGE.md；reports/P3/security/TRIAGE.md |
| T12 | 以環境變數指向竄改的模式 B 字型檔，使嵌入的字形與字碼不符或觸發 fontTools 解析缺陷 | local_user | 模式 B 字型檔 | 編輯正確性 | low | rare | mitigated | 載入前驗證 SHA-256 必須等於 ADR-0008 鎖定值，不符即視為模式 B 不可用（`src/lumicat/worker/fontb.py`）；字型只在 worker 內處理 | ADR-0008、ADR-0018 §4 |
| T13 | 被替換或刪除的原文經 `plan.json`、`validation.json` 留在輸出資料夾，使用者把整個資料夾交給他人時外洩 | insider | 附屬輸出 | 使用者文件內容 | medium | possible | accepted | P2 為證據需要刻意輸出（triage f009，判為預期行為）；README 說明會另輸出這兩個檔，但沒有提醒其中含原文。P3 UI 是否仍輸出、預設位置與提示方式待決定（§6）。P3 另加復原草稿（含新文字）：存在使用者本機資料目錄而非文件旁、不自動開啟、保留 7 天、正常關閉即刪（G3-07，ADR-0020 §5；P4 起 UI 按視窗關閉亦先 close_document，U11）；P10（ADR-0030）多視窗：開啟中文件的草稿持有作業系統檔案鎖，其他 LUMICAT 不列出、不捨棄、不 purge，當機或結束後鎖由作業系統釋放；草稿目錄需同使用者寫入權限才能竄改，不視為邊界（P3 triage f001～f004） | reports/P2/security/TRIAGE.md f009；reports/P3/security/TRIAGE.md |
| T14 | 竄改或損壞的 `pending-temps.json` 使啟動清除刪除非預期檔案或使程式無法啟動；或紀錄檔洩漏使用者存檔的資料夾路徑 | local_user | 暫存紀錄檔 | 原始檔完整性, 使用者文件內容 | low | rare | mitigated | P4：只刪除檔名完全符合 `.~lumicat-<16 位十六進位>.tmp.pdf` 的路徑，其他項目略過；非字串項目、非清單、JSON 錯誤與巢狀過深（RecursionError，獨立核對發現後修正）一律視為空紀錄，不中斷啟動與另存；刪除失敗的路徑保留到下次啟動；紀錄檔在使用者本機資料目錄，需同使用者寫入權限才能竄改（同 T13 草稿目錄，不視為邊界）。紀錄檔含暫存檔完整路徑（可看出存檔資料夾名稱；暫存檔名為隨機值，不含文件原名或內容），不寫入日誌或錯誤訊息，另存成功、或失敗且暫存檔已刪除後即移除該筆。殘餘：`os.remove` 不跟隨最後一段的符號連結，但路徑中間的資料夾連結會被跟隨，仍只能刪到本程式命名的檔案（未測）；紀錄檔無大小上限；多實例與並行寫入見 T3 | G4-09（`test_cleanup_recorded_removes_only_own_temps`、`test_cleanup_recorded_malformed_registry`、`test_temp_recorded_while_writing`）；ADR-0021 §2 |
| T15 | 惡意或損壞的 PNG／JPEG（解碼器缺陷、解壓炸彈、宣告巨大尺寸、截斷檔）使 worker 崩潰、耗盡資源或嵌入非預期內容 | remote_unauth | 新圖片檔 | 使用者主機, 編輯正確性 | high | possible | partially_mitigated | P5（ADR-0022 §1）：解碼只在 worker；主行程只讀位元組（≤32 MB）、不解碼；worker 先讀檔頭，只收 PNG 與 8 位元灰階／RGB JPEG，寬×高 ≤50 MP（含補透明邊後）才解碼；PNG 檢查區塊 CRC、IDAT 與 IEND，JPEG 檢查影像結束標記（MuPDF 對截斷檔不報錯）；解碼後尺寸須與檔頭相同。共用 worker 崩潰重啟與 30 秒逾時（T1、T5）。殘餘：MuPDF 影像解碼器本身的記憶體安全缺陷不受上述檢查限制（同 T1）；PNG 壓縮資料未設解壓上限，靠像素上限間接限制；草稿中的新圖檔需同使用者寫入權限才能竄改，載入時以 SHA-256 比對（同 T13） | G5-04（`tests/unit/test_image_asset.py`、`tests/integration/test_edit_image.py::test_reject_unsupported_mask_clip`）；ADR-0022 |
| T16 | 頁面工具（P9）一次讀入多份不可信 PDF；特製檔利用頁面複製放大資源（同一資源被多頁引用）、使輸出過大，或把主動內容、表單帶入新檔 | remote_unauth | 頁面工具輸入檔 | 使用者主機, 編輯正確性 | medium | possible | partially_mitigated | ADR-0029：只在 worker 處理；每份輸入過一般開檔檢查（大小、加密、損毀、頁數、簽章、主動內容、PDF/A、XFA 任一即拒絕），另拒絕有表單欄位的檔案；最多 20 份、合計 ≤200 MB、輸出 ≤500 頁且 ≤200 MB；輸出重新開啟比對頁數與每頁內容串流；移除註解 /P 與結構索引；經目的地權杖與原子寫入，不覆寫來源或已開啟文件。殘餘：頁面註解的非主動動作（例如 URI 連結）照原樣保留；共用 30 秒逾時，合併大量大檔可能逾時 | P9-02～P9-05（`tests/integration/test_compose_pages.py`） |
| T17 | 文字擷取（P12）把文件全文放進剪貼簿或 .txt，被其他程式讀取或隨 .txt 外流；或特製頁面使擷取耗盡資源 | insider | 剪貼簿、擷取的 .txt | 使用者文件內容, 使用者主機 | low | possible | accepted | ADR-0033：只在使用者按「複製全部」「另存文字檔」時輸出，不寫日誌；擷取在 worker、內容超過處理上限的頁不交給 MuPDF、單頁 ≤1,000,000 字、一次擷取合計 ≤20,000,000 字、共用 30 秒逾時；頁碼拒絕 bool；.txt 只寫使用者選的路徑且副檔名固定為 .txt。殘餘：剪貼簿內容可被同使用者的其他程式讀取（作業系統行為）；單頁字數上限在 MuPDF 取完整頁文字後才檢查（工作量由頁面運算子上限間接限制） | P12-02～P12-03（`tests/integration/test_extract_text.py`、`tests/gui/test_text_extract.py`） |
| T18 | 作業系統內建 OCR（P14）：惡意頁面經渲染後觸發系統 OCR 元件的漏洞，或大量辨識耗盡資源；橋接套件（PyWinRT／PyObjC）供應鏈 | external | worker、系統 OCR 元件 | 使用者主機、使用者文件內容 | medium | unlikely | mitigated | ADR-0035：只在 worker 執行並受記憶體上限（Windows Job Object；macOS 的 RLIMIT_AS 不強制，ADR-0024 已知缺口）與 30 秒逾時約束；系統 OCR 只收到 MuPDF 畫出的灰階點陣（長邊 ≤3,500 px），不接觸 PDF；超限頁不渲染；手動觸發；套件版本鎖在 uv.lock 並受 exclude-newer 冷卻期；結果不寫日誌。殘餘：系統 OCR 元件本身的漏洞依作業系統更新修補 | P14-02（`tests/integration/test_ocr_page.py`）、`tests/unit/test_ocr_helpers.py` |
| T19 | 檢查更新（P15）：偽造或遭竄改的版本資訊引導使用者到惡意下載頁；回應內容造成解析問題；連線洩漏使用資訊；機關代理攔截 | external | 主行程的更新檢查（背景執行緒）、瀏覽器 | 使用者主機、使用者對軟體來源的信任 | medium | unlikely | mitigated | ADR-0036：只連固定網址 `api.github.com/repositories/<id>/releases/latest`（HTTPS、系統憑證庫驗證、不跟隨轉址、單次讀取 5 秒且總共 15 秒、回應 ≤512 KB）；只接受本帳號的 GitHub 發布頁（`https://github.com/TGHAPPLICATION/<repo>/releases/tag/<版本>`，主機與路徑逐段核對，拒絕 `..`、百分比編碼、反斜線、帳密、連接埠、查詢字串與非 ASCII）；更新說明以純文字顯示並移除控制字元；程式不下載、不執行安裝檔；只送 User-Agent，不送文件或使用者資料；可關閉（關閉後不連網）；網路模組只允許在 `lumicat/update.py`（`tests/security/test_offline_guard.py`）。殘餘：GitHub 帳號或 repo 遭入侵時可發布惡意版本（安裝檔未簽章，使用者下載後仍應核對 SHA256SUMS） | P15-01～P15-04 |
| T20 | AD 派送（P16）：共用資料夾的安裝檔被替換或損毀，經開機指令碼以 SYSTEM 安裝到所有電腦；派送腳本核對後、執行前被調包 | internal | GPO 開機指令碼、共用資料夾、`deploy.ps1`、全機安裝 | 所有派送電腦 | high | unlikely | mitigated | ADR-0037：安裝檔先複製到 `%ProgramData%\LUMICAT\staging`，以 `SHA256SUMS.txt` 核對本機副本後執行同一個副本；雜湊不符或缺漏就不安裝（結束代碼 4）；不降版；紀錄只寫檔名與版本。殘餘：雜湊檔與安裝檔同處，取得共用資料夾寫入權者可一併替換——說明文件要求寫入權只給資訊人員、讀取給 Domain Computers；安裝檔未簽章 | P16-04 |

## 5. Deprioritized

| threat | reason |
|---|---|
| 網路攻擊者遠端存取服務 | 產品無任何網路服務或連線（離線設計） |
| 多使用者權限提升 | 單機單使用者桌面程式，不提供權限分離 |
| PDF 內 JavaScript 執行 | 產品不執行 PDF JavaScript；P1 capability report 應標示含 JS 的檔案 |
| 數位簽章偽造 | 含簽章檔案屬拒絕範圍（manifest reason=signed），不做簽章驗證 |
| 雲端 Mac 租用帶來的資料外洩 | ADR-0003 不採用雲端租機 |

## 6. Open questions

- 已決定（P7，ADR-0024 §1、§2）：Windows 採 Job Object（記憶體、子行程、隨主行程終止、UI 限制），macOS 只有 rlimit 宣告；AppContainer、App Sandbox 不做（需路徑授權與打包、簽章配合，P8 與正式散布時另議），`sandbox-exec` 已 deprecated 不採用。缺口：worker 仍有使用者的檔案與網路權限。
- 使用者文件是否屬機密等級，是否需要暫存檔加密或儲存後安全刪除暫存？
- 正式散布是否需程式碼簽章與公證（Apple notarization）；未簽章時 macOS Gatekeeper 的使用者操作流程？
- 機關端是否有端點防護會阻擋未簽章執行檔或子行程啟動？
- 離線升級包的 hash 透過何種可信管道傳遞？
- 已決定（P3，ADR-0020 §3）：沿用 ADR-0004，worker 寫入主行程指定的暫存檔，主行程核對後取代；worker 不再收到目的路徑。worker 仍有使用者權限，被攻陷時可寫任意路徑（T1），是否以 OS 沙箱限制其寫檔留待 P7 與上一題一併評估。
- `plan.json`、`validation.json` 含被替換的原文（T13）：P3 UI 是否保留這類輸出、預設存放位置，以及是否需提示使用者？

## 7. Provenance

- mode: bootstrap
- date: 2026-10-12
- target: TGHAPPLICATION/LUMICAT @ P0（branch claude/compassionate-mayer-4gov5x）
- inputs: 規格 v1.1（docs/spec.md）；離線 PDF 編輯器執行計畫書 v1.1；docs/adr/0001–0008；skill 參考 anthropics/defending-code-reference-harness@d3bea6b
- owner: unset
- update: 2026-10-28，P2（branch p2-text-edit @ 005a781）。依 P2 新增的編輯、另存路徑與 P2 安全掃描 triage（reports/P2/security/TRIAGE.md）更新 §1、§3、T2–T5、T10，新增 T11–T13 與 §6 兩項；回應 reports/P2/report.md §9 U2
- update: 2026-10-29，P3（branch p3-transaction）。依 ADR-0020 與 P3 安全掃描 triage（reports/P3/security/TRIAGE.md）更新 §1、§3（新增復原草稿）、T3、T5、T10、T11、T13 與 §6、§8
- update: 2026-10-30，P4（branch p4-desktop-ui）。依 ADR-0021 更新 §1、§3（編輯請求、新增暫存紀錄檔）、T3、T5、T11，新增 T14；回應 reports/P4/report.md §9 U5。P4 未執行 vuln-scan（CLAUDE.md 未規定）。同日依獨立核對（reports/P4/report.md §11 第二輪）修正 T14（RecursionError）並補 T3 多實例殘餘、T5 觸發時機、§1 執行緒描述與 §8 一列
- update: 2026-11-05，P7（branch p7-security-hardening）。依 ADR-0024 更新 T1、T2、T5、T7、T10、§6 OS 沙箱待決問題（已決定）與控制清單（單一實例／暫存檔清除）。

## 8. Recommended mitigations

| mitigation | threat_ids | closes_class | effort |
|---|---|---|---|
| 所有 PDF 解析只在 worker 子行程執行，崩潰即重啟 | T1, T5 | partial | M |
| IPC 訊息以 schema 驗證、限制長度與逾時，主行程不信任 worker 輸出 | T2 | yes | S |
| worker 設記憶體／CPU 時間／頁數上限 | T5 | yes | S |
| 儲存一律暫存檔 + fsync + 原子取代，並以 crash injection 驗證 | T3, T10 | yes | M |
| 模式 B 儲存後以文字擷取與運算子掃描驗證舊內容已移除 | T4 | yes | S |
| 相依與 Actions 雜湊／SHA 鎖定、冷卻期、升級走 ADR 與完整回歸 | T6, T7 | partial | S |
| 發佈產物附 SHA-256 並經獨立管道傳遞；正式散布再加簽章 | T8 | partial | S |
| 產品碼禁止網路模組 + 實機零出站監測 | T7 | partial | S |
| fixture 只用合成內容、開啟 secret scanning、日誌去識別 | T9 | partial | S |
| 套用編輯失敗回滾（P3 已完成：以開啟自的位元組回滾） | T11 | partial | S |
| 結構樹 /ParentTree 與 /K 交叉核對，不一致即拒絕標記 PDF 編輯 | T4 | partial | S |
| 另存改用 `destination_token`，由主行程解析實際路徑並負責取代（P3 已完成；worker 仍寫暫存檔） | T10, T2 | partial | M |
| 不覆寫時以不取代既有檔的 rename（POSIX link＋unlink、Windows os.rename）；覆寫時保留原權限 | T10 | yes | S |
| 草稿 JSON 結構驗證、主行程以 OSError → SAVE_FAILED 包裝且不含路徑（P3 triage f001、f010） | T13, T9 | partial | S |
| 附屬輸出預設不含原文，或明確提示含原文 | T13 | yes | S |
| 啟動清除只刪超過 10 分鐘的暫存檔；紀錄檔讀改寫加鎖（P7 已完成，P4 U10） | T3, T14 | yes | S |
