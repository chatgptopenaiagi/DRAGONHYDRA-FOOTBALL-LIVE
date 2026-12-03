<?php
declare(strict_types=1);
require_once dirname(__DIR__,2).'/server/storage.php';
header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Referrer-Policy: no-referrer');
function failPublic(int $code, string $message): never {
    http_response_code($code);
    header('Cache-Control: no-store');
    echo json_encode(['error'=>$message]);exit;
}
if (!in_array($_SERVER['REQUEST_METHOD'], ['GET','HEAD'], true)) {header('Allow: GET, HEAD');failPublic(405,'Read-only resource');}
$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
$origins = array_filter(array_map('trim',explode(',',getenv('DHFL_PUBLIC_ALLOWED_ORIGINS') ?: '')));
if ($origin !== '' && in_array($origin,$origins,true)) { header('Access-Control-Allow-Origin: '.$origin);header('Vary: Origin'); }
if (count($_GET)) failPublic(400,'This resource accepts no parameters');
try {
    if (!allowRead()) {header('Retry-After: '.(60-time()%60));failPublic(429,'Read quota reached');}
    $row=storage()->query('SELECT body,digest FROM public_snapshot WHERE id=1')->fetch(PDO::FETCH_ASSOC);
    if (!$row) failPublic(503,'Awaiting first publication');
    $etag='"'.$row['digest'].'"';
    header('ETag: '.$etag);
    header('Cache-Control: public, max-age=30');
    if (($_SERVER['HTTP_IF_NONE_MATCH'] ?? '')===$etag) {http_response_code(304);exit;}
    if ($_SERVER['REQUEST_METHOD']==='GET') echo $row['body'];
} catch (Throwable $e) { failPublic(503,'Public fixture cache unavailable'); }

