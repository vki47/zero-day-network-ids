[CmdletBinding()]
param(
    [string]$PythonExecutable,
    [string]$TectonicExecutable = 'tectonic',
    [switch]$VerifyOnly
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Invoke-RevisionPython([string]$Script) {
    & "$PSScriptRoot/run_python.ps1" -PythonExecutable $PythonExecutable -PythonArguments @("src/$Script.py")
    if (-not $?) { throw "Revision step failed: $Script" }
}
foreach ($step in @('check_environment', 'check_method', 'verify_checkpoints', 'analyze_benchmark', 'audit_graph_context')) {
    Invoke-RevisionPython $step
}
if (-not $VerifyOnly) {
    foreach ($step in @('revision_experiments', 'revision_split_sensitivity', 'revision_external', 'revision_shortcut_stumps')) {
        Invoke-RevisionPython $step
    }
}
Invoke-RevisionPython 'verify_revision'
Invoke-RevisionPython 'verify_shortcuts'
Invoke-RevisionPython 'build_revision_paper'
Push-Location -LiteralPath "$PSScriptRoot/paper/Revision_20261208"
try {
    & $TectonicExecutable 'Revised_IEEE_Paper.tex' --keep-logs
    if ($LASTEXITCODE -ne 0) { throw 'IEEE manuscript compilation failed.' }
} finally {
    Pop-Location
}
Invoke-RevisionPython 'check_revision_paper'
Write-Host 'Revision experiments verified and IEEE PDF rebuilt. Inspect the rendered PDF before submission.'
