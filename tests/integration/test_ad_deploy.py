"""P16（ADR-0037）：在 CI Windows（本機管理員）實際執行派送腳本與全機安裝。
只在 LUMICAT_DEPLOY_TEST=1 時執行（release job 建好安裝檔之後）；會安裝並解除安裝 LUMICAT。
這是 CI 證據，不是網域電腦以 GPO 派送的實機證據。"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RELEASE = ROOT / "build" / "release"
DEPLOY = ROOT / "packaging" / "windows" / "deploy.ps1"
APP_KEY = (
    r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    r"\{C1D285B1-CE4F-4431-A669-F12FEB8E0D91}_is1"
)

pytestmark = pytest.mark.skipif(
    os.environ.get("LUMICAT_DEPLOY_TEST") != "1" or sys.platform != "win32",
    reason="只在 CI Windows release job 實際安裝",
)


def _deploy(*args: str, data: Path) -> subprocess.CompletedProcess:
    command = ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
               "-File", str(DEPLOY), "-DataDir", str(data), *args]  # fmt: skip
    # GPO 開機指令碼沒有 PowerShell 7 的 PSModulePath；CI 步驟由 pwsh 啟動會繼承，先移除
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    return subprocess.run(command, capture_output=True, text=True, timeout=600, env=env)


def _hklm(key: str, name: str):
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key, 0,
                            winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as handle:  # fmt: skip
            return winreg.QueryValueEx(handle, name)[0]
    except OSError:
        return None


def _hkcu_installed() -> bool:
    import winreg

    try:
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, APP_KEY).Close()
    except OSError:
        return False
    return True


def test_gpo_startup_script_install_upgrade_guard_uninstall(tmp_path):
    from lumicat import __version__
    from lumicat.core import settings as user_settings

    setup = RELEASE / f"LUMICAT-{__version__}-windows-x64-setup.exe"
    assert setup.is_file(), "先執行 packaging/build_release.py"
    sums = (RELEASE / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    source = tmp_path / "share"
    source.mkdir()
    shutil.copy2(setup, source / setup.name)
    (source / "SHA256SUMS.txt").write_text(
        "\n".join(x for x in sums if x.endswith(setup.name)) + "\n", encoding="utf-8"
    )
    data = tmp_path / "ProgramData-LUMICAT"
    assert _hklm(APP_KEY, "DisplayVersion") is None, "CI 機器應尚未安裝"

    # 竄改的雜湊：拒絕、不安裝
    bad = tmp_path / "bad"
    bad.mkdir()
    shutil.copy2(setup, bad / setup.name)
    (bad / "SHA256SUMS.txt").write_text(f"{'0' * 64}  {setup.name}\n", encoding="utf-8")
    run = _deploy("-Source", str(bad), data=data)
    assert run.returncode == 4, run.stdout + run.stderr
    assert _hklm(APP_KEY, "DisplayVersion") is None

    # 首次派送：全機安裝到 Program Files、HKLM 右鍵選單、派送標記
    run = _deploy("-Source", str(source), data=data)
    assert run.returncode == 0, run.stdout + run.stderr
    assert _hklm(APP_KEY, "DisplayVersion") == __version__
    location = Path(_hklm(APP_KEY, "InstallLocation"))
    assert location == Path(os.environ["ProgramW6432"]) / "LUMICAT"
    exe = location / "LUMICAT.exe"
    assert exe.is_file()
    assert _hklm(r"SOFTWARE\LUMICAT", "Managed") == 1 and user_settings.managed_install()
    verb = r"SOFTWARE\Classes\SystemFileAssociations\.pdf\shell\LUMICAT"
    assert _hklm(verb, "") == "用 LUMICAT 編輯 PDF"
    assert _hklm(APP_KEY, "DisplayName") == f"LUMICAT PDF 編輯器 {__version__}"
    shortcut = Path(os.environ["ProgramData"]) / r"Microsoft\Windows\Start Menu\Programs"
    assert (shortcut / "LUMICAT PDF 編輯器.lnk").is_file()
    describe = subprocess.run(
        ["powershell.exe", "-NoProfile", "-Command",
         "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
         f" (Get-Item '{exe}').VersionInfo.FileDescription"],
        capture_output=True, text=True, encoding="utf-8", timeout=60)  # fmt: skip
    assert describe.stdout.strip() == "LUMICAT PDF 編輯器"
    smoke = subprocess.run([str(exe), "--smoke"], capture_output=True, timeout=120)
    assert smoke.returncode == 0
    assert "install: none -> " in (data / "deploy.log").read_text(encoding="ascii")

    # 每次開機都會執行：同版略過
    run = _deploy("-Source", str(source), data=data)
    assert run.returncode == 0 and "up to date" in run.stdout, run.stdout + run.stderr

    # 同仁自行執行安裝檔（個人安裝）：被擋下，不出現第二套
    per_user = subprocess.run([str(setup), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
                               "/CURRENTUSER"], timeout=300)  # fmt: skip
    assert per_user.returncode != 0
    assert not _hkcu_installed()

    # 撤除
    run = _deploy("-Uninstall", data=data)
    assert run.returncode == 0, run.stdout + run.stderr
    assert _hklm(APP_KEY, "DisplayVersion") is None
    assert _hklm(r"SOFTWARE\LUMICAT", "Managed") is None and not user_settings.managed_install()
    assert _hklm(verb, "") is None and not exe.exists()
    run = _deploy("-Uninstall", data=data)
    assert run.returncode == 0 and "not installed" in run.stdout
