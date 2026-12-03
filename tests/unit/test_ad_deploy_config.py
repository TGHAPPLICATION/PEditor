"""P16（ADR-0037）：AD 派送——全機安裝模式、避免兩套、派送標記、顯示名稱、派送腳本。
這裡檢查設定與腳本內容；實際安裝流程由 tests/integration/test_ad_deploy.py 在 CI Windows 執行。"""

import re
import sys
from pathlib import Path

from lumicat.core import settings as user_settings
from lumicat.ui import app as app_module

ROOT = Path(__file__).resolve().parents[2]
ISS = ROOT / "packaging" / "windows" / "lumicat.iss"
DEPLOY = ROOT / "packaging" / "windows" / "deploy.ps1"


def _text() -> str:
    return ISS.read_text(encoding="ascii")


def _section(name: str) -> list[str]:
    body = _text().split(f"[{name}]", 1)[1].split("\n[", 1)[0]
    return [line.strip() for line in body.splitlines() if line.strip() and not line.startswith(";")]


def _pascal(function: str) -> str:
    body = _text().split(f"function {function}(", 1)[1].split("Result :=", 1)[1].split(";", 1)[0]
    parts = re.findall(r"'([^']*)'|#\$([0-9A-Fa-f]{4})", body)
    return "".join(chunk if chunk else chr(int(code, 16)) for chunk, code in parts)


def test_all_users_mode_only_on_command_line():  # P16-01
    setup = _section("Setup")
    assert "PrivilegesRequired=lowest" in setup  # 雙擊仍是個人安裝、免管理員
    assert "PrivilegesRequiredOverridesAllowed=commandline" in setup  # /ALLUSERS
    assert "UsePreviousPrivileges=no" in setup  # 不因舊安裝自動切換模式（改由 P16-02 擋下）
    assert (
        "DefaultDirName={autopf}\\LUMICAT" in setup
    )  # 個人＝%LOCALAPPDATA%\Programs、全機＝Program Files
    registry = [line for line in _section("Registry") if line.startswith("Root:")]
    assert not any(line.startswith("Root: HKCU;") for line in registry)


def test_per_user_setup_refused_when_all_users_install_exists():  # P16-02
    code = _text().split("[Code]", 1)[1]
    init = code.split("function InitializeSetup(", 1)[1].split("\nend;", 1)[0]
    assert "(not IsAdminInstallMode) and AllUsersInstalled()" in init
    assert "Result := False" in init and "SuppressibleMsgBox(ManagedCaption()" in init
    key = (
        r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
        r"\{C1D285B1-CE4F-4431-A669-F12FEB8E0D91}_is1"
    )
    assert key in code and "RegKeyExists(HKLM64, Key)" in code
    appid = re.search(r"^AppId=\{(\{[0-9A-F-]+\})$", _text(), re.M).group(1)
    assert appid in key  # 與 AppId 一致，改 AppId 時這裡會失敗
    assert (
        _pascal("ManagedCaption") == "此電腦已由資訊人員統一安裝 LUMICAT，如需更新請聯絡資訊人員。"
    )


def test_managed_marker_written_only_for_all_users_install():  # P16-03
    lines = [line for line in _section("Registry") if '"Managed"' in line]
    assert len(lines) == 1
    line = lines[0]
    assert line.startswith('Root: HKLM; Subkey: "Software\\LUMICAT";')
    assert "ValueType: dword" in line and 'ValueData: "1"' in line
    assert "Check: IsAdminInstallMode" in line and "uninsdeletevalue" in line
    assert user_settings.MANAGED_KEY == "Software\\LUMICAT"


def test_managed_install_defaults_update_check_off(tmp_path):  # P16-03
    path = tmp_path / "settings.json"
    assert user_settings.load(path).auto_update_check is True
    assert user_settings.load(path, managed=True).auto_update_check is False
    path.write_text("{broken", encoding="utf-8")
    assert user_settings.load(path, managed=True).auto_update_check is False
    # 使用者自己打開後以使用者為準
    user_settings.save(path, user_settings.Settings(auto_update_check=True))
    assert user_settings.load(path, managed=True).auto_update_check is True
    if sys.platform != "win32":
        assert user_settings.managed_install() is False


