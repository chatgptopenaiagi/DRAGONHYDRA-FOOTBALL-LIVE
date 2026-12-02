param([Parameter(Mandatory)][string]$Keystore,[Parameter(Mandatory)][string]$Alias,[string]$Python='python')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/..").Path
$assets="$root/android/assets"
[void][IO.Directory]::CreateDirectory($assets)
[void][IO.Directory]::CreateDirectory("$root/dist")
Copy-Item "$root/src/dragonhydra_football_live/web/*" $assets -Force
foreach($n in 'seed','models','mobile-mapping','leagues'){Copy-Item "$root/src/dragonhydra_football_live/data/$n.json" $assets -Force}
& $Python "$root/android/build.py" --keystore $Keystore --alias $Alias --out "$root/dist/DRAGONHYDRA-Football-Live-0.1.0-beta.1-android-complete.apk"
if($LASTEXITCODE){throw 'Android build failed'}

