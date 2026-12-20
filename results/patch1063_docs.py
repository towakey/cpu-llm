from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1062: negative quantity addition(昨日確認しなかった→いや、3時間確認しなかった)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1063: negative drop-wo companion steal修正(昨日母と確認しなかった)

- 問い: #1062で発見したwrite corruption——`昨日母と確認しなかった`/`昨日母と予約しなかった`が object `母と`のcanonical `昨日母とを確認しなかった`にcorruptionする(write-ack lying)——を修正できるか。
- 発見: negative write chainで drop-wo negative parseが suru negativeより先に走り、`Xと` companion fragmentを bare objectとしてstealしていた。positive chainは順序が違うため正しかった。練習/注文は drop-wo action未登録でたまたま正しかった。
- 設計: object nounはcompanion particle `と`で終わらないため、negative drop-wo parseで topic末尾 `と`をrejectし suru negative parseへdefer。hiragana-と終端object noun(こと等)は drop-wo objectとして非文法的inputなので影響なし。
- 検証: game1063 fixture(deepcopy isolation)。companion suru negative casual/polite/予約/練習、exact query echo、recall、real object drop preserved(`昨日母と映画確認しなかった`→`昨日映画を母と確認しなかった`)、quantity併存を pin。event suite 1664 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm): companion write avg 499.1ms(bare write control 542.0msと同程度、#1058 backlog negative pipeline scan costそのもの)、exact query avg 168.8ms、ai-chat #1063/id977
- 境界: positive bare targetへの polarity+quantity addition(全frame)、negative write pipeline cost、negative length/count suru、unit conversionは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1062: negative quantity addition'''
assert s.count(marker)==1
bullet='''- #1063: negative drop-wo companion steal修正——`昨日母と確認しなかった`が object `母と`にcorruptionしていたのを topic末尾`と`rejectで suru negative parseへ。positive bare target polarity+quantity addition、negative write pipeline costは残る ai-chat #1063/id977
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1063 inserted')
