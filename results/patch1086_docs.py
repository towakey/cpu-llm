from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1085: scan第4ラウンド——chain compound extraction skip修正2件
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1086: chain第二clause adjunct-prefix strip(映画を見て母に手紙を送った)

- 問い: chain第二clauseのadjunct付きobjectが無索引になるwrite-ack lyingを解消できるか。
- 設計: prefix strip loop——`母に手紙`→母+手紙、`計測館で本`→計測館+本。で-headはchain loc skipの代替place key、に-headはchain語順recipient key。
- 発見: verb-anchored recipient extraction(#1081)はcanonical object-first語順のみ捕捉——chainのrecipient-first語順はstrip側でカバーが必要。
- pin flip: chain_place/game1085 skip-keepingはprecise stripにsupersede——意図的flip。
- 検証: game1086 fixture。event suite 1686 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1086/id1000
- 境界: chain plain query entailment、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1085: chain compound extraction skip修正'''
assert s.count(marker)==1
bullet='''- #1086: chain第二clause adjunct-prefix strip——`映画を見て母に手紙を送った`の手紙/母をstrip抽出、place/recipient keyも開通 ai-chat #1086/id1000
'''
s=s.replace(marker,bullet+marker,1)
s=s.replace('chain第二clause複合frame(\`映画を見て母に手紙を送った\`の手紙が無索引)、','',1)
p.write_text(s)
print('docs1086 inserted')
