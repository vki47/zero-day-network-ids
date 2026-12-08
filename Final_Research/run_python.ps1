[CmdletBinding(PositionalBinding = $false)]
param(
    [string]$PythonExecutable,
    [Parameter(Position = 0, ValueFromRemainingArguments = $true)]
    [string[]]$PythonArguments
)
$ErrorActionPreference = 'Stop'
if (-not $PythonExecutable) {
    $localPython = Join-Path $env:LOCALAPPDATA 'Python/pythoncore-3.14-64/python.exe'
    $venvPython = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
    if (Test-Path -LiteralPath $venvPython) {
        $PythonExecutable = $venvPython
    } elseif (Test-Path -LiteralPath $localPython) {
        $PythonExecutable = $localPython
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        $PythonExecutable = (Get-Command python).Source
    } else {
        throw 'Python was not found. Pass -PythonExecutable with the full path to python.exe.'
    }
}
& $PythonExecutable @PythonArguments
if ($LASTEXITCODE -ne 0) {
    throw "Python exited with code $LASTEXITCODE. Stopping to prevent further output changes."
}
