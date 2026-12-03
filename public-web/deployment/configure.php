<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') exit(1);
$url=rtrim(getenv('DHFL_PUBLIC_API_BASE_URL') ?: '../api','/').'/';
if ($url !== '../api/' && (!filter_var($url,FILTER_VALIDATE_URL) || parse_url($url,PHP_URL_SCHEME)!=='https' || parse_url($url,PHP_URL_USER))) throw new RuntimeException('Use a relative local API or an HTTPS API base.');
file_put_contents(__DIR__.'/../www/config.json',json_encode(['public_api_base_url'=>$url],JSON_THROW_ON_ERROR));

