<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') {http_response_code(404);exit;}
require_once __DIR__.'/storage.php';
$db=storage(true);
$driver=$db->getAttribute(PDO::ATTR_DRIVER_NAME);
if (($argv[1] ?? '')==='--init') {
    $db->exec(file_get_contents(__DIR__."/../migrations/001-$driver.sql"));exit;
}
$body=stream_get_contents(STDIN,16000001);
if (strlen($body)>16000000) throw new RuntimeException('Snapshot exceeds 16 MB');
$data=json_decode($body,true,64,JSON_THROW_ON_ERROR);
if (($data['schema_version'] ?? null)!==1 || !is_array($data['fixtures'] ?? null) || !is_array($data['sources'] ?? null)) throw new RuntimeException('Invalid publication');
$time=(new DateTimeImmutable($data['generated_at']))->setTimezone(new DateTimeZone('UTC'))->format('Y-m-d\TH:i:s.u\Z');
$values=[1,$time,hash('sha256',$body),$body];
$sql=$driver==='mysql' ?
    'INSERT INTO public_snapshot VALUES(?,?,?,?) ON DUPLICATE KEY UPDATE digest=IF(VALUES(generated)>=generated,VALUES(digest),digest),body=IF(VALUES(generated)>=generated,VALUES(body),body),generated=GREATEST(generated,VALUES(generated))' :
    'INSERT INTO public_snapshot VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET generated=excluded.generated,digest=excluded.digest,body=excluded.body WHERE excluded.generated>=public_snapshot.generated';
$db->prepare($sql)->execute($values);

