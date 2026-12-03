<?php
declare(strict_types=1);

function privateDirectory(): string {
    $path = realpath(getenv('DHFL_PUBLIC_STATE') ?: '');
    $www = realpath(__DIR__.'/../www');
    if (!getenv('DHFL_PUBLIC_STATE') || !$path || !$www || $path === $www || str_starts_with($path, $www.DIRECTORY_SEPARATOR)) {
        throw new RuntimeException('Set a private state directory outside the document root.');
    }
    return $path;
}
function storage(bool $writer = false): PDO {
    $opts = [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_TIMEOUT => 4];
    if ((getenv('DHFL_PUBLIC_DB_DRIVER') ?: 'sqlite') === 'mysql') {
        $db = getenv('DHFL_PUBLIC_DB_NAME');
        $host = getenv('DHFL_PUBLIC_DB_HOST');
        if (!$db || !preg_match('/^[a-zA-Z0-9_]+$/D', $db) || !$host || str_contains($host,';')) {
            throw new RuntimeException('Invalid public database configuration.');
        }
        $role = $writer ? 'WRITER' : 'READER';
        return new PDO("mysql:host=$host;dbname=$db;charset=utf8mb4", getenv("DHFL_PUBLIC_{$role}_USER") ?: '', getenv("DHFL_PUBLIC_{$role}_PASSWORD") ?: '', $opts);
    }
    $file = privateDirectory().'/publication.sqlite';
    if (!$writer && !is_file($file)) throw new RuntimeException('Public cache has not been initialized.');
    $pdo = new PDO('sqlite:'.$file, null, null, $opts);
    if (!$writer) $pdo->exec('PRAGMA query_only=ON');
    return $pdo;
}
function allowRead(): bool {
    $limits = new PDO('sqlite:'.privateDirectory().'/quota.sqlite', null, null, [PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION, PDO::ATTR_TIMEOUT=>3]);
    $limits->exec('CREATE TABLE IF NOT EXISTS quota (visitor TEXT NOT NULL, minute INTEGER NOT NULL, uses INTEGER NOT NULL, PRIMARY KEY(visitor,minute))');
    $minute = intdiv(time(),60);
    $visitor = hash('sha256', $minute.':'.($_SERVER['REMOTE_ADDR'] ?? 'unknown'));
    $limits->exec('BEGIN IMMEDIATE');
    try {
        $limits->prepare('DELETE FROM quota WHERE minute < ?')->execute([$minute-1]);
        $limits->prepare('INSERT INTO quota VALUES (?,?,1) ON CONFLICT(visitor,minute) DO UPDATE SET uses=uses+1')->execute([$visitor,$minute]);
        $stmt=$limits->prepare('SELECT uses FROM quota WHERE visitor=? AND minute=?');
        $stmt->execute([$visitor,$minute]);
        $allowed=(int)$stmt->fetchColumn() <= max(1,min(600,(int)(getenv('DHFL_PUBLIC_READS_PER_MINUTE') ?: 60)));
        $limits->exec('COMMIT');
        return $allowed;
    } catch (Throwable $e) { $limits->exec('ROLLBACK'); throw $e; }
}

