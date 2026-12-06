<?php
declare(strict_types=1);
// Install in public_html; secrets/state are in private/zello-private.
ini_set('display_errors', '0');
umask(0077);
header('Content-Type: application/json');
header('Cache-Control: no-store');
header('Pragma: no-cache');
function respond(int $status, array $body): never {
    http_response_code($status); echo json_encode($body, JSON_THROW_ON_ERROR); exit;
}
function b64url(string $s): string { return rtrim(strtr(base64_encode($s), '+/', '-_'), '='); }
$dir = dirname(__DIR__) . '/private/zello-private';
try {
    if (strtolower($_SERVER['HTTPS'] ?? '') !== 'on' && ($_SERVER['HTTPS'] ?? '') !== '1') respond(403, ['error'=>'HTTPS required']);
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') { header('Allow: POST'); respond(405, ['error'=>'POST required']); }
    $auth = $_SERVER['HTTP_AUTHORIZATION'] ?? $_SERVER['REDIRECT_HTTP_AUTHORIZATION'] ?? '';
    if (!preg_match('/^Bearer ([a-zA-Z0-9_-]{1,48})\.([a-f0-9]{64})$/D', $auth, $m)) respond(401, ['error'=>'Unauthorized']);
    $cfg = json_decode(file_get_contents($dir.'/settings.json'), true, 32, JSON_THROW_ON_ERROR);
    $clients = json_decode(file_get_contents($dir.'/clients.json'), true, 32, JSON_THROW_ON_ERROR);
    $entry = $clients[$m[1]] ?? null;
    if (!is_array($entry) || !($entry['enabled'] ?? false) || !hash_equals($entry['sha256'], hash('sha256', $m[2]))) respond(401, ['error'=>'Unauthorized']);
    $ip = $_SERVER['REMOTE_ADDR'] ?? '';
    if (!empty($entry['ips']) && !in_array($ip, $entry['ips'], true)) respond(403, ['error'=>'Source not allowed']);
    $ttl = $cfg['ttl_seconds'] ?? 3600;
    if (!is_int($ttl) || $ttl < 60 || $ttl > 86400 || !is_string($cfg['issuer'] ?? null) || $cfg['issuer'] === '') throw new RuntimeException('Invalid server settings');
    // One persistent rate window per authorized gateway. Lock remains on a stable inode.
    $lock = fopen($dir.'/rate-'.$m[1].'.json', 'c+');
    if (!$lock || !flock($lock, LOCK_EX)) throw new RuntimeException('Rate state unavailable');
    try {
        $now = time(); $raw = stream_get_contents($lock); $state = $raw === '' ? [] : json_decode($raw, true, 8, JSON_THROW_ON_ERROR);
        $times = array_values(array_filter($state, static fn($t) => is_int($t) && $t > $now-60));
        if (count($times) >= 10) { header('Retry-After: 60'); respond(429, ['error'=>'Rate limited']); }
        $times[] = $now; $data = json_encode($times, JSON_THROW_ON_ERROR);
        if (!rewind($lock) || !ftruncate($lock,0) || fwrite($lock,$data) !== strlen($data) || !fflush($lock)) throw new RuntimeException('Rate state write failed');
    } finally { flock($lock, LOCK_UN); fclose($lock); }
    $key = openssl_pkey_get_private(file_get_contents($dir.'/private.pem'));
    if (!$key || openssl_pkey_get_details($key)['type'] !== OPENSSL_KEYTYPE_RSA) throw new RuntimeException('RSA key unavailable');
    $exp = time()+$ttl;
    $body = b64url(json_encode(['alg'=>'RS256','typ'=>'JWT'], JSON_THROW_ON_ERROR)).'.'.b64url(json_encode(['iss'=>$cfg['issuer'],'exp'=>$exp], JSON_THROW_ON_ERROR));
    if (!openssl_sign($body, $signature, $key, OPENSSL_ALGO_SHA256)) throw new RuntimeException('Signing failed');
    error_log('Zello token issued: gateway='.$m[1]);
    respond(200, ['auth_token'=>$body.'.'.b64url($signature), 'expires_at'=>$exp]);
} catch (Throwable $e) { error_log('Zello token service failure: '.get_class($e)); respond(503, ['error'=>'Token service unavailable']); }
