param(
    [string]$GameManaged,
    [string]$ProfileRoot,
    [string]$PythonPath
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$builds = Join-Path $root 'Builds'
$output = Join-Path $builds 'MoreScrapItems'
$log = Join-Path $builds 'unity-build.log'
$versionFile = Join-Path $root 'ProjectSettings/ProjectVersion.txt'
$versionLine = Select-String -LiteralPath $versionFile -Pattern '^m_EditorVersion:\s+(\S+)$'
if (-not $versionLine) { throw "Missing Unity version in $versionFile" }
$editorVersion = $versionLine.Matches[0].Groups[1].Value
$unity = Get-Command unity -CommandType Application -ErrorAction SilentlyContinue
if (-not $unity) { throw 'Install Unity CLI and make sure unity is on PATH.' }

# Older Blender installations can ship Python without tomllib. Try PATH as well.
if ($PythonPath) {
    $candidates = @($PythonPath)
} else {
    $candidates = @(Get-ChildItem "$env:ProgramFiles/Blender Foundation/Blender */*/python/bin/python.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -ExpandProperty FullName)
    $candidates += @(Get-Command python -CommandType Application -All -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty Source)
}
$PythonPath = $null
foreach ($candidate in $candidates) {
    try {
        & $candidate -c 'import tomllib' 2>$null
        if ($LASTEXITCODE -eq 0) { $PythonPath = $candidate; break }
    } catch {
        # Windows PowerShell can turn a failed import on stderr into a terminating error.
        continue
    }
}
if (-not $PythonPath) { throw 'ZIP validation requires Python 3.11 or later. Set -PythonPath to python.exe.' }

New-Item -ItemType Directory -Path $builds -Force | Out-Null
Write-Output "Building assets with Unity $editorVersion (Burst disabled for this run). Log: $log"
$started = [DateTime]::UtcNow
& $unity.Source run $root --editor-version $editorVersion --log-file $log --no-tail -- --burst-disable-compilation -executeMethod MoreScrapAssetBuilder.Build
if ($LASTEXITCODE -ne 0) { throw "Unity exited with code $LASTEXITCODE. Check $log" }

# Unity can report success even when an audio import failed and the clip was omitted.
$failure = Select-String -LiteralPath $log -Pattern 'FSBTool ERROR|Unrecognized assets cannot be included|Unexpected error in Burst compilation|error CS\d+' |
    Select-Object -First 1
if ($failure) { throw "Unity failed at ${log}:$($failure.LineNumber): $($failure.Line)" }
if (-not (Select-String -LiteralPath $log -Pattern '^MORE_SCRAP_BUILD_COMPLETE$' -Quiet)) {
    throw "Unity did not confirm the bundle build. Check $log"
}
foreach ($path in @($log, "$output/morescrapassets", "$output/asset-validation.txt")) {
    $file = Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
    if (-not $file -or $file.Length -eq 0 -or $file.LastWriteTimeUtc -lt $started) {
        throw "Missing, empty or stale Unity output: $path. Check $log"
    }
}
# Unity preserves the manifest timestamp if its contents are identical.
$assets = Get-Content -LiteralPath "$output/morescrapassets.manifest"
$report = Get-Content -LiteralPath "$output/asset-validation.txt"
foreach ($clip in 'Ringhoffer240Bell', 'Ringhoffer240Gong', 'MugSip1', 'MugSip2', 'MugEmpty') {
    if ($assets -notcontains "- Assets/MoreScrapItems/Audio/$clip.wav" -or
        -not ($report -match "^$clip samples=[1-9]\d* ")) {
        throw "Missing audio in the bundle manifest or validation report: $clip"
    }
}

& (Join-Path $PSScriptRoot 'Build-Package.ps1') -GameManaged $GameManaged -ProfileRoot $ProfileRoot
$manifest = Get-Content -LiteralPath (Join-Path $root 'packaging/manifest.json') -Raw | ConvertFrom-Json
$zip = Join-Path $builds "MoreScrapItems-$($manifest.version_number).zip"
& $PythonPath (Join-Path $PSScriptRoot 'Validate-Release.py') --tag $manifest.version_number --zip $zip
if ($LASTEXITCODE -ne 0) { throw "ZIP validation failed: $zip" }
