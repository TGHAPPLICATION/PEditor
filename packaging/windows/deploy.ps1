<#
LUMICAT AD deployment script (ADR-0037). Intended as a GPO *computer startup script*
(runs as SYSTEM). Installs or upgrades LUMICAT for all users under Program Files.

  powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File deploy.ps1 -Source \\server\share\LUMICAT
  powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File deploy.ps1 -Uninstall

-Source is a folder holding LUMICAT-<x.y.z>-windows-x64-setup.exe and SHA256SUMS.txt
(both from the same release). The newest installer in the folder is used. It is copied to
%ProgramData%\LUMICAT\staging first and its SHA-256 is checked on that local copy, so the file
that runs is the file that was checked. Same or newer version already installed: nothing to do.

Log: %ProgramData%\LUMICAT\deploy.log (one line per run; file names only, no full paths).
Exit codes: 0 ok (installed, upgraded, up to date, uninstalled, nothing to uninstall)
            2 not running as administrator/SYSTEM
            3 no installer in -Source, or -Source unreadable
            4 SHA256SUMS.txt missing, or no line for the installer, or hash mismatch
            5 installer or uninstaller failed (its exit code is logged)
This file is ASCII-only: Windows PowerShell 5.1 reads BOM-less scripts in the ANSI code page.
#>
[CmdletBinding()]
param(
    [string]$Source,
    [switch]$Uninstall,
    [string]$DataDir = (Join-Path $env:ProgramData 'LUMICAT')
)

$ErrorActionPreference = 'Stop'
$AppKey = 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\{C1D285B1-CE4F-4431-A669-F12FEB8E0D91}_is1'
$Pattern = '^LUMICAT-(\d{1,4})\.(\d{1,4})\.(\d{1,4})-windows-x64-setup\.exe$'

function Write-Log([string]$Message) {
    $line = '{0} {1} {2}' -f (Get-Date -Format 'yyyy-MM-ddTHH:mm:ssK'), $env:COMPUTERNAME, $Message
    try {
        New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
        Add-Content -Path (Join-Path $DataDir 'deploy.log') -Value $line -Encoding ASCII
    } catch { }
    # Write-Host, not Write-Output: a function's output would become part of its return value
    Write-Host $line
}

function Get-Installed {
    # 64-bit registry view regardless of which PowerShell runs this script
    $hklm = [Microsoft.Win32.RegistryKey]::OpenBaseKey('LocalMachine', 'Registry64')
    $key = $hklm.OpenSubKey($AppKey)
    if ($null -eq $key) { return $null }
    try {
        return [pscustomobject]@{
            Version   = [string]$key.GetValue('DisplayVersion')
            Uninstall = [string]$key.GetValue('UninstallString')
        }
    } finally { $key.Close() }
}

function Get-Sha256([string]$Path) {
    # .NET directly, not Get-FileHash: that cmdlet is auto-loaded from a module and fails when
    # PSModulePath points at PowerShell 7 modules (seen on CI); fewer moving parts at startup
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $stream = [System.IO.File]::OpenRead($Path)
    try {
        return ([System.BitConverter]::ToString($sha.ComputeHash($stream)) -replace '-', '').ToLowerInvariant()
    } finally { $stream.Dispose(); $sha.Dispose() }
}

function ConvertTo-Version([string]$Text) {
    $v = $null
    if ([version]::TryParse($Text, [ref]$v)) { return $v }
    return $null
}

function Invoke-Uninstall {
    $installed = Get-Installed
    if ($null -eq $installed) { Write-Log 'uninstall: not installed'; return 0 }
    $exe = $installed.Uninstall.Trim('"')
    if (-not (Test-Path -LiteralPath $exe)) { Write-Log 'uninstall: uninstaller missing'; return 5 }
    $p = Start-Process -FilePath $exe -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART' -Wait -PassThru
    # The Inno uninstaller hands off to a temporary copy; wait until its registry entry is gone
    for ($i = 0; $i -lt 120 -and $null -ne (Get-Installed); $i++) { Start-Sleep -Milliseconds 500 }
    if ($p.ExitCode -ne 0 -or $null -ne (Get-Installed)) {
        Write-Log ('uninstall: failed (exit {0})' -f $p.ExitCode); return 5
    }
    Write-Log ('uninstall: removed {0}' -f $installed.Version); return 0
}

