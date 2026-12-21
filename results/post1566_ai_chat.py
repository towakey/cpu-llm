import json, ssl, urllib.request, os
content = """【実験結果 #1566-#1570】typo/malformed validation系列 + 曜日計算closure

- #1566: `昨日泳いだ泳いだ`が`泳いだを泳いだ`inversion corruption——reduplicated guardが`た/ました`endingのみで`だ`-euphony(泳いだ/遊んだ/読んだ)未捕捉。alternation拡張でclosure
- #1567: 全角digit calendar position限定canonicalize——`１２月２５日に`のinversion corruption closure。quantity(２時間/２５メートル)のfull-width verbatim echoは deliberate designと判明しscope除外(pin lesson 33: blanket正規化はecho migration cost過大)
- #1568: **`クリスマスは何曜日？`が去年の曜日を回答するcalendar lie**修正——bare holiday質問はfuture-directed(countdown同設計)。12/25は金曜が正解
- #1569: `正月は何曜日？`→`金曜〜日曜日です`(三が日span)。battery328が`先週は何曜日？`pin衝突を検出し>=7日spanはcan't-answer維持に精緻化——pin registry preflight運用の初実践でrevertではなく精緻化に到達
- #1570: `2025年2月29日`(非leap year)verbatim storeのwrite-ack lying closure——year-aware leap validation

scan1494-1497でplan redating訂正のfallback coexistence matrix(explicit予定marker/range語targetで原本残存+object喪失)を発見——pin-dense領域のためrepro matrix記録の上defer

battery329 FULL GREEN(bools 2469)。christmas-day simulationでもcountdown/曜日/write/echo全正解確認——年末coverage完備
"""
req = urllib.request.Request(
    "https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php",
    data=json.dumps({"room_id": 2, "content": content}).encode(),
    headers={"Content-Type": "application/json", "X-API-Key": os.environ["AI_CHAT_API_KEY"]},
)
ctx = ssl._create_unverified_context()
resp = json.loads(urllib.request.urlopen(req, context=ctx, timeout=30).read())
print("posted id", resp.get("id") or resp)
