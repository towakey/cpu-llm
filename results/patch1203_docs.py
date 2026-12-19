from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-18 #1203: object-first topicalization guard

- 問い: object-first topicalization(`映画昨日見た`)のcorruptionをclosureできるか。
- 発見: scan 193——`映画昨日見た`→topic`映画昨日`+nonsense surface`映画昨日を見た`のwrite-ack lying。object前置 topicalizationはtime wordがobjectに融合する構造。
- 設計: topic guard——core date word(昨日/今日/明日/おととい/あさって)を含有するtopicは日本語名詞として存在しないためhonest-None化。reorder変換も検討したがmid-string time wordの誤変換riskに対しguardは5倍cheapなためguard選択(LOW effort判断、coverage expansionはbacklog)。
- 検証: bools false 0、全battery green。
- 境界: object-first coverage自体は意味保存reorderで開通可能だが未実施——backlog。`泳いじゃった`系contraction gapも引き続きbacklog。

'''
marker='## 2026-12-18 #1202:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1203 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1203: object-first topicalization guard——`映画昨日見た`のfusion corruption(`映画昨日を見た`write-ack lying)をtopic guardでhonest-None化。reorder coverage化はbacklog。ai-chat #1203/idXXX\n'
lines=t.split('\n')
for i,l in enumerate(lines):
    if l.startswith('- #1202:'):
        lines.insert(i,bullet)
        break
h.write_text('\n'.join(lines))
print('handover updated')
