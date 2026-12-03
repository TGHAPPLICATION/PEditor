; LUMICAT Windows installer (Inno Setup 6; ADR-0025). Built by packaging/build_release.py:
;   ISCC.exe /DAppVersion=<ver> /DSourceDir=<dist\LUMICAT> /DOutputDir=<build\release> lumicat.iss
; Per-user install by default (no admin rights). With /ALLUSERS (ADR-0037, AD deployment) it
; installs for all users under Program Files with HKLM keys and a "Managed" marker. Uninstall
; removes the program files only; each user's recovery drafts, settings and temp-file registry
; under %LOCALAPPDATA%\LUMICAT are left in place (docs/release/install.md, draft cleanup).
; Unsigned test build: not an official deployment (spec P8).
; Explorer integration (ADR-0031): right-click verb (HKA = HKCU per-user, HKLM all users) and an "Open with" entry
; for .pdf; the default PDF app is NOT changed. All keys are removed on uninstall.
; This file is ASCII-only. Chinese UI strings are built in [Code] from Unicode code points
; (#$XXXX), so they do not depend on how the script file is decoded (ADR-0031 section 5).

#ifndef AppVersion
  #error AppVersion is required
#endif
#ifndef SourceDir
  #error SourceDir is required
#endif
#ifndef OutputDir
  #define OutputDir "."
#endif

[Setup]
; New AppId for the LUMICAT name (ADR-0034); PEditor test installs are uninstalled separately
AppId={{C1D285B1-CE4F-4431-A669-F12FEB8E0D91}
AppName=LUMICAT
AppVersion={#AppVersion}
AppPublisher=LUMICAT project (AGPL-3.0)
; {autopf} is %LOCALAPPDATA%\Programs per-user (same folder as before) and Program Files with
; /ALLUSERS (ADR-0037)
DefaultDirName={autopf}\LUMICAT
; Upgrade in place (P15-06): reuse the folder of the previous install, wherever it is,
; and skip the folder page when a previous install is found, so no second copy is made
UsePreviousAppDir=yes
DisableDirPage=auto
DefaultGroupName=LUMICAT
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
; AD deployment (ADR-0037): /ALLUSERS installs for all users; double-click stays per-user.
; Do not switch mode silently from a previous install: a per-user setup on a machine that
; already has the all-users install is refused in InitializeSetup instead (P16-02).
PrivilegesRequiredOverridesAllowed=commandline
UsePreviousPrivileges=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#OutputDir}
OutputBaseFilename=LUMICAT-{#AppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
LicenseFile={#SourceDir}\LICENSE
; Shown as "LUMICAT PDF editor <ver>" in Chinese (P16-06)
UninstallDisplayName={code:DisplayName} {#AppVersion}
WizardStyle=modern
; Relative to this script (packaging\windows)
SetupIconFile=..\icons\lumicat.ico
UninstallDisplayIcon={app}\LUMICAT.exe
ChangesAssociations=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[InstallDelete]
; Clean upgrade (P15-06): remove only folders this installer owns before copying the new
; build, so files dropped from a newer version do not linger. Never the whole {app}: the
; user may have chosen a folder that holds other files. User data lives in
; {localappdata}\LUMICAT, outside {app}, and is kept. Only when {app} already holds LUMICAT.exe,
; so a first install into a folder that has another program's _internal leaves it alone.
Type: filesandordirs; Name: "{app}\_internal"; Check: LumicatInApp
Type: filesandordirs; Name: "{app}\licenses"; Check: LumicatInApp
; Shortcuts were named "LUMICAT" before P16-06
Type: files; Name: "{autoprograms}\LUMICAT.lnk"
Type: files; Name: "{autodesktop}\LUMICAT.lnk"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Named "LUMICAT PDF editor" in Chinese so Windows search for "PDF" finds it (P16-06)
Name: "{autoprograms}\{code:DisplayName}"; Filename: "{app}\LUMICAT.exe"
Name: "{autodesktop}\{code:DisplayName}"; Filename: "{app}\LUMICAT.exe"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Run]
Filename: "{app}\LUMICAT.exe"; Description: "{cm:LaunchProgram,LUMICAT}"; Flags: nowait postinstall skipifsilent
; Optional, unchecked: open Windows "Default apps" for LUMICAT so the user picks it for .pdf
; (Windows does not let installers set the default themselves; ADR-0031 section 6)
Filename: "ms-settings:defaultapps?registeredAppUser=LUMICAT"; Description: "{code:DefaultAppCaption}"; Flags: shellexec nowait postinstall skipifsilent unchecked; Check: not IsAdminInstallMode
Filename: "ms-settings:defaultapps?registeredAppMachine=LUMICAT"; Description: "{code:DefaultAppCaption}"; Flags: shellexec nowait postinstall skipifsilent unchecked; Check: IsAdminInstallMode

[Registry]
; Right-click verb on .pdf (Windows 10 menu; Windows 11 under "Show more options")
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\LUMICAT"; ValueType: string; ValueName: ""; ValueData: "{code:OpenVerbCaption}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\LUMICAT"; ValueType: string; ValueName: "Icon"; ValueData: """{app}\LUMICAT.exe"",0"
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.pdf\shell\LUMICAT\command"; ValueType: string; ValueName: ""; ValueData: """{app}\LUMICAT.exe"" ""%1"""
; "Open with" list (Windows 11 top-level menu); does not become the default app
Root: HKA; Subkey: "Software\Classes\LUMICAT.pdf"; ValueType: string; ValueName: ""; ValueData: "PDF (LUMICAT)"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\LUMICAT.pdf\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\LUMICAT.exe"",0"
Root: HKA; Subkey: "Software\Classes\LUMICAT.pdf\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\LUMICAT.exe"" ""%1"""
Root: HKA; Subkey: "Software\Classes\.pdf\OpenWithProgids"; ValueType: string; ValueName: "LUMICAT.pdf"; ValueData: ""; Flags: uninsdeletevalue
; Registered application (lets Windows "Default apps" list LUMICAT for .pdf)
Root: HKA; Subkey: "Software\LUMICAT"; Flags: uninsdeletekeyifempty
Root: HKA; Subkey: "Software\LUMICAT\Capabilities"; ValueType: string; ValueName: "ApplicationName"; ValueData: "{code:DisplayName}"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\LUMICAT\Capabilities"; ValueType: string; ValueName: "ApplicationDescription"; ValueData: "Offline PDF text editor"
Root: HKA; Subkey: "Software\LUMICAT\Capabilities\FileAssociations"; ValueType: string; ValueName: ".pdf"; ValueData: "LUMICAT.pdf"
Root: HKA; Subkey: "Software\RegisteredApplications"; ValueType: string; ValueName: "LUMICAT"; ValueData: "Software\LUMICAT\Capabilities"; Flags: uninsdeletevalue
; All-users (AD) install marker: LUMICAT then defaults "check for updates at startup" to off;
; each user can still turn it on (ADR-0037, P16-03)
Root: HKLM; Subkey: "Software\LUMICAT"; ValueType: dword; ValueName: "Managed"; ValueData: "1"; Flags: uninsdeletevalue; Check: IsAdminInstallMode

[LangOptions]
; The English wizard font may lack CJK glyphs on some systems; this one has them (ADR-0031 section 5)
DialogFontName=Microsoft JhengHei UI

[Code]
function LumicatInApp(): Boolean;
begin
  // P15-06: clean upgrade only over an existing LUMICAT install
  Result := FileExists(ExpandConstant('{app}\LUMICAT.exe'));
end;

function DefaultAppCaption(Param: String): String;
begin
  // Caption of the optional last-page checkbox
  Result := #$8A2D + #$5B9A + ' LUMICAT ' + #$70BA + ' PDF ' + #$9810 + #$8A2D + #$7A0B + #$5F0F + #$FF08 + #$958B + #$555F + ' Windows ' + #$8A2D + #$5B9A + #$FF09;
end;

function OpenVerbCaption(Param: String): String;
begin
  // Right-click menu label for .pdf: "Edit PDF with LUMICAT" (P16-06)
  Result := #$7528 + ' LUMICAT ' + #$7DE8 + #$8F2F + ' PDF';
end;

function DisplayName(Param: String): String;
begin
  // "LUMICAT PDF editor": shortcuts, installed-apps list, Default apps (P16-06)
  Result := 'LUMICAT PDF ' + #$7DE8 + #$8F2F + #$5668;
end;

function ManagedCaption(): String;
begin
  // "This computer already has LUMICAT installed for all users by IT; please contact IT to update."
  Result := #$6B64 + #$96FB + #$8166 + #$5DF2 + #$7531 + #$8CC7 + #$8A0A + #$4EBA + #$54E1 + #$7D71 + #$4E00 + #$5B89 + #$88DD + ' LUMICAT' + #$FF0C + #$5982 + #$9700 + #$66F4 + #$65B0 + #$8ACB + #$806F + #$7D61 + #$8CC7 + #$8A0A + #$4EBA + #$54E1 + #$3002;
end;

function AllUsersInstalled(): Boolean;
var
  Key: String;
begin
  Key := 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{C1D285B1-CE4F-4431-A669-F12FEB8E0D91}_is1';
  Result := RegKeyExists(HKLM64, Key) or RegKeyExists(HKLM32, Key);
end;

function InitializeSetup(): Boolean;
begin
  // P16-02: no second, per-user copy on a machine that IT installed for all users
  Result := True;
  if (not IsAdminInstallMode) and AllUsersInstalled() then
  begin
    SuppressibleMsgBox(ManagedCaption(), mbInformation, MB_OK, IDOK);
    Result := False;
  end;
end;
