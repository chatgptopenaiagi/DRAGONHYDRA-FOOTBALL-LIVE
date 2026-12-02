param([Parameter(Mandatory)][string]$DocumentRoot,[Parameter(Mandatory)][string]$Python,[Parameter(Mandatory)][string]$State)
$ErrorActionPreference='Stop'
$project=(Resolve-Path "$PSScriptRoot/..").Path
$web=Join-Path (Resolve-Path $DocumentRoot) 'dragonhydra-football-live'
if((Test-Path $web) -and !(Test-Path "$web/.dhfl-owner")){throw 'Web path already belongs to another application'}
[void][IO.Directory]::CreateDirectory($web)
[IO.File]::WriteAllText("$web/.dhfl-owner",'DHFL')
Copy-Item "$project/src/dragonhydra_football_live/web/*" $web
Copy-Item -LiteralPath "$project/xampp/bridge.php","$project/xampp/.htaccess" -Destination $web -Force
function PhpString($value) { "'" + $value.Replace('\','/').Replace("'","\'") + "'" }
$config='<?php $python='+(PhpString (Resolve-Path $Python).Path)+'; $state='+(PhpString ([IO.Path]::GetFullPath($State)))+';'
[IO.File]::WriteAllText("$web/local-config.php",$config)

