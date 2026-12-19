# bootstrap.ps1 - create a new project skeleton from templates/new-project.
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/bootstrap.ps1 `
#       -Path C:\git\myproj -Owner Mkiv001-1 -Repo myproj -Project 12
#
# Options:
#   -DefaultBranch <name>  default: main
#   -DryRun                print planned files, write nothing
#   -Force                 allow a non-empty target directory
#
# The template is ASCII-safe PowerShell: keep this file English/ASCII only
# (PS 5.1 parses a BOM-less script as the ANSI codepage).

param(
    [Parameter(Mandatory = $true)]
    [string]$Path,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9-]*$')]
    [string]$Owner,

    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[A-Za-z0-9._-]+$')]
    [string]$Repo,

    [Parameter(Mandatory = $true)]
    [ValidateRange(1, 1000000)]
    [int]$Project,

    [ValidatePattern('^[A-Za-z0-9._/-]+$')]
    [string]$DefaultBranch = 'main',

    [switch]$DryRun,

    [switch]$Force
)

$ErrorActionPreference = 'Stop'

$template = Join-Path $PSScriptRoot '..\templates\new-project'
$template = (Resolve-Path -LiteralPath $template).Path
if (-not (Test-Path -LiteralPath $template -PathType Container)) {
    throw "template directory not found: $template"
}

$target = [System.IO.Path]::GetFullPath($Path)
if (Test-Path -LiteralPath $target) {
    if (-not (Test-Path -LiteralPath $target -PathType Container)) {
        throw "target exists and is not a directory: $target"
    }
    $existing = @(Get-ChildItem -LiteralPath $target -Force)
    if ($existing.Count -gt 0 -and -not $Force) {
        throw "target directory is not empty: $target (use -Force to overwrite files)"
    }
} elseif (-not $DryRun) {
    New-Item -ItemType Directory -Path $target -Force | Out-Null
}

$tokens = @{
    '{{OWNER}}'   = $Owner
    '{{REPO}}'    = $Repo
    '{{PROJECT}}' = [string]$Project
    '{{BRANCH}}'  = $DefaultBranch
}

$utf8 = New-Object System.Text.UTF8Encoding($false)
$files = @(Get-ChildItem -LiteralPath $template -Recurse -Force -File)
$planned = 0
$leftover = @()

foreach ($file in $files) {
    $rel = $file.FullName.Substring($template.Length).TrimStart('\', '/')
    $text = [System.IO.File]::ReadAllText($file.FullName, [System.Text.Encoding]::UTF8)
    foreach ($key in $tokens.Keys) {
        $text = $text.Replace($key, $tokens[$key])
    }
    foreach ($m in [regex]::Matches($text, '\{\{[A-Z_]+\}\}')) {
        $leftover += "$rel : $($m.Value)"
    }
    $dest = Join-Path $target $rel
    $planned++
    if ($DryRun) {
        Write-Output "would write $rel"
        continue
    }
    $destDir = Split-Path -Parent $dest
    if (-not (Test-Path -LiteralPath $destDir)) {
        New-Item -ItemType Directory -Path $destDir -Force | Out-Null
    }
    [System.IO.File]::WriteAllText($dest, $text, $utf8)
    Write-Output "wrote $rel"
}

if ($leftover.Count -gt 0) {
    Write-Warning ("unresolved placeholders: " + ($leftover -join '; '))
}

$mode = if ($DryRun) { 'dry-run' } else { 'created' }
Write-Output "bootstrap: $mode $planned file(s) at $target"

if (-not $DryRun) {
    Write-Output 'next steps:'
    Write-Output "  git -C `"$target`" init"
    Write-Output "  create Project #$Project for $Owner if it does not exist, then:"
    Write-Output "  python C:\git\github-projects-workflow\scripts\ghp.py create `"First task`" --status Todo"
}
