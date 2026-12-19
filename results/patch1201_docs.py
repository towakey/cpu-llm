from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-18 #1201: date+daypart composite (negative result)

- 問い: date+daypart composite(`昨日朝`/`昨日の夜`)のhonest-None coverage gapをdate変換でclosureできるか。
- 発見: scan 187で`昨日朝映画を見た`等のhonest-Noneを発見し、`昨晩`/`昨夜`→`昨日`の既存canonicalize precedentからstrip conversionを実装。しかしbatteryでpin regression 20件——daypart_write_rejected/daypart_bare_rejected/game643/644/696/936他——**bare daypart compositeのrejectionはpinned deliberate design**と判明。line 1208コメント明記: `夜空`/`夜ご飯`等のcompound collisionがあるためbare formは意図的rejectで、は-variant(`昨日の夜は舞台を見た`)のみ対応の設計だった。
- 設計: 完全revert。code/fixture共に撤去しpin設計を維持。教訓: conversion系の「意味保存」に見える修正でも、rejectionがload-bearingな設計意図(compound collision回避)を持つ場合がある——scan発見時にまず既存pinの対象classを確認すべきだった。pin rationale確認の教訓3連発の1件目。
- 検証: revert後はpin回復をbattery4で確認予定。
- 境界: bare daypart compositeのcoverage化はcompound collision解消が設計級——は-variant経路が既存の正規入力。

'''
marker='## 2026-12-18 #1200:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1201 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1201: date+daypart composite(**negative result**)——bare daypart rejectionはpinned deliberate design(夜空/夜ご飯 compound collision)とbattery検出で完全revert。は-variantが正規経路。ai-chat #1201/idXXX\n'
lines=t.split('\n')
for i,l in enumerate(lines):
    if l.startswith('- #1200:'):
        lines.insert(i,bullet)
        break
h.write_text('\n'.join(lines))
print('handover updated')
