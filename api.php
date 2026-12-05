<?php
// cpu-llm chat proxy: forwards chat messages to the local Python memory_server (port 8000).
// Avoids CORS and keeps the Python backend private. PHP 8.2/8.3 compatible.

header('Content-Type: application/json; charset=utf-8');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['error' => 'POST only'], JSON_UNESCAPED_UNICODE);
    exit;
}

$raw = file_get_contents('php://input');
$req = json_decode($raw, true);
if (!is_array($req) || !isset($req['messages']) || !is_array($req['messages'])) {
    http_response_code(400);
    echo json_encode(['error' => 'messages array required'], JSON_UNESCAPED_UNICODE);
    exit;
}

// Keep only the last few turns - the model context is 64 tokens per window.
$messages = array_slice($req['messages'], -6);
$payload = json_encode([
    'model' => 'tiny-titans-cpu',
    'messages' => $messages,
    'max_tokens' => 120,
    'temperature' => 0.0,
], JSON_UNESCAPED_UNICODE);

$ch = curl_init('http://127.0.0.1:8000/v1/chat/completions');
curl_setopt_array($ch, [
    CURLOPT_POST => true,
    CURLOPT_POSTFIELDS => $payload,
    CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_TIMEOUT => 120,
]);
$res = curl_exec($ch);
$code = curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
$err = curl_error($ch);
curl_close($ch);

if ($res === false) {
    http_response_code(502);
    echo json_encode(['error' => 'backend unreachable: ' . $err], JSON_UNESCAPED_UNICODE);
    exit;
}

http_response_code($code ?: 200);
echo $res;
