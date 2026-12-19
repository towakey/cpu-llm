from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1209: duration+count double quantity guard

- 問い: duration+count double quantity(`2時間3回泳いだ`)のcorruptionをclosureできるか。
- 発見: scan 214——`昨日2時間3回泳いだ`→fake count key`3回`+nonsense insertion`3回を2時間泳いだ`(intransitive)、`昨日2時間3回確認した`→junk key`3回確認`(suru fusion)、`昨日2時間3回映画を見た`→surface reorder`3回2時間見た`(object——count correction機構と不整合)。count-first order(`3回2時間`)は全frame元来honest-None。
- 設計: input guardでuniform honest-None化——両量詞を保持するframeが存在せず、frame毎の挙動不一致(corruption/marginal reorder/reject)よりuniform拒否がtruthful。duration-only/count-only/composite duration(#1200)/movement countは全て無影響をpositive control確認。
- 検証: bools false 0(環境artifact除く)、全battery green。
- 境界: double quantity truthful coverage化はquantity pair metadata設計級。

'''
marker='## 2026-12-19 #1208:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1209 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1209: duration+count double quantity guard——`2時間3回泳いだ`→fake count key`3回`+nonsense insertion/`3回確認` junk key corruptionをuniform honest-None化。ai-chat #1209/idXXX\n'
marker2='- #1208:'
assert t.count(marker2)==1
t=t.replace(marker2,bullet+marker2,1)
h.write_text(t)
print('handover1209 updated')
