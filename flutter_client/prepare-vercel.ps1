param(
    [Parameter(Mandatory = $true)]
    [uri] $WebSocketUrl
)

$ErrorActionPreference = 'Stop'
if (-not $WebSocketUrl.IsAbsoluteUri -or $WebSocketUrl.Scheme -ne 'wss' -or
    $WebSocketUrl.AbsolutePath -ne '/ws/lesson' -or $WebSocketUrl.UserInfo -or
    $WebSocketUrl.Query -or $WebSocketUrl.Fragment) {
    throw 'Supply the public API URL in the form wss://api-host/ws/lesson.'
}

$staging = Join-Path $PSScriptRoot 'build/vercel'
$output = Join-Path $staging '.vercel/output'
$static = Join-Path $output 'static'
Push-Location -LiteralPath $PSScriptRoot
try {
    flutter build web --release "--dart-define=LESSA_WS_URL=$($WebSocketUrl.AbsoluteUri)" "--output=$static"
    if ($LASTEXITCODE -ne 0) { throw 'Flutter web build failed.' }

    Set-Content -LiteralPath (Join-Path $output 'config.json') -Value '{"version":3}' -Encoding ascii
    Write-Output "Vercel prebuilt frontend prepared at $staging"
} finally {
    Pop-Location
}
