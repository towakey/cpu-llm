# apply AFTER battery426 completes — research-log entries for #1674-#1676
entry = '''
### experiment #1674 (2026-12-22): work-end phrase-keyed conversion——theorem positive confirmation

`しごとおわった`/`ばいとおわった`/`がっこうおわった`(仕事終わり記録、daily-log頻出)をnoun-phrase keyed conversionで開通。**bareおわった conversionは分離copy probeで`つかいおわった`junk-write regressionを事前検出し中止**——conversion安全性定理(compound-verb語尾不能)のpositive確認事例。使い終わった-class compoundsはsuffix共有するためbare不能、noun-keyingはcompound stem prefixしない安全類型

### experiment #1675 (2026-12-22): はなし junk-topic closure

`はなしした`がleading-は stripで`なし`topic+`昨日なしした`nonsense surface write-ack lying(severe)。phrase-keyed conversionでstrip preempt。bareはなしは放し/離しhomophoneでsuru-phrase shapes限定。はなたば/はちみつ/はんばーぐ等のleading-は familyは引き続きdocumented backlog(root fixはstrip machinery deep arc)

### experiment #1676 (2026-12-22): online ordering fix

`おんらいんかいぎ`が`おんLINEかいぎ`mixed-script junk topic化——らいん→LINE conversionがおんらいん内部で発火するordering artifact。longer-first ordering原則でおんらいん→オンラインを先行変換
'''
src = open('docs/research-log.md').read()
open('docs/research-log.md','a').write(entry)
print('docs appended')
