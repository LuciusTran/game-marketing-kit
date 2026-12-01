# One-line installer for Windows (PowerShell 5.1+):
#
#   irm https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.ps1 | iex
#
# With a Unity project (and/or a fixed delivery folder), set variables first:
#
#   $env:GMK_UNITY_PROJECT = "D:\Projects\MyGame"; $env:GMK_DELIVERY_ROOT = "D:\Marketing_Game"
#   irm https://gitlab.com/dauthangx/dreamy-auto-creative/-/raw/main/install.ps1 | iex
#
# Downloads (or updates) the kit in $env:GMK_DIR (default %USERPROFILE%\game-marketing-kit), installs Python with
# winget when missing, and runs bootstrap.py --all, which installs Pillow, numpy, ffmpeg and Claude Code when
# missing, installs the skills, prepares the delivery folder and prepares the Unity project.
$ErrorActionPreference = 'Stop'
$Repo = 'https://gitlab.com/dauthangx/dreamy-auto-creative'
$Dir = if ($env:GMK_DIR) { $env:GMK_DIR } else { Join-Path $HOME 'game-marketing-kit' }

function Say($msg) { Write-Host "==> $msg" -ForegroundColor Cyan }

function Find-Python {
    foreach ($cmd in @(@('py', '-3'), @('python'), @('python3'))) {
        if (Get-Command $cmd[0] -ErrorAction SilentlyContinue) {
            $args_ = @($cmd | Select-Object -Skip 1) + @('-c', 'import sys; sys.exit(sys.version_info < (3, 10))')
            & $cmd[0] @args_ 2>$null
            if ($LASTEXITCODE -eq 0) { return , $cmd }
        }
    }
    return $null
}

function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

$py = Find-Python
if (-not $py) {
    Say 'Python 3.10+ not found, installing with winget'
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw 'winget is not available. Install Python 3.10+ from https://www.python.org/downloads/ and run this again.'
    }
    winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements
    Update-Path
    $py = Find-Python
    if (-not $py) { throw 'Python was installed; open a new PowerShell window and run this again.' }
}

if (Test-Path (Join-Path $Dir '.git')) {
    Say "Updating $Dir"
    git -C $Dir pull --ff-only
} elseif ((Get-Command git -ErrorAction SilentlyContinue) -and -not (Test-Path $Dir)) {
    Say "Cloning into $Dir"
    git clone --depth 1 "$Repo.git" $Dir
} else {
    if ((Test-Path $Dir) -and -not (Test-Path (Join-Path $Dir 'bootstrap.py'))) {
        throw "$Dir exists and is not the kit; set `$env:GMK_DIR to another folder."
    }
    Say "Downloading into $Dir"
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ([Guid]::NewGuid())
    New-Item -ItemType Directory $tmp | Out-Null
    $zip = Join-Path $tmp 'kit.zip'
    Invoke-WebRequest "$Repo/-/archive/main/dreamy-auto-creative-main.zip" -OutFile $zip -UseBasicParsing
    Expand-Archive $zip -DestinationPath $tmp
    if (Test-Path $Dir) { Remove-Item $Dir -Recurse -Force }
    Move-Item (Join-Path $tmp 'dreamy-auto-creative-main') $Dir
    Remove-Item $tmp -Recurse -Force
}

$bootArgs = @(Join-Path $Dir 'bootstrap.py') + '--all'
if ($env:GMK_UNITY_PROJECT) { foreach ($p in $env:GMK_UNITY_PROJECT -split ';') { if ($p) { $bootArgs += @('--unity-project', $p) } } }
if ($env:GMK_DELIVERY_ROOT) { $bootArgs += @('--delivery-root', $env:GMK_DELIVERY_ROOT) }

Say 'Running bootstrap'
$pyArgs = @($py | Select-Object -Skip 1) + $bootArgs
& $py[0] @pyArgs
Update-Path
