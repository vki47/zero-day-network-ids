param(
    [string]$PythonExecutable,
    [switch]$CheckEnvironment
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Invoke-ProjectPython {
    & "$PSScriptRoot/run_python.ps1" -PythonExecutable $PythonExecutable -PythonArguments $args
}
if (-not $CheckEnvironment) {
    Write-Host 'Reproduction updates generated files in this folder. Use a copied folder to preserve delivered outputs.'
    Invoke-ProjectPython -m pip install -r requirements.txt
}
Invoke-ProjectPython src/check_environment.py
if ($CheckEnvironment) { return }
if (-not (Test-Path -LiteralPath 'data/raw')) { New-Item -ItemType Directory data/raw | Out-Null }
foreach ($script in @('fetch_dataset', 'audit_data', 'prepare', 'check_method', 'run_benchmark', 'verify_checkpoints', 'analyze_benchmark', 'audit_graph_context', 'build_manuscript')) {
    Invoke-ProjectPython "src/$script.py"
}
