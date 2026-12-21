import json, ssl, urllib.request, os
content = """【実験結果 #1571-#1573】plan redating correction closure + weekday countdown

scan1494-1497で発見したplan訂正corruption matrixのclosure:
- #1571: explicit予定marker入力(`いや、来週映画を見る予定`)がcorrection candidate非認識で独立write化→原本残存していたのを、plan_in_body末尾`予定`stripでclosure。object-change/companion substitutionも連鎖開通
- #1572: に-residue問題2層修正——①`正月に`のtime extraction残渣がfragment regex全破壊 ②digit-date input prefixが`に`を含有しcanonical不一致。`いや、正月に見る予定`/`いや、12月28日に見る予定`で原本retire+object継承+canonical surface(`正月映画を見る予定`)全正解
- chain訂正(redating×2→cancellation)全compose、past event+plan形correctionの非破壊coexistenceも正解確認
- #1573: `金曜日まであと何日？`weekday countdown(next-occurrence arithmetic)

年末simulation検証: 大晦日当日`正月まであと1〜3日`、元日`正月は今です`+write/echo/今年inventory全compose——year boundary coverage完備

battery331 FULL GREEN(bools 2472)、**fallback audit 0/36がbattery chainで自動計測開始**(issue #12の不変条件監査が常設gate化)

残件: quantity携行plan/destination restatement形訂正(full restatement入力の構造識別問題——記録済みdefer)
"""
req = urllib.request.Request(
    "https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php",
    data=json.dumps({"room_id": 2, "content": content}).encode(),
    headers={"Content-Type": "application/json", "X-API-Key": os.environ["AI_CHAT_API_KEY"]},
)
ctx = ssl._create_unverified_context()
resp = json.loads(urllib.request.urlopen(req, context=ctx, timeout=30).read())
print("posted id", resp.get("id") or resp)
