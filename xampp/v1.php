<?php
declare(strict_types=1);
function v1get(string $resource,?PDO $db,bool $sqlite,array $health): array {
    if ($resource==='sources') return engine(['op'=>'workspace','action'=>'list'],[],true);
    if ($resource==='browser-health') return engine(['op'=>'browser-health'],[]);
    if ($resource==='codex') return ['schema_version'=>1,'resource'=>'codex','data'=>['state'=>engine(['op'=>'browser-health'],[])['codex_state'],'control'=>'desktop']];
    if (in_array($resource,['workspace','research'],true)) rejectRequest(405,'POST required');
    $snap=bootstrap($db,$sqlite,$health);$rows=$snap['fixtures'];
    if (isset($_GET['id'])) {
        $rows=array_values(array_filter($rows,fn($f)=>$f['id']===$_GET['id']));
        if (!$rows) rejectRequest(404,'Fixture outside current index');
    }
    $data=match($resource){
        'fixtures'=>$rows,
        'teams'=>array_values(array_unique(array_merge(array_column($rows,'home'),array_column($rows,'away')))),
        'competitions'=>array_values(array_unique(array_column($rows,'competition'))),
        'odds'=>array_column($rows,'market','id'),
        'forecasts'=>array_column($rows,'model','id'),
        'providers'=>$snap['providers'],'agents'=>$snap['tasks'],'ai'=>$snap['ai'],
        default=>null
    };
    if ($data===null) rejectRequest(404,'Unknown resource');
    return ['schema_version'=>1,'resource'=>$resource,'data'=>$data];
}
