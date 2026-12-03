<?php
declare(strict_types=1);
require_once __DIR__.'/operational.php';

function engine(array $request,array $settings,bool $preserveObjects=false): array {
    global $python,$state;
    $env=getenv(); $env['DHFL_HOME']=$state; $env['DHFL_WEB_SETTINGS']=encode((object)$settings);
    $process=proc_open([$python,'-I','-m','dragonhydra_football_live.cli','bridge'],
        [['pipe','r'],['pipe','w'],['file','NUL','a']],$io,null,$env,['bypass_shell'=>true]);
    if (!is_resource($process)) throw new RuntimeException('Engine unavailable');
    fwrite($io[0],encode((object)$request)); fclose($io[0]);
    $output=stream_get_contents($io[1]); fclose($io[1]);
    if (proc_close($process)!==0) throw new RuntimeException('Engine operation failed');
    if ($preserveObjects) {
        $object=json_decode($output,false,512,JSON_THROW_ON_ERROR);
        if (!is_object($object) || isset($object->error)) throw new RuntimeException('Invalid engine response');
        return (array)$object;
    }
    $response=unpackJson($output);
    if (!is_array($response) || isset($response['error'])) throw new RuntimeException('Invalid engine response');
    return $response;
}
function rebuild(PDO $db): void {
    $snap=engine([],webSettings($db));
    transaction($db,fn()=>project($db,$snap));
}
function bootstrap(?PDO $db,bool $hasEvidence,array $health): array {
    $snap=null;
    if ($db) {
        try {
            $at=$db->query('SELECT generated FROM projection WHERE id=1')->fetchColumn();
            if ($hasEvidence && (!$at || time()-strtotime($at)>=30)) {
                locked($db,function() use ($db) {
                    $at=$db->query('SELECT generated FROM projection WHERE id=1')->fetchColumn();
                    if (!$at || time()-strtotime($at)>=30) rebuild($db);
                });
            }
        } catch (Throwable $e) {$health['projection']='UNAVAILABLE';}
        try {$snap=readProjection($db);}
        catch (Throwable $e) {$health['projection']='UNAVAILABLE';}
    }
    if ($snap===null && $hasEvidence) {
        try {$snap=engine([], $db ? webSettings($db) : []);}
        catch (Throwable $e) {$health['engine']='UNAVAILABLE';}
    }
    $snap ??= [];
    $ready=$health['mariadb']==='READY' && $hasEvidence && isset($snap['settings']) &&
        !isset($health['projection']) && !isset($health['engine']);
    $snap['server_time_utc']=gmdate('c'); $snap['schema_version']='1';
    $snap['backend']=$health; $snap['status']=$ready?'READY':'DEGRADED';
    $snap['settings']=normalizeInterval(($snap['settings'] ?? []) + ['timezone'=>'UTC','theme'=>'light','language'=>'en']);
    $snap += ['fixtures'=>[],'providers'=>[],'tasks'=>[],'refreshing'=>false,'last_refresh'=>null,
        'version'=>'unavailable','ai'=>['status'=>'UNAVAILABLE','api_auth'=>'UNKNOWN']];
    if (!$ready) $snap['ai']['status']='UNAVAILABLE · cached backend';
    $counts=array_fill_keys(['today','tomorrow','week','month','live'],0);
    $today=new DateTimeImmutable('today',new DateTimeZone($snap['settings']['timezone']));
    $tomorrow=$today->modify('+1 day'); $week=$today->modify('+7 days');
    foreach ($snap['fixtures'] as &$f) {
        $date=(new DateTimeImmutable($f['event_at']))->setTimezone($today->getTimezone());
        if (!$ready) {$f['cached']=true; $f['freshness']='STALE';}
        if ($date>=$today && $date<$tomorrow) $counts['today']++;
        if ($date->format('Y-m-d')===$tomorrow->format('Y-m-d')) $counts['tomorrow']++;
        if ($date>=$today && $date<$week) $counts['week']++;
        if ($date->format('Y-m')===$today->format('Y-m')) $counts['month']++;
        if (isLive($f)) $counts['live']++;
    }
    unset($f); $snap['football']=$counts;
    return $snap;
}
function isLive(array $f): bool {
    return empty($f['cached']) && $f['status']==='LIVE' && time()-strtotime($f['observed_at'])<=300;
}
function getView(array $snap,string $view): array {
    if ($view==='bootstrap') return $snap;
    if ($view==='status') {unset($snap['fixtures']); return $snap;}
    if (in_array($view,['providers','settings'],true)) return [$view=>$snap[$view]];
    if (in_array($view,['fixture','market','forecast'],true)) {
        foreach ($snap['fixtures'] as $f) if ($f['id']===($_GET['id'] ?? ''))
            return [$view=>match($view){'fixture'=>$f,'market'=>$f['market'],'forecast'=>$f['model']}];
        rejectRequest(404,'Fixture outside current index');
    }
    if (!in_array($view,['today','tomorrow','week','month','live'],true)) rejectRequest(400,'Unknown view');
    $start=new DateTimeImmutable('today',new DateTimeZone($snap['settings']['timezone']));
    if ($view==='tomorrow') $start=$start->modify('+1 day');
    if ($view==='month') $start=$start->modify('first day of this month');
    $end=$start->modify(match($view){'week'=>'+7 days','month'=>'+1 month',default=>'+1 day'});
    $rows=array_filter($snap['fixtures'],function($f) use ($view,$start,$end) {
        $at=new DateTimeImmutable($f['event_at']);
        return $view==='live'?isLive($f):$at>=$start && $at<$end;
    });
    return ['status'=>$snap['status'],'fixtures'=>array_values($rows)];
}
