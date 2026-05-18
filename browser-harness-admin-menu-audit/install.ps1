$ErrorActionPreference = "Stop"
$src = $PSScriptRoot
$name = "browser-harness-admin-menu-audit"
$targets = @(
    Join-Path $env:USERPROFILE ".claude\skills\$name"
    Join-Path $env:USERPROFILE ".codex\skills\$name"
)
foreach ($dest in $targets) {
    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
    Copy-Item -Recurse -Force $src $dest
    Write-Host "Installed -> $dest"
}
Write-Host ""
Write-Host "Next: copy browser-harness.audit.json.example to your project root as browser-harness.audit.json"
