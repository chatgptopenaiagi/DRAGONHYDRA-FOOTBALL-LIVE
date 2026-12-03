param([Parameter(Mandatory)][string]$Keystore,[Parameter(Mandatory)][string]$Alias,[string]$Python='python',[Parameter(Mandatory)][string]$RuntimeAar)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot/..").Path
$assets="$root/android/assets"
[void][IO.Directory]::CreateDirectory($assets)
$out=if($env:DHFL_DIST){$env:DHFL_DIST}else{"$root/dist"}
[void][IO.Directory]::CreateDirectory($out)
Copy-Item "$root/src/dragonhydra_football_live/web/*" $assets -Force
foreach($n in 'seed','models','mobile-mapping','leagues','build'){Copy-Item "$root/src/dragonhydra_football_live/data/$n.json" $assets -Force}
Copy-Item "$root/RUNTIME-MANIFEST.json" "$assets/RUNTIME-MANIFEST.json" -Force
& $Python "$root/android/build.py" --keystore $Keystore --alias $Alias --aar $RuntimeAar --out "$out/DRAGONHYDRA-Football-Live-0.1.0-beta.1-repaired.1-android-complete.apk"
if($LASTEXITCODE){throw 'Android build failed'}

