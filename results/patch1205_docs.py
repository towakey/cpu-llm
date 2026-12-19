from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1205: mimetic adverb steal batch

- 問い: reduplication mimetic steal corruption(`ふらふらを泳いだ`)をclosureできるか。
- 発見: scan 205——`ふらふら泳いだ`→`ふらふらを泳いだ`、`うろうろ泳いだ`→`うろうろを泳いだ`、`のそのそ泳いだ`→`そのそを泳いだ`(部分fusion)のnonsense surface cluster。line 6223のっXり構造guardはreduplication classを覆わない。
- 設計: manner drop哲学(#1199)でlead strip化——ふらふら/うろうろ/のそのそ/まったり/てくてく/ふらっと/ふらりをEVENT_LEAD_ADVERB_REに追加。coverage化も兼ねる(まったり/てくてくはhonest-Noneからの開通)。
- 検証: bools false 0(環境artifact除く)、全battery green。
- 境界: reduplication open classの残り(のらくら/ぶらぶら等)はscan依存。っXり構造guardとの使い分けは未整理——known common mimeticsはstrip、unknownはguard honest-Noneの2層。

'''
marker='## 2026-12-18 #1204:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1205 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1205: mimetic adverb steal batch——`ふらふらを泳いだ`系reduplication corruptionをlead strip化(manner drop哲学)でclosure+coverage化。ai-chat #1205/idXXX\n'
lines=t.split('\n')
for i,l in enumerate(lines):
    if l.startswith('- #1204:'):
        lines.insert(i,bullet)
        break
h.write_text('\n'.join(lines))
print('handover updated')