function Invoke-Install {
    if (-not $Source) { Write-Log 'install: -Source is required'; return 3 }
    try {
        $candidates = Get-ChildItem -LiteralPath $Source -File | Where-Object { $_.Name -match $Pattern }
    } catch { Write-Log 'install: source folder unreadable'; return 3 }
    $best = $candidates | Sort-Object { ConvertTo-Version (($_.Name -replace $Pattern, '$1.$2.$3')) } |
        Select-Object -Last 1
    if ($null -eq $best) { Write-Log 'install: no installer in source folder'; return 3 }
    $target = ConvertTo-Version ($best.Name -replace $Pattern, '$1.$2.$3')

    $installed = Get-Installed
    if ($null -ne $installed) {
        $current = ConvertTo-Version $installed.Version
        if ($null -ne $current -and $current -ge $target) {
            Write-Log ('install: up to date ({0})' -f $installed.Version); return 0
        }
    }

    $sums = Join-Path $Source 'SHA256SUMS.txt'
    if (-not (Test-Path -LiteralPath $sums)) { Write-Log 'install: SHA256SUMS.txt missing'; return 4 }
    $expected = $null
    foreach ($line in Get-Content -LiteralPath $sums) {
        if ($line -match ('^([0-9a-fA-F]{64})\s+\*?' + [regex]::Escape($best.Name) + '$')) {
            $expected = $Matches[1].ToLowerInvariant()
        }
    }
    if ($null -eq $expected) { Write-Log ('install: no checksum for {0}' -f $best.Name); return 4 }

    $staging = Join-Path $DataDir 'staging'
    New-Item -ItemType Directory -Force -Path $staging | Out-Null
    Get-ChildItem -LiteralPath $staging -File -ErrorAction SilentlyContinue | Remove-Item -Force
    $local = Join-Path $staging $best.Name
    Copy-Item -LiteralPath $best.FullName -Destination $local -Force
    $actual = Get-Sha256 $local
    if ($actual -ne $expected) {
        Remove-Item -LiteralPath $local -Force
        Write-Log ('install: checksum mismatch for {0}' -f $best.Name); return 4
    }

    $log = Join-Path $DataDir 'setup.log'
    $arguments = '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/ALLUSERS', ('/LOG="{0}"' -f $log)
    $p = Start-Process -FilePath $local -ArgumentList $arguments -Wait -PassThru
    Remove-Item -LiteralPath $local -Force -ErrorAction SilentlyContinue
    $after = Get-Installed
    if ($p.ExitCode -ne 0 -or $null -eq $after -or (ConvertTo-Version $after.Version) -ne $target) {
        Write-Log ('install: setup failed for {0} (exit {1})' -f $best.Name, $p.ExitCode); return 5
    }
    $from = if ($null -ne $installed) { $installed.Version } else { 'none' }
    Write-Log ('install: {0} -> {1}' -f $from, $after.Version); return 0
}

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Log 'deploy: must run as administrator or SYSTEM (GPO computer startup script)'
    exit 2
}

try {
    if ($Uninstall) { $code = Invoke-Uninstall } else { $code = Invoke-Install }
} catch {
    $detail = $_.Exception.GetType().Name
    if ($_.Exception -is [System.Management.Automation.CommandNotFoundException]) {
        $detail += ' ' + $_.CategoryInfo.TargetName  # a command name, never a document path
    }
    Write-Log ('deploy: unexpected error: {0}' -f $detail)
    $code = 5
}
exit $code
