$ErrorActionPreference = 'Stop'
$planFile = Join-Path $PSScriptRoot 'plan.json'
$plan = Get-Content -LiteralPath $planFile -Raw | ConvertFrom-Json
$workspaceRoot = (Resolve-Path -LiteralPath $plan.workspace).Path.TrimEnd('\')
if ($workspaceRoot -ne 'C:\Projects\zero-day-network-ids') { throw 'Unexpected cleanup workspace.' }
function Assert-WorkspacePath([string]$Path) {
    $resolvedTarget = [System.IO.Path]::GetFullPath($Path)
    if (-not $resolvedTarget.StartsWith($workspaceRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Target escapes workspace: $resolvedTarget"
    }
    return $resolvedTarget
}
# Validate every path and expected file digest before any move or deletion.
foreach ($entry in $plan.moves) {
    $null = Assert-WorkspacePath $entry.source
    $null = Assert-WorkspacePath $entry.destination
    if (Test-Path -LiteralPath $entry.destination) { throw "Destination already exists: $($entry.destination)" }
    if ((Get-FileHash -LiteralPath $entry.source -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256) { throw "Source changed: $($entry.source)" }
}
foreach ($entry in $plan.delete_files) {
    $null = Assert-WorkspacePath $entry.path
    if ((Get-FileHash -LiteralPath $entry.path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256) { throw "Deletion candidate changed: $($entry.path)" }
}
foreach ($entry in $plan.delete_directories) {
    $target = Assert-WorkspacePath $entry.path
    if (Test-Path -LiteralPath $target) {
        $item = Get-Item -LiteralPath $target -Force
        if ($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) { throw "Refusing recursive deletion of reparse point: $target" }
        $redirects = @(Get-ChildItem -LiteralPath $target -Recurse -Force -Attributes ReparsePoint)
        foreach ($redirect in $redirects) {
            if ($redirect.FullName -notin @($plan.delete_links.path)) { throw "Unplanned reparse point: $($redirect.FullName)" }
        }
    }
}
$moved = @()
$deleted = @()
foreach ($entry in $plan.delete_links) {
    $link = Assert-WorkspacePath $entry.path
    $item = Get-Item -LiteralPath $link -Force
    if ($item.LinkType -ne 'Junction' -or $item.Target -ne $entry.target) { throw "Junction changed: $link" }
    # Non-recursive removal deletes the junction itself, never its runtime target.
    Remove-Item -LiteralPath $link -Force
    if (-not (Test-Path -LiteralPath $entry.target -PathType Container)) { throw 'External runtime target is missing.' }
    $deleted += [pscustomobject]@{path=$link; bytes=0; reason=$entry.reason; preserved_target=$entry.target}
}
foreach ($entry in $plan.moves) {
    $parent = [System.IO.Path]::GetDirectoryName($entry.destination)
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
    Move-Item -LiteralPath $entry.source -Destination $entry.destination
    if ((Get-FileHash -LiteralPath $entry.destination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.sha256) { throw 'Move verification failed.' }
    $moved += $entry
}
foreach ($entry in $plan.delete_files) {
    Remove-Item -LiteralPath $entry.path -Force
    $deleted += $entry
}
foreach ($entry in $plan.delete_directories) {
    $target = Assert-WorkspacePath $entry.path
    if (Test-Path -LiteralPath $target) {
        $contents = @(Get-ChildItem -LiteralPath $target -Recurse -File -Force)
        $bytes = ($contents | Measure-Object Length -Sum).Sum
        Remove-Item -LiteralPath $target -Recurse -Force
        $deleted += [pscustomobject]@{path=$target; bytes=$bytes; files=$contents.Count; reason=$entry.reason}
    }
}
$report = [pscustomobject]@{
    workspace=$workspaceRoot
    completed=$true
    before_files=$plan.before_files
    before_bytes=$plan.before_bytes
    moved=$moved
    deleted=$deleted
    deleted_bytes=($deleted | Measure-Object bytes -Sum).Sum
    raw_csv_recovery=$plan.raw_csv_recovery
    checkpoint_groups=$plan.checkpoint_groups
}
$report | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $PSScriptRoot 'executed.json') -Encoding utf8
Write-Output "Cleanup complete: $($moved.Count) moves, $($deleted.Count) deletions; $([math]::Round($report.deleted_bytes/1MB,2)) MiB removed."
