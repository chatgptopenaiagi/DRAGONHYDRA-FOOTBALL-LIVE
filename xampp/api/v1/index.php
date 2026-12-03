<?php
declare(strict_types=1);
// The existing PHP bridge enforces its loopback, Host, Origin and action guards.
$base=dirname(__DIR__,2);
$resource=trim($_SERVER['PATH_INFO'] ?? '', '/');
$allowed=['fixtures','teams','competitions','odds','forecasts','sources','providers','runtime','ai','agents','codex','events','workspace','research','browser-health'];
if (!in_array($resource,$allowed,true)) {http_response_code(404);header('Content-Type: application/json');echo '{"error":"Unknown resource"}';return;}
define('DHFL_V1_RESOURCE',$resource);
require $base.'/bridge.php';
