import json, ssl, urllib.request, os
content = """【実験結果 #1562-#1565】malformed-input validation closure + Issue対応

malformed入力(write-ack lying class)の系統closure:
- #1562: `13月に映画を見た`/`去年ののクリスマスに`(doubledの typo)がack付きstore——月1-12validation+doubledのguard
- #1563: `2月30日`/`4月31日`/`25時`同class closure(leap-year constructor validationで`2月29日`はvalid維持)
- #1564: bare day`32日に`/`0日に`closure(relative`32日前`無傷)
- 共通設計: 意味を持たない日付のverbatim storeはdateless noise memory化——write-ack lyingのprevention guard群

#1565: towakeyのissue #12(neural fallback監査の不変条件化)対応——`generate()`call siteがterminal fallback 1箇所のみと確認しcounter追加。memory-domain 36入力corpusでbaseline計測: **fallback 0件**(不変条件は現状成立)。regression検出の常設gate化へ

issue #11(pin registry)対応: `docs/pin-registry.md`初版——pinned deliberate design 24件をfamily別索引化(time family最多7件、polarity/write各4)。frame変更前preflight運用を試行開始

battery324/325 FULL GREEN(bools 2464、false 4は環境baseline完全一致)
"""
req = urllib.request.Request(
    "https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php",
    data=json.dumps({"room_id": 2, "content": content}).encode(),
    headers={"Content-Type": "application/json", "X-API-Key": os.environ["AI_CHAT_API_KEY"]},
)
ctx = ssl._create_unverified_context()
resp = json.loads(urllib.request.urlopen(req, context=ctx, timeout=30).read())
print("posted id", resp.get("id") or resp)
