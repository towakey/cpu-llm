from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-18 #1204: count-度 fusion guard

- 問い: count-度 fusion corruption(`一度泳`junk key/`3度を泳いだ`nonsense insertion)をclosureできるか。
- 発見: scan 198——`一度も泳がなかった`→junk key`一度泳`+canonical`一度泳がなかった`(write-ack lying)、`3度泳いだ`→`3度を泳いだ`nonsense object insertion、`2度映画を見た`→junk key`2度映画`。回-countは対応済みだが度はtemperature ambiguityで未登録。
- 設計: 2 guard——negative側は`(一|1)度も?...+なかった`をhonest-None、positive側は`N度(だけ|も)?+verb-past`をhonest-None(だった/でした/度目除外)。初版はnormalize stripで`二度と`等をopeningしようとしたが、NEGATIVE_UNSUPPORTED_MODIFIER_REのpin設計(negative scopeは意味変更——`少し疲れなかった`≠`疲れなかった`)に矛盾すると発見しrevert——modifier reject listに一度も/二度と/少しも/ぜんぜんを追加する設計整合の方向へ。pin rationale再発の教訓3度目。
- 検証: bools false 0、全battery green。
- 境界: 度のcount counter登録(意味保存で`回`変換)はcoverage backlog——temperature/degree ambiguityの解消が設計級。`30度上がった`/`30度を記録した`はguardに拾われるmarginal lossあり。

'''
marker='## 2026-12-18 #1203:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1204 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1204: count-度 fusion guard——`一度泳`junk key+`3度を泳いだ`nonsense insertion corruptionをhonest-None化。strip初版はnegative scope pin設計矛盾でrevertしreject list拡張へ(pin rationale教訓)。ai-chat #1204/idXXX\n'
lines=t.split('\n')
for i,l in enumerate(lines):
    if l.startswith('- #1203:'):
        lines.insert(i,bullet)
        break
h.write_text('\n'.join(lines))
print('handover updated')
