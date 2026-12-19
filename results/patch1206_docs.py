from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1206: かけて duration conversion

- 問い: かけて duration(`2時間かけて泳いだ`)をcoverage化できるか。
- 発見: scan 205——`2時間かけて泳いだ`→honest-None、`1時間かけて計測館に行った`→junk key`かけて計測館`のwrite-ack lying corruption(movement fusion)。
- 設計: 構造判別——duration-useかけるは時間量詞(時間/分/時間半)の直後にのみ現れ、verb-use(眼鏡をかけて)は時間量詞に続かない。`N時間かけて`→`N時間`の意味保存変換でintransitive/movement両開通、correction機構に無償compose。
- 検証: bools false 0(環境artifact除く)、全battery green。
- 境界: `3時間かかった`(duration-as-subject)は別構文でhonest-None維持。`かけて`te-chain verb-useとの相互作用は量詞条件で構造回避済み。

'''
marker='## 2026-12-19 #1205:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1206 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1206: かけて duration conversion——`2時間かけて泳いだ`coverage化+`かけて計測館`fusion corruption closure。量詞条件でverb-useと構造判別。ai-chat #1206/idXXX\n'
lines=t.split('\n')
for i,l in enumerate(lines):
    if l.startswith('- #1205:'):
        lines.insert(i,bullet)
        break
h.write_text('\n'.join(lines))
print('handover updated')
