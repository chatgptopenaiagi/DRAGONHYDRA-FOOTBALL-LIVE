<?php
declare(strict_types=1);
ini_set('display_errors','0');
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');
require __DIR__.'/backend.php';

function rejectRequest(int $status,string $reason): never {
    http_response_code($status); echo encode(['error'=>$reason]); exit;
}
$host = parse_url('http://'.($_SERVER['HTTP_HOST'] ?? ''),PHP_URL_HOST);
if (!in_array($_SERVER['REMOTE_ADDR'] ?? '',['127.0.0.1','::1'],true) ||
    !in_array($host,['localhost','127.0.0.1','[::1]'],true)) rejectRequest(403,'Local access required');
$method = $_SERVER['REQUEST_METHOD'];
if (!in_array($method,['GET','POST'],true)) rejectRequest(405,'Method unavailable');
$request = [];
if ($method==='POST') {
    $origin=$_SERVER['HTTP_ORIGIN'] ?? '';
    if (($origin && $origin!=='http://'.$_SERVER['HTTP_HOST']) || ($_SERVER['HTTP_X_DHFL_ACTION'] ?? '')!=='1')
        rejectRequest(403,'Local action required');
    $raw=file_get_contents('php://input',false,null,0,8193);
    $request=json_decode($raw,true);
    if (strlen($raw)>8192 || !is_array($request) ||
        !in_array($request['op'] ?? null,['refresh','settings','ai','compare','movement','simulate'],true))
        rejectRequest(400,'Invalid football operation');
}
require __DIR__.'/local-config.php';
set_time_limit(300);

try {
    $db=null; $sqlite=null;
    $apache=str_starts_with($_SERVER['SERVER_SOFTWARE'] ?? '','Apache/') ? 'READY' : 'NOT_USED';
    $health=['apache'=>$apache,'php'=>'READY','php_version'=>PHP_VERSION,'mariadb'=>'UNAVAILABLE','sqlite'=>'UNAVAILABLE'];
    if (isset($deploymentRevision)) $health['deployment_revision']=$deploymentRevision;
    try {
        $db=operational($operationalConfig);
        $health['mariadb_schema']=(int)$db->query('SELECT MAX(version) FROM schema_migrations')->fetchColumn();
        $health['mariadb']='READY';
    } catch (Throwable $e) {$db=null;}
    try {
        $file=$state.'/football.sqlite3';
        if (is_file($file)) {
            $sqlite=new PDO('sqlite:'.$file,null,null,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
            $sqlite->exec('PRAGMA query_only=ON');
            $sqlite->query('SELECT id FROM captures LIMIT 1');
            $health['sqlite_user_version']=(int)$sqlite->query('PRAGMA user_version')->fetchColumn();
            $health['sqlite_schema']=(int)$sqlite->query('PRAGMA schema_version')->fetchColumn();
            $health['sqlite']='READY';
        }
    } catch (Throwable $e) {$sqlite=null;}
    if ($method==='GET') {
        echo encode(getView(bootstrap($db,$health['sqlite']==='READY',$health),$_GET['view'] ?? 'bootstrap'));
    } else {
        if ($health['sqlite']!=='READY') rejectRequest(503,'Football evidence unavailable');
        if (!$db) rejectRequest(503,'Shared backend unavailable. Cached fixtures are available.');
        if ($request['op']==='settings') {
            $values=$request['values'] ?? null;
            if (!is_array($values)) rejectRequest(400,'Invalid settings');
            $result=locked($db,function() use ($db,$values) {
                $cfg=webSettings($db);
                if (!$cfg) {$snap=engine([],[]); $cfg=$snap['settings'];}
                try {$validated=engine(['op'=>'validate_settings','values'=>array_replace($cfg,$values)],[]);}
                catch (Throwable $e) {rejectRequest(422,'Invalid settings');}
                $snap=engine([],$validated);
                transaction($db,function() use ($db,$validated,$snap) {
                    $db->prepare('INSERT INTO settings VALUES(1,?,DEFAULT) ON DUPLICATE KEY UPDATE payload=VALUES(payload)')->execute([encode($validated)]);
                    project($db,$snap);
                });
                return ['state'=>'COMPLETE','settings'=>$validated];
            });
        } else {
            $begin=microtime(true); $result=engine($request,webSettings($db));
            if ($request['op']==='refresh') {
                locked($db,fn()=>rebuild($db));
                $finished=$result['result']['finished_at'] ?? null;
                if ($finished) $result['reused']=(float)(new DateTimeImmutable($finished))->format('U.u') < $begin;
                $result['duration_ms']=(int)round(1000*(microtime(true)-$begin));
            }
        }
        echo encode($result);
    }
} catch (Throwable $e) {rejectRequest(503,'Football service temporarily unavailable');}

