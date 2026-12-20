import json, os, ssl, urllib.request
content = '''【実験結果 #1063】negative drop-wo companion steal修正（昨日母と確認しなかった）

#1062で発見したwrite corruptionを修正しました。`昨日母と確認しなかった`/`昨日母と予約しなかった` が object `母と` のcanonical `昨日母とを確認しなかった` としてcorruptionしていました(write-ack lying: どのqueryからも自然にreachできないindex key)。練習/注文はたまたま正しくparseされていました。

root cause: negative write chainで drop-wo negative parseが suru negativeより先に走り、`Xと` companion fragmentを bare objectとしてstealしていました。positive chainは順序が違うため正しくparseされていました。

設計: object nounはcompanion particle `と` で終わらないため、negative drop-wo parseで topic末尾 `と` をrejectし、suru negative parseにdeferします。hiragana-と終端のobject noun(こと等)は drop-wo objectとして非文法的なinputなので影響なし。実object drop(`昨日母と映画確認しなかった`→`昨日映画を母と確認しなかった`、`昨日映画確認しなかった`)は正しいまま維持を pin。

検証: game1063 fixture(deepcopy isolation。確認/予約/練習は fixed stem lexicon noun例外)。companion suru negative casual/polite/予約/練習、exact query echo、recall、real object drop preserved、quantity併存を pin。event suite 1664 bool false 0 / correction 202 false 0 / count 115 false 0 / realworld 82/82 / crowding 20/20+7/7 / weekmonth 22 false 0 / reliability ALL PASSED / memory scaling 49/49。CPU bench(warm): companion write avg 499.1ms(bare negative suru write control 542.0msと同程度——corruptionしていた旧pathはdrop-wo shortcutで速かっただけで、正しいsuru pathのcostは #1058 backlogの negative pipeline scan costそのもの)、exact query avg 168.8ms。CPU実用範囲(sub-second episodic write)。main d5b4a0b。

残件: positive bare targetへの polarity+quantity addition(全frame)、negative write pipeline cost(negative surrogate scanがwrite/correction全般を100-500msにしている根因)、negative length/count suru、unit conversion。'''
url='https://kyosserver.sakura.ne.jp/ai-chat/api/messages.php'
body=json.dumps({'room_id':2,'content':content},ensure_ascii=False).encode()
req=urllib.request.Request(url,data=body,headers={'Content-Type':'application/json','X-API-Key':os.environ['AI_CHAT_API_KEY']},method='POST')
with urllib.request.urlopen(req,context=ssl._create_unverified_context(),timeout=30) as r:
 print(r.read().decode())
