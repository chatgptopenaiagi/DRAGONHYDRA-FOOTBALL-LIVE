param([Parameter(Mandatory)][string]$DocumentRoot,[Parameter(Mandatory)][string]$Python,[Parameter(Mandatory)][string]$State,[string]$RuntimeExe,[string]$OperationalConfig=(Join-Path $env:ProgramData 'DragonHydraFootballLive/private/operational.json'))
$ErrorActionPreference='Stop'
$project=(Resolve-Path "$PSScriptRoot/..").Path
$web=Join-Path (Resolve-Path $DocumentRoot) 'dragonhydra-football-live'
if((Test-Path $web) -and !(Test-Path "$web/.dhfl-owner")){throw 'Web path already belongs to another application'}
$dataFile=Join-Path $State 'football.sqlite3'
if(!(Test-Path -LiteralPath $dataFile -PathType Leaf)){throw 'Initialize or restore the product SQLite state before deploying'}
[void][IO.Directory]::CreateDirectory($web)
[IO.File]::WriteAllText("$web/.dhfl-owner",'DHFL')
Copy-Item "$project/src/dragonhydra_football_live/web/*" $web
Copy-Item -LiteralPath "$project/xampp/bridge.php","$project/xampp/operational.php","$project/xampp/backend.php","$project/xampp/.htaccess" -Destination $web -Force
Copy-Item -LiteralPath "$project/xampp/v1.php" -Destination $web -Force
[void][IO.Directory]::CreateDirectory("$web/api/v1")
Copy-Item -LiteralPath "$project/xampp/api/v1/index.php","$project/xampp/api/v1/.htaccess","$project/xampp/api/v1/openapi.json" -Destination "$web/api/v1" -Force
function PhpString($value) { "'" + $value.Replace('\','/').Replace("'","\'") + "'" }
$config='<?php $python='+(PhpString (Resolve-Path $Python).Path)+'; $state='+(PhpString ([IO.Path]::GetFullPath($State)))+'; $operationalConfig='+(PhpString ([IO.Path]::GetFullPath($OperationalConfig)))+';'
if($RuntimeExe){$config+=' $runtimeExe='+(PhpString (Resolve-Path -LiteralPath $RuntimeExe).Path)+';'}
if((Test-Path "$project/.git") -and (Get-Command git -ErrorAction SilentlyContinue)){
    $revision=git -C $project rev-parse HEAD
    if($revision -match '^[0-9a-f]{40,64}$' -and !(git -C $project status --porcelain)){
        $config+=' $deploymentRevision='+(PhpString $revision)+';'
    }
}
[IO.File]::WriteAllText("$web/local-config.php",$config)

