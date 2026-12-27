# install.ps1 - daddyshome installer
# Run from the cloned repo: powershell -ExecutionPolicy Bypass -File .\install.ps1
# Keep this file ASCII: Windows PowerShell 5.1 misreads other characters.

$ErrorActionPreference = "Stop"

$SrcDir    = Join-Path $PSScriptRoot "src"
$ServerPy  = Join-Path $SrcDir "server.py"
$SkillsDir = Join-Path $env:USERPROFILE ".claude\skills\daddyshome"

function Write-Step($msg) { Write-Host "`n>> $msg" -ForegroundColor Cyan }
function Write-OK($msg)   { Write-Host "   OK: $msg" -ForegroundColor Green }
function Write-Fail($msg) { Write-Host "   FAIL: $msg" -ForegroundColor Red; exit 1 }

Write-Step "Checking requirements"
foreach ($cmd in @("python", "claude")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        Write-Fail "'$cmd' was not found. Install it, open a new terminal, then re-run."
    }
}
if (-not (Test-Path $ServerPy)) {
    Write-Fail "src\server.py is missing. Run: copy src\server.template.py src\server.py, fill in your details, then re-run."
}
python -c "import sys; sys.exit(sys.version_info < (3, 10))"
if ($LASTEXITCODE -ne 0) { Write-Fail "Python 3.10 or newer is needed" }
Write-OK "python, claude and src\server.py found"

Write-Step "Installing Python dependencies"
python -m pip install "mcp>=1.0,<2" --quiet
if ($LASTEXITCODE -ne 0) { Write-Fail "pip could not install mcp" }
Write-OK "mcp installed"

Write-Step "Checking that the server loads"
python -c "import sys; sys.path.insert(0, sys.argv[1]); import server" $SrcDir
if ($LASTEXITCODE -ne 0) { Write-Fail "src\server.py does not load, see the error above" }
Write-OK "Server loads"

Write-Step "Registering with Claude Code"
# Register the same Python that has mcp installed. Remove first, so a re-run updates the path.
$PythonExe = python -c "import sys; print(sys.executable)"
cmd /c "claude mcp remove --scope user daddyshome >nul 2>&1"
claude mcp add --scope user daddyshome $PythonExe $ServerPy
if ($LASTEXITCODE -ne 0) { Write-Fail "claude mcp add failed" }
Write-OK "Registered for all projects"

Write-Step "Installing the skill"
New-Item -ItemType Directory -Path $SkillsDir -Force | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot "skill\*") -Destination $SkillsDir -Recurse -Force
Write-OK "Skill installed to $SkillsDir"

Write-Host "`nInstallation complete. Keep this folder: Claude Code runs the server from here." -ForegroundColor Magenta
Write-Host "Restart Claude Code, open a project and type: daddyshome"