def test_display_name_says_pdf_editor():  # P16-06（視窗標題見 tests/gui/test_brand.py）
    name = "LUMICAT PDF 編輯器"
    assert app_module.DISPLAY_NAME == name
    assert _pascal("DisplayName") == name
    assert "UninstallDisplayName={code:DisplayName} {#AppVersion}" in _section("Setup")
    icons = _section("Icons")
    assert icons and all(line.startswith('Name: "{auto') and "\\{code:DisplayName}\"" in line
                         for line in icons)  # fmt: skip
    old = _section("InstallDelete")  # 升級時移除舊名稱的捷徑
    assert 'Type: files; Name: "{autoprograms}\\LUMICAT.lnk"' in old
    assert 'Type: files; Name: "{autodesktop}\\LUMICAT.lnk"' in old
    assert any(
        '"ApplicationName"; ValueData: "{code:DisplayName}"' in x for x in _section("Registry")
    )


def test_exe_file_description(tmp_path):  # P16-06：「開啟方式」與工作管理員顯示的名稱
    sys.path.insert(0, str(ROOT / "packaging"))
    try:
        import build_release
    finally:
        sys.path.pop(0)
    target = build_release.version_file("1.2.3", tmp_path / "v.txt")
    assert target.read_bytes().isascii()

    class Node:
        def __init__(self, *args, **kwargs):
            self.args, self.kwargs = args, kwargs

    names = (
        "VSVersionInfo FixedFileInfo StringFileInfo StringTable StringStruct VarFileInfo VarStruct"
    )
    info = eval(target.read_text(encoding="ascii"), {n: Node for n in names.split()})  # noqa: S307
    assert info.kwargs["ffi"].kwargs["filevers"] == (1, 2, 3, 0)
    strings = dict(s.args for s in info.kwargs["kids"][0].args[0][0].args[1])
    assert strings["FileDescription"] == "LUMICAT PDF 編輯器"
    assert strings["ProductName"] == "LUMICAT" and strings["OriginalFilename"] == "LUMICAT.exe"


def test_default_apps_link_matches_install_mode():
    run = [line for line in _section("Run") if "ms-settings:defaultapps" in line]
    assert len(run) == 2
    user = next(x for x in run if "registeredAppUser=LUMICAT" in x)
    machine = next(x for x in run if "registeredAppMachine=LUMICAT" in x)
    assert user.endswith("Check: not IsAdminInstallMode") and machine.endswith(
        "Check: IsAdminInstallMode"
    )
    assert all("skipifsilent" in x and "unchecked" in x for x in run)


def test_deploy_script_contract():  # P16-04
    raw = DEPLOY.read_bytes()
    assert raw.isascii()  # Windows PowerShell 5.1 以 ANSI 讀無 BOM 的腳本
    text = raw.decode("ascii")
    assert "{C1D285B1-CE4F-4431-A669-F12FEB8E0D91}_is1" in text
    assert "'/ALLUSERS'" in text and "'/VERYSILENT'" in text and "'/SUPPRESSMSGBOXES'" in text
    install = text.split("function Invoke-Install", 1)[1]
    # 先複製到本機、核對本機副本的雜湊，再執行同一個本機副本
    copy, check, run = (install.index(s) for s in ("Copy-Item", "Get-FileHash -LiteralPath $local",
                                                  "Start-Process -FilePath $local"))  # fmt: skip
    assert copy < check < run
    assert "$current -ge $target" in install  # 同版或較新就不動（不降版）
    log = text.split("function Write-Log", 1)[1].split("\n}", 1)[0]
    code_lines = [x for x in log.splitlines() if not x.strip().startswith("#")]
    assert not any("Write-Output" in x for x in code_lines)  # 不污染函式回傳值
    for code in ("exit 2", "return 3", "return 4", "return 5"):
        assert code in text
