"""P15-06：重新執行安裝檔＝原地升級——沿用上次安裝位置、不重複安裝、先清掉舊版程式庫。"""

from pathlib import Path

ISS = Path(__file__).resolve().parents[2] / "packaging" / "windows" / "lumicat.iss"


def _section(text: str, name: str) -> list[str]:
    body = text.split(f"[{name}]", 1)[1].split("\n[", 1)[0]
    return [line.strip() for line in body.splitlines() if line.strip() and not line.startswith(";")]


def test_upgrade_reuses_previous_folder_without_asking():
    setup = _section(ISS.read_text(encoding="ascii"), "Setup")
    assert "UsePreviousAppDir=yes" in setup  # 裝在非預設資料夾也裝回原處
    assert "DisableDirPage=auto" in setup  # 偵測到已安裝就不顯示選擇位置
    assert any(line.startswith("AppId=") for line in setup)  # 同一 AppId 才認得舊版


def test_upgrade_cleans_only_installer_owned_folders():
    every = _section(ISS.read_text(encoding="ascii"), "InstallDelete")
    lines = [x for x in every if not x.startswith("Type: files;")]  # 舊名捷徑（P16-06）另測
    assert all(x.endswith('.lnk"') for x in every if x.startswith("Type: files;"))
    names = sorted(line.split('Name: "', 1)[1].split('"', 1)[0] for line in lines)
    assert names == [r"{app}\_internal", r"{app}\licenses"]
    assert all(line.startswith("Type: filesandordirs;") for line in lines)
    # 只在資料夾裡已有 LUMICAT.exe（升級）時才清，首次裝到別人的資料夾不誤刪（P15 核對 低-7）
    assert all(line.endswith("; Check: LumicatInApp") for line in lines)
    text = ISS.read_text(encoding="ascii")
    body = text.split("function LumicatInApp(", 1)[1].split("\nend;", 1)[0]
    assert "FileExists(ExpandConstant('{app}\\LUMICAT.exe'))" in body
    # 不清整個安裝資料夾，也不碰使用者資料（草稿、設定在 {localappdata}\LUMICAT）
    assert not any('"{app}"' in line or "{app}\\*" in line or "localappdata" in line
                   for line in lines)  # fmt: skip
