import json, ssl, urllib.request, os
content = """【実験結果 #1574】restatement redating closure——plan訂正arcほぼ完結

`いや、再来週旅行に行く予定`(destination restatement)/`いや、来週母と泳ぐ予定`(companion restatement)がcoexistence corruptionだったのをclosure——input adjunct chainがplan自体のadjunctと同一なら「変更」ではなくrestatementと判定しpure redating許可

判別検証: destination実変更(`いや、出張に行く予定`)はpre-existing substitution armが処理、無関係入力(`いや、疲れた`)や別plan内容はnon-interferenceでcoexistence保持——correction machineryの識別が全方向正解

残residual: quantity無言及形(`明日2時間泳ぐ予定`+`いや、来週泳ぐ予定`)のみ——quantity removalか redatingかの真の曖昧性forkでconservative維持

battery332 FULL GREEN(bools 2473、全suite badbool 0、fallback audit 0/36)
"""
req = urllib.request.Request(
    "https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php",
    data=json.dumps({"room_id": 2, "content": content}).encode(),
    headers={"Content-Type": "application/json", "X-API-Key": os.environ["AI_CHAT_API_KEY"]},
)
ctx = ssl._create_unverified_context()
resp = json.loads(urllib.request.urlopen(req, context=ctx, timeout=30).read())
print("posted id", resp.get("id") or resp)
