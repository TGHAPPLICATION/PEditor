# LUMICAT AD 派送說明（給資訊人員，ADR-0037）

以 **GPO 電腦開機指令碼** 派送：電腦開機時以 SYSTEM 身分執行 `deploy.ps1`，把 LUMICAT 全機安裝到
`C:\Program Files\LUMICAT`，所有使用者都可使用，同仁不需管理員權限。同版已安裝就略過，不會每次開機重裝。

## 1. 準備共用資料夾

1. 建一個共用資料夾，例如 `\\<網域>\NETLOGON\LUMICAT` 或檔案伺服器上的 `\\fs01\deploy$\LUMICAT`。
2. **權限**：「Domain Computers」需要**讀取**權限（開機指令碼以電腦帳戶讀檔，只給使用者群組會讀不到）；
   只有資訊人員可寫入，避免安裝檔被替換。
3. 放入三個檔案（從 GitHub Releases 或 CI artifact `lumicat-Windows` 取得，同一版）：
   - `LUMICAT-<版本>-windows-x64-setup.exe`
   - `SHA256SUMS.txt`（腳本會用它核對安裝檔，雜湊不符就不安裝）
   - `deploy.ps1`（repo 的 `packaging/windows/deploy.ps1`）

> 雜湊檔與安裝檔放在同一個資料夾，只能防止傳輸中損毀或他人誤放檔案；若共用資料夾的寫入權限被取得，兩者可一起被換掉。
> 寫入權限請只給資訊人員。

## 2. 設定 GPO

1. 群組原則管理 → 在目標電腦所在的 OU 建立或編輯 GPO。
2. 電腦設定 → 原則 → Windows 設定 → 指令碼（啟動/關機）→ **啟動** → 內容。
3. 在「指令碼」索引標籤（不是「PowerShell 指令碼」索引標籤）按「新增」：
   - 指令碼名稱：`%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe`
   - 指令碼參數：
     ```
     -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "\\fs01\deploy$\LUMICAT\deploy.ps1" -Source "\\fs01\deploy$\LUMICAT"
     ```
4. 建議同時啟用：電腦設定 → 系統管理範本 → 系統 → 登入 →「電腦啟動及登入時，一律等候網路」，確保開機時共用資料夾已可存取。
5. 先套用到測試 OU 的一兩台電腦，重新開機後確認（見第 4 節），再擴大範圍。

## 3. 升級與撤除

- **升級**：把共用資料夾的安裝檔與 `SHA256SUMS.txt` 換成新版（舊版安裝檔可刪除；資料夾有多個版本時腳本取最新版）。各電腦下次開機自動升級，不降版。
- **撤除**：把 GPO 的指令碼參數改為 `-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "\\...\deploy.ps1" -Uninstall`，
  各電腦下次開機移除；全部移除後再停用 GPO。
- 手動在單台電腦操作（以系統管理員身分開 PowerShell）：
  ```powershell
  powershell -ExecutionPolicy Bypass -File \\fs01\deploy$\LUMICAT\deploy.ps1 -Source \\fs01\deploy$\LUMICAT
  powershell -ExecutionPolicy Bypass -File \\fs01\deploy$\LUMICAT\deploy.ps1 -Uninstall
  ```
- 不用腳本、直接以安裝檔全機安裝：`LUMICAT-<版本>-windows-x64-setup.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /ALLUSERS`

## 4. 確認結果

- 紀錄：每台電腦的 `C:\ProgramData\LUMICAT\deploy.log`，每次執行一行，例如
  `2026-12-10T08:31:02+08:00 PC-0123 install: none -> 0.1.0`、`... install: up to date (0.1.0)`。
  安裝程式本身的詳細紀錄在同資料夾的 `setup.log`。
- 已安裝版本：「設定 → 應用程式 → 已安裝的應用程式」顯示「LUMICAT PDF 編輯器 <版本>」；
  或登錄 `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{C1D285B1-CE4F-4431-A669-F12FEB8E0D91}_is1` 的 `DisplayVersion`
  （其他派送工具的偵測規則也可用這個值）。
- 結束代碼：

| 代碼 | 意義 |
| --- | --- |
| 0 | 完成（已安裝、已升級、已是最新、已移除、本來就沒裝） |
| 2 | 不是以系統管理員或 SYSTEM 執行 |
| 3 | 共用資料夾讀不到，或裡面沒有安裝檔 |
| 4 | 沒有 `SHA256SUMS.txt`、沒有該安裝檔的雜湊，或雜湊不符 |
| 5 | 安裝或解除安裝失敗（詳見 `setup.log`） |

## 5. 派送後的行為

- 開始功能表：「LUMICAT PDF 編輯器」；PDF 右鍵：「用 LUMICAT 編輯 PDF」（Windows 11 在「顯示更多選項」或「開啟方式」）。
  不會改變同仁的預設 PDF 程式。
- **自動檢查更新預設關閉**（由資訊人員統一升級）。同仁仍可在「說明」選單手動檢查，或自行打開自動檢查。
- 同仁若自行執行安裝檔，會看到「此電腦已由資訊人員統一安裝 LUMICAT，如需更新請聯絡資訊人員。」，不會裝出第二套。
- 草稿、設定存在各使用者的 `%LOCALAPPDATA%\LUMICAT`，升級與移除都不會刪除。

## 6. 已知限制

- 派送前已自行做個人安裝的同仁，個人版會留著（開機指令碼看不到各使用者的安裝）。請同仁在「已安裝的應用程式」移除
  **安裝位置在使用者資料夾**的那一筆；或先請同仁自行移除再派送。
- 開機指令碼在開機時才執行；筆電若長時間不重新開機，會晚一點升級。
- 安裝檔未簽章。若機關使用 AppLocker 等白名單，可用 `SHA256SUMS.txt` 的雜湊或 `C:\Program Files\LUMICAT\` 路徑規則允許。
- 本文件的流程已在 GitHub Actions 的 Windows 建置機（本機管理員）實際執行；網域環境的 GPO 派送須在機關內實測確認。
