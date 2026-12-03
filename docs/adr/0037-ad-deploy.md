# ADR-0037：AD 派送（全機安裝、派送腳本）與顯示名稱

- 狀態：已接受（2026-12-03，工程師要求「希望這個執行檔容易派送」「用 AD 派送」；
  選擇：GPO 電腦開機指令碼、派送的電腦預設關閉自動檢查更新、不設預設 PDF 程式只加右鍵選單；
  另要求顯示名稱讓人看得出是 PDF 工具，採「LUMICAT PDF 編輯器」，不改品牌名稱）
- 日期：2026-12-03
- 決策者：工程師
- 修改：ADR-0025／ADR-0031 的「只做個人安裝（HKCU）」；ADR-0036 自動檢查更新的預設值（派送電腦預設關閉）

## 背景

GPO 電腦開機指令碼與多數派送工具以 SYSTEM 身分執行。原本的個人安裝會裝進 SYSTEM 自己的使用者資料夾，同仁登入後看不到。
GPO「軟體安裝」只接受 MSI；改做 MSI 要換安裝工具重做（WiX），維運成本高，不採用。

## 決策

1. **兩種安裝模式，同一個安裝檔**（Inno Setup `PrivilegesRequiredOverridesAllowed=commandline`）：
   - 雙擊或不帶參數：個人安裝，與先前相同（`%LOCALAPPDATA%\Programs\LUMICAT`、HKCU、免管理員）。
   - `/ALLUSERS`：全機安裝到 `C:\Program Files\LUMICAT`，右鍵選單、開啟方式與「預設應用程式」登錄寫 HKLM（`Root: HKA`）。
   - `UsePreviousPrivileges=no`：不依舊安裝自動切換模式（避免一般同仁雙擊時跳出 UAC）。
2. **一台電腦不出現兩套**：已全機安裝時，個人安裝在 `InitializeSetup` 拒絕並提示
   「此電腦已由資訊人員統一安裝 LUMICAT，如需更新請聯絡資訊人員。」（靜默安裝時不顯示對話框，結束代碼非 0）。
3. **派送標記**：全機安裝寫入 `HKLM\Software\LUMICAT` 的 `Managed=1`（DWORD），解除安裝時移除。
   LUMICAT 讀到標記時，「啟動時自動檢查更新」預設關閉；同仁自己打開後存進個人 `settings.json`，以同仁的選擇為準。
   這只是預設值，不是管理者強制（工程師 2026-12-03 選「不需強制停用」）。理由：更新由資訊人員統一派送；
   同仁自行下載個人版會被第 2 點擋下；機關共用出口 IP 也容易用完 GitHub 每小時 60 次的未登入查詢。
4. **派送腳本 `packaging/windows/deploy.ps1`**（GPO 電腦開機指令碼呼叫）：
   - 從共用資料夾找最新版安裝檔；已安裝同版或較新版就不動（不降版）。
   - 先複製到 `%ProgramData%\LUMICAT\staging`，以同資料夾的 `SHA256SUMS.txt` 核對**本機副本**再執行，避免核對後被調包。
   - 以 `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /ALLUSERS` 安裝；`-Uninstall` 撤除。
   - 紀錄寫 `%ProgramData%\LUMICAT\deploy.log`（只有檔名與版本）；結束代碼 0／2／3／4／5。
   - 腳本只用 ASCII（Windows PowerShell 5.1 以 ANSI 讀無 BOM 的腳本）。
5. **不設預設 PDF 程式**（工程師決定）：只加右鍵選單與「開啟方式」。需要時可另以 GPO「預設關聯設定檔」設定，不在本次範圍。
6. **顯示名稱「LUMICAT PDF 編輯器」**：開始功能表與桌面捷徑、「已安裝的應用程式」、「預設應用程式」、執行檔的檔案描述（「開啟方式」與工作管理員）、
   視窗標題；右鍵選單改為「用 LUMICAT 編輯 PDF」。品牌名稱、AppId、安裝資料夾、執行檔名、使用者資料夾都不變；升級時刪除舊名稱的捷徑。
   不改名為 LumiPDF：與既有商業產品 Lumin PDF 名稱過近，且 P13 改名成本高。

## 後果

- 已自行做過個人安裝的同仁，個人版留在各自的使用者資料夾（開機指令碼以電腦身分執行，看不到各使用者的安裝）；派送說明附自行移除方式。
- GPO 開機指令碼在開機時執行：派送新版只需換共用資料夾的安裝檔與 `SHA256SUMS.txt`，各電腦下次開機升級。
- CI（windows-latest，本機管理員）實際跑全機安裝、重跑略過、雜湊不符拒絕、擋個人安裝、撤除（`tests/integration/test_ad_deploy.py`）；
  網域電腦透過 GPO 的實際派送須在機關網域內驗證。
- 派送步驟見 `docs/release/ad-deploy.md`。
