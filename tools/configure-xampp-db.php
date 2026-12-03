<?php
// Run locally with the XAMPP CLI. Credentials never enter command arguments.
declare(strict_types=1);
if (PHP_SAPI !== 'cli' || $argc !== 2) exit(2);
require dirname(__DIR__).'/xampp/operational.php';
$dir = realpath($argv[1]);
if (!$dir || !is_dir($dir)) exit("Provide an existing private state directory.\n");
$file = $dir.'/operational.json';
$admin = null;
try {
    $port = (int)(getenv('DHFL_DB_PORT') ?: 3306);
    $admin = new PDO("mysql:host=127.0.0.1;port=$port;charset=utf8mb4",getenv('DHFL_DB_ADMIN') ?: 'root',
        getenv('DHFL_DB_ADMIN_PASSWORD') ?: '',[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION]);
    $admin->exec('CREATE DATABASE IF NOT EXISTS dragonhydra_football_live CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci');
    $admin->exec('USE dragonhydra_football_live');
    foreach (explode(';',file_get_contents(dirname(__DIR__).'/xampp/schema.sql')) as $sql)
        if (trim($sql)!=='') $admin->exec($sql);
    if (!is_file($file)) {
        $cfg=['port'=>$port,'user'=>'dhfl_web','password'=>bin2hex(random_bytes(32))];
        // Never replace a pre-existing identity whose private configuration is missing.
        $admin->exec("CREATE USER 'dhfl_web'@'127.0.0.1' IDENTIFIED BY ".$admin->quote($cfg['password']));
        try {
            if (file_put_contents($file,encode($cfg),LOCK_EX)===false) throw new RuntimeException();
        } catch (Throwable $e) { $admin->exec("DROP USER 'dhfl_web'@'127.0.0.1'"); throw $e; }
    }
    $admin->exec("GRANT SELECT, INSERT, UPDATE, DELETE ON dragonhydra_football_live.* TO 'dhfl_web'@'127.0.0.1'");
    $db=operational($file);
    echo "Operational schema ".(int)$db->query('SELECT MAX(version) FROM schema_migrations')->fetchColumn()." ready.\n";
} catch (Throwable $e) {
    fwrite(STDERR,"Database provisioning failed. Verify the local admin, account ownership and private directory permissions.\n"); exit(1);
}
