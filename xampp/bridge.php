<?php
declare(strict_types=1);
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
$local = ['127.0.0.1', '::1'];
$host = parse_url('http://' . ($_SERVER['HTTP_HOST'] ?? ''), PHP_URL_HOST);
if (!in_array($_SERVER['REMOTE_ADDR'] ?? '', $local, true) || !in_array($host, ['localhost','127.0.0.1','[::1]'], true)) { http_response_code(403); exit('{}'); }
$method = $_SERVER['REQUEST_METHOD'];
if ($method === 'POST') {
    $origin = $_SERVER['HTTP_ORIGIN'] ?? '';
    if (($origin && $origin !== 'http://' . $_SERVER['HTTP_HOST']) || ($_SERVER['HTTP_X_DHFL_ACTION'] ?? '') !== '1') { http_response_code(403); exit('{}'); }
}
if (!in_array($method,['GET','POST'],true)) { http_response_code(405); exit('{}'); }
$body = $method === 'POST' ? file_get_contents('php://input',false,null,0,8193) : '{}';
if (strlen($body)>8192 || !is_object(json_decode($body))) { http_response_code(400); exit('{}'); }
require __DIR__ . '/local-config.php';
putenv('DHFL_HOME=' . $state);
putenv('PYTHONIOENCODING=utf-8');
set_time_limit(240);
$p=proc_open([$python,'-I','-m','dragonhydra_football_live.cli','bridge'],[['pipe','r'],['pipe','w'],['pipe','w']],$io,null,null,['bypass_shell'=>true]);
if (!is_resource($p)) { http_response_code(503); exit('{"error":"Local service unavailable"}'); }
fwrite($io[0],$body); fclose($io[0]); $out=stream_get_contents($io[1]); fclose($io[1]); fclose($io[2]); $code=proc_close($p);
if ($code!==0 || $out==='') { http_response_code(503); exit('{"error":"Local service unavailable"}'); }
echo $out;

