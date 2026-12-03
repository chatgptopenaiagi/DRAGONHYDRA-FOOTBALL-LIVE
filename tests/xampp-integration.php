<?php
// Explicit local integration test. Its disposable schema never selects the product database.
declare(strict_types=1);
require dirname(__DIR__).'/xampp/backend.php';
if (PHP_SAPI!=='cli' || $argc!==3) exit(2);
[$script,$python,$sourceState]=$argv;
$state=sys_get_temp_dir().'/dhfl-test-'.bin2hex(random_bytes(8));
mkdir($state);
$sourceFile=realpath($sourceState.'/football.sqlite3');
if (!$sourceFile) throw new RuntimeException('Existing SQLite test input required');
$source=new PDO('sqlite:'.$sourceFile);
$copy=$source->prepare('VACUUM INTO ?'); $copy->execute([$state.'/football.sqlite3']);
$copy=null; $source=null;
function check(bool $value,string $name): void {if (!$value) throw new RuntimeException($name); echo "$name passed\n";}
$admin=new PDO('mysql:host=127.0.0.1;port='.(int)(getenv('DHFL_DB_PORT')?:3306).';charset=utf8mb4',
    getenv('DHFL_DB_ADMIN')?:'root',getenv('DHFL_DB_ADMIN_PASSWORD')?:'',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
$name='dhfl_test_'.bin2hex(random_bytes(6));
$admin->exec("CREATE DATABASE $name CHARACTER SET utf8mb4");
try {
    $admin->exec("USE $name");
    for ($i=0;$i<2;$i++) foreach (explode(';',file_get_contents(dirname(__DIR__).'/xampp/schema.sql')) as $sql)
        if (trim($sql)!=='') $admin->exec($sql);
    check((int)$admin->query('SELECT COUNT(*) FROM schema_migrations')->fetchColumn()===1,'Idempotent migration');
    $snap=engine([],[]);
    $snap['fixtures']=array_slice($snap['fixtures'],0,2);
    check(count($snap['fixtures'])===2,'SQLite fixture read');
    $snap['fixtures'][0]['home']='Știința München';
    locked($admin,fn()=>transaction($admin,fn()=>project($admin,$snap)));
    $stored=readProjection($admin);
    check(in_array('Știința München',array_column($stored['fixtures'],'home'),true),'Unicode projection read/write');
    $digest=$admin->query('SELECT GROUP_CONCAT(fingerprint ORDER BY id) FROM fixture_current')->fetchColumn();
    transaction($admin,fn()=>project($admin,$snap));
    check($digest===$admin->query('SELECT GROUP_CONCAT(fingerprint ORDER BY id) FROM fixture_current')->fetchColumn(),'Deterministic projection');
    $bad=$snap;$bad['generated']='2000-01-01T00:00:00Z';
    try {transaction($admin,fn()=>project($admin,$bad));throw new LogicException('Accepted older data');} catch (UnexpectedValueException $expected) {}
    check(readProjection($admin)['generated']===$snap['generated'],'Older projection rejected');
    try {transaction($admin,function() use ($admin) {$admin->exec('DELETE FROM fixture_current');throw new DomainException();});}
    catch (DomainException $expected) {}
    check(count(readProjection($admin)['fixtures'])===2,'Failed transaction rollback');
    $cfg=webSettings($admin);$cfg['refresh_interval']=720;
    $admin->prepare('UPDATE settings SET payload=? WHERE id=1')->execute([encode($cfg)]);
    transaction($admin,fn()=>project($admin,$snap));
    check(readProjection($admin)['settings']['refresh_interval']===720,'Central settings survive evidence sync');
    $health=['apache'=>'READY','php'=>'READY','mariadb'=>'READY','sqlite'=>'UNAVAILABLE'];
    $cached=bootstrap($admin,false,$health);
    check($cached['status']==='DEGRADED' && $cached['fixtures'][0]['cached'] && !$cached['football']['live'],'SQLite outage uses stale MariaDB projection');
    $health['mariadb']='UNAVAILABLE';$health['sqlite']='READY';
    $fallback=bootstrap(null,true,$health);
    check($fallback['status']==='DEGRADED' && count($fallback['fixtures'])>0 && $fallback['fixtures'][0]['freshness']==='STALE','MariaDB outage uses SQLite cache');
    $health['sqlite']='UNAVAILABLE';
    $empty=bootstrap(null,false,$health);
    check($empty['status']==='DEGRADED' && !$empty['fixtures'] && $empty['settings']['refresh_interval']===300,'Both databases unavailable');
    foreach ([null,0,-2,123.5,'600','wrong',86401] as $bad)
        check(normalizeInterval(['refresh_interval'=>$bad])['refresh_interval']===300,'Invalid central interval');
} finally {
    $admin->exec("DROP DATABASE $name");
    foreach (glob($state.'/*') as $file) if (is_file($file)) unlink($file);
    rmdir($state);
}
