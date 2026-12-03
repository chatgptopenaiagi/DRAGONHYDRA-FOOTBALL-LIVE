param([Parameter(Mandatory)][string]$Output,[string]$GoMobile='gomobile',[switch]$Android)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
Push-Location "$PSScriptRoot/.."
try{
    [void][IO.Directory]::CreateDirectory($Output)
    $destination=(Resolve-Path $Output).Path
    & go build -buildvcs=false -trimpath '-ldflags=-s -w' -o "$destination/dhfl-runtime.exe" ./cmd/dhfl-runtime
    if($Android){
        & python "$PSScriptRoot/build-mobile-runtime.py" --gomobile $GoMobile --out "$destination/dhflruntime.aar"
    }
}finally{Pop-Location}
