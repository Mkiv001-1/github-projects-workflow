param(
    [Parameter(Mandatory = $true)]
    [string]$File,
    [string[]]$Arguments = @(),
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $File -PathType Leaf)) {
    throw "file not found: $File"
}
$full = (Resolve-Path -LiteralPath $File).Path
if ($full -match '^([A-Za-z]):\\(.*)$') {
    $drive = $Matches[1].ToLower()
    $rest = $Matches[2] -replace '\\', '/'
    $wslPath = "/mnt/$drive/$rest"
} else {
    throw "not a Windows drive path: $full"
}

if ($DryRun) {
    Write-Output ("wsl.exe bash {0} {1}" -f $wslPath, ($Arguments -join ' '))
    return
}

& wsl.exe bash $wslPath @Arguments
exit $LASTEXITCODE
