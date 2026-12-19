from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1208: list-etc/until-clause/tsutsu fusion guard

- 問い: list-etc/until-clause/tsutsu fusion clusterをclosureできるか。
- 発見: scan 209-210——`パンなど食べた`→`パンなどを食べた` etc-particle insertion、`泳ぐまでパンを食べた`→`ぐまでパン`+`泳食べた` total nonsense、`泳ぎつつ走った`→`泳ぎつつを走った` insertion。全てwrite-ack lying class。object list(`パンと牛乳`)は両object query開通をprobe確認し設計正常と判明。
- 設計: input guard 3件——(a)noun+など/等 insertionはlist machinery非対応でreject(などの/に/へは正当用法で除外)、(b)verb-dict+まで+object clauseはtruthful parse不能でreject(movement まではnoun+まで+intransitiveで構造非該当)、(c)つつ simultaneous insertion。初版はまで guardのverb接頭charsetミス(泳ぐのぐ前はkanji)をprobe検出し修正。
- 検証: bools false 0(環境artifact除く)、全battery green。
- 境界: until/tsutsuのtruthful coverage化は複文設計級。`映画を見るまでパンを食べた`はverbatim storeでしたがguardでhonest-None化——一貫性優先のmarginal loss。

'''
marker='## 2026-12-19 #1207:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1208 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1208: list-etc/until-clause/tsutsu fusion guard——`パンなどを食べた`/`ぐまでパン`/`泳ぎつつを走った` corruption clusterをinput guard honest-None化。ai-chat #1208/idXXX\n'
lines=t.split('\n')
for i,l in enumerate(lines):
    if l.startswith('- #1207:'):
        lines.insert(i,bullet)
        break
h.write_text('\n'.join(lines))
print('handover updated')
