<?php
declare(strict_types=1);

function encode($value): string {
    return json_encode($value, JSON_THROW_ON_ERROR | JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION);
}
function unpackJson(string $value) {
    return json_decode($value, true, 512, JSON_THROW_ON_ERROR);
}
function operational(string $path): PDO {
    if (!is_file($path)) throw new RuntimeException('Operational database unconfigured');
    $cfg = unpackJson(file_get_contents($path));
    return new PDO('mysql:host=127.0.0.1;port='.(int)$cfg['port'].';dbname=dragonhydra_football_live;charset=utf8mb4',
        $cfg['user'], $cfg['password'], [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_EMULATE_PREPARES=>false, PDO::ATTR_TIMEOUT=>2]);
}
function normalizeInterval(array $settings): array {
    $v = $settings['refresh_interval'] ?? null;
    $settings['refresh_interval'] = is_int($v) && $v >= 180 && $v <= 86400 ? $v : 300;
    return $settings;
}
function webSettings(PDO $db): array {
    $raw = $db->query('SELECT payload FROM settings WHERE id=1')->fetchColumn();
    return $raw === false ? [] : normalizeInterval(unpackJson($raw));
}
// Call inside an operational transaction with the projection writer lock.
function project(PDO $db, array $snap): void {
    if (!isset($snap['settings'], $snap['fixtures'], $snap['generated'], $snap['providers']))
        throw new UnexpectedValueException('Incomplete snapshot');
    $prior = $db->query('SELECT generated FROM projection WHERE id=1')->fetchColumn();
    if ($prior !== false && new DateTimeImmutable($prior) > new DateTimeImmutable($snap['generated']))
        throw new UnexpectedValueException('Older projection');
    $existing = $db->query('SELECT id,fingerprint FROM fixture_current')->fetchAll(PDO::FETCH_KEY_PAIR);
    $competition = $db->prepare('INSERT INTO competitions VALUES(?,?,?) ON DUPLICATE KEY UPDATE name=VALUES(name), country=VALUES(country)');
    $fixture = $db->prepare('INSERT INTO fixture_current VALUES(?,?,?,?,?) ON DUPLICATE KEY UPDATE competition_id=VALUES(competition_id), event_at=VALUES(event_at), fingerprint=VALUES(fingerprint), payload=VALUES(payload)');
    $seen = [];
    foreach ($snap['fixtures'] as $f) {
        $id = $f['id']; $cid = $f['competition_id'];
        if (!isset($seen[$cid])) {
            $competition->execute([$cid,$f['competition'],$f['country'] ?? '']);
            $seen[$cid] = true;
        }
        $event = $f['event_at'];
        unset($f['id'],$f['competition_id'],$f['competition'],$f['country'],$f['event_at']);
        $raw = encode($f); $digest = hash('sha256',encode([$cid,$event,$f]));
        if (($existing[$id] ?? null) !== $digest) $fixture->execute([$id,$cid,$event,$digest,$raw]);
        unset($existing[$id]);
    }
    $remove = $db->prepare('DELETE FROM fixture_current WHERE id=?');
    foreach (array_keys($existing) as $id) $remove->execute([$id]);
    $db->exec('DELETE FROM provider_status');
    $provider = $db->prepare('INSERT INTO provider_status VALUES(?,?)');
    foreach ($snap['providers'] as $p) $provider->execute([$p['provider'],encode($p)]);
    $db->prepare('INSERT IGNORE INTO settings VALUES(1,?,DEFAULT)')->execute([encode(normalizeInterval($snap['settings']))]);
    unset($snap['fixtures'],$snap['providers'],$snap['settings']);
    $db->prepare('INSERT INTO projection VALUES(1,?,?) ON DUPLICATE KEY UPDATE generated=VALUES(generated), metadata=VALUES(metadata)')
        ->execute([$snap['generated'],encode($snap)]);
}
function readProjection(PDO $db): ?array {
    $db->beginTransaction();
    try {
        $raw = $db->query('SELECT metadata FROM projection WHERE id=1')->fetchColumn();
        if ($raw === false) { $db->commit(); return null; }
        $snap = unpackJson($raw);
        $snap['settings'] = webSettings($db);
        $snap['providers'] = array_map('unpackJson',$db->query('SELECT payload FROM provider_status ORDER BY id')->fetchAll(PDO::FETCH_COLUMN));
        $snap['fixtures'] = [];
        foreach ($db->query('SELECT f.id, f.event_at,f.competition_id,c.name competition,c.country,f.payload FROM fixture_current f JOIN competitions c ON c.id=f.competition_id ORDER BY event_at,f.id', PDO::FETCH_ASSOC) as $row) {
            $payload = unpackJson($row['payload']); unset($row['payload']);
            $snap['fixtures'][] = $row + $payload;
        }
        $db->commit(); return $snap;
    } catch (Throwable $e) { $db->rollBack(); throw $e; }
}
function locked(PDO $db, callable $fn) {
    if ((int)$db->query("SELECT GET_LOCK(CONCAT(DATABASE(),'.projection'),5)")->fetchColumn() !== 1)
        throw new RuntimeException('Projection busy');
    try {return $fn();} finally {$db->query("SELECT RELEASE_LOCK(CONCAT(DATABASE(),'.projection'))");}
}
function transaction(PDO $db, callable $fn) {
    $db->beginTransaction();
    try {$result=$fn(); $db->commit(); return $result;}
    catch (Throwable $e) {$db->rollBack(); throw $e;}
}
