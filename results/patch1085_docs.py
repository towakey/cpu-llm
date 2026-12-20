from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1084: adjunct付きたり write(母と泳いだりした)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1085: scan第4ラウンド——chain compound extraction skip修正2件

- 問い: compound-index拡大後にchain surfaceでwrite-ack lyingが残るか。
- 発見: (1)nagara/zuni surfaceでchain-skip regexが誤matchしloc抽出全体skip、(2)chained transferでrecipient抽出がskip後段。両方ackなのにdenial。
- 設計: nagara/zuniはsingle-occurrenceなのでchain-skip exempt。recipient抽出はverb-anchored preciseなのでskip前へ。真のte-chain skipは維持。
- 判断: negative count write(`3回泳がなかった`)はexact countをassertしない意味曖昧なのでhonest reject妥当——closure。
- 検証: game1085 fixture。event suite 1685 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1085/id999
- 境界: chain第二clause複合frame、chain plain query entailmentは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1084: adjunct付きたり write'''
assert s.count(marker)==1
bullet='''- #1085: chain compound extraction skip修正——nagara/zuni place adjunctとchained transfer recipientのwrite-ack lying 2件 ai-chat #1085/id999
'''
s=s.replace(marker,bullet+marker,1)
s=s.replace('negative count movement write(意味曖昧でhonest reject妥当か)、','chain第二clause複合frame(`映画を見て母に手紙を送った`の手紙が無索引)、',1)
p.write_text(s)
print('docs1085 inserted')
