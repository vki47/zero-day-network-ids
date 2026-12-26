[CmdletBinding()]
param(
    [ValidateSet('Scores', 'Replay', 'Refit', 'FromRaw')]
    [string]$Mode = 'Scores',
    [string]$PythonExecutable
)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    function Invoke-Step([string]$File) {
        & "$PSScriptRoot/run_python.ps1" -PythonExecutable $PythonExecutable -PythonArguments @($File)
    }
    $baseChecks = @('check_method', 'verify_checkpoints', 'analyze_benchmark', 'audit_graph_context')
    if ($Mode -eq 'Replay') {
        Invoke-Step 'verify_package.py'
        foreach ($step in $baseChecks + @('verify_revision', 'verify_shortcuts')) {
            Invoke-Step "src/$step.py"
        }
    }
    if ($Mode -eq 'FromRaw') {
        foreach ($step in @('fetch_dataset', 'audit_data', 'prepare', 'run_benchmark') + $baseChecks +
            @('revision_experiments', 'revision_split_sensitivity', 'revision_external',
              'revision_shortcut_stumps', 'verify_revision', 'verify_shortcuts')) {
            Invoke-Step "src/$step.py"
        }
    }
    if ($Mode -in @('Refit', 'FromRaw')) {
        foreach ($step in @('followup_source', 'followup_transfer', 'followup_v3')) {
            Invoke-Step "src/$step.py"
        }
    }
    Invoke-Step 'src/verify_followup.py'
} finally {
    Pop-Location
}
