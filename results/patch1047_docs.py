from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-18 #1046: negative duration intransitive exact scope(昨日2時間困らなかった)\n'
entry='''## 2026-12-18 #1047: negative duration intransitive correction(いや、3時間困らなかった)

- 問い: #1046残件だった negative duration intransitive correction (`昨日2時間困らなかった`→`いや、3時間困らなかった`) を、independent write/fallbackではなく既存 negative memory の quantity replacement として開通できるか。bare correction (`いや、3時間だけ`) も同じ scopeに載るか。
- 発見: correction inputは #1046 で parse可能だったが、target側の quantity helperが negative length intransitive専用だった。full-action correction branchと bare duration correction branchの両方が duration targetを認識せず、memoryを残したまま fallbackしていた。quantity replacement自体は `duration_replaced_event_text` が既に duration surfaceを正しく書き換えた。
- 設計: negative duration intransitive targetを leading quantity付き action partsとして認識し、length/durationの unit class一致を共有helperで要求する。same topic/time/action pair(register cross-match)/adjunct制約は length correctionと同じで、input adjunct省略は target adjunctを保存する。bare quantity correctionも negative duration targetへ限り同じ replacementを許す。cross-type、count、malformed numeral、time mismatch、same-quantity noop、positive targetへの polarity+quantity simultaneous correctionは開けない。
- 検証: game1047 fixture(deepcopy isolation。困りは fixed-stem exception、#1046と同じ stemを isolation付きで再利用)。full-action/bare `だけ`/`だった` replacement、corrected exact query/recallと old-query non-echo、30分、kanji/fullwidth notation、polite old/input cross-register、adjunct same/dropを pin。adjunct mismatch、time mismatch、same quantity、count、malformed、duration↔length cross-type両方向、positive targetへの polarity+quantity simultaneous correctionは non-mutationを pin。positive target same-quantity negative correctionと length negative controlは既存closure維持。#1046の negative correction fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1648 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはrepeated warm runでwrite avg 6-8ms/query avg 12-15ms。target negative duration intransitive correctionは3×30 request avg 16.2-20.5ms (min 14.3/max 63.0)、ai-chat #1047/id959
- 境界: positive intransitive targetへの polarity+quantity simultaneous correction (`昨日2時間困った`→`いや、3時間困らなかった`)、object/suru negative duration write/correction、negative count write/correction、unit conversion、quantity addition/removal、timeless negative writeは残る。`30分`/`0.5時間` の単位換算はしない。adjunct省略は削除ではなく target adjunct保存のまま。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('negative count quantity、quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、non-movement negative duration correction は残る','negative count quantity、quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、object/suru negative duration write/correction、positive intransitive polarity+quantity simultaneous correction は残る',1)
old='- #1046: negative duration intransitive exact scope——`昨日2時間困らなかった`/`泳がなかった`/`走らなかった`/`働かなかった` を unsupported modifier fallbackではなく exact negative scopeとして開通。cross-notation、30分、polite、adjunctも closure。bare/different quantityはhonest fallback、same-quantity positiveはcontradiction echo。count/malformed/futureとnegative duration correctionは残る ai-chat #1046/id958\n'
new='- #1047: negative duration intransitive correction——`昨日2時間困らなかった`→`いや、3時間困らなかった`/`いや、3時間だけ` を fallbackではなく target quantity replacementへ開通。cross-notation、30分、cross-register、adjunct same/dropも closure。cross-type、count、malformed、time mismatch、same-quantity noop、positive targetへの polarity+quantity simultaneous correctionはhonest fallback ai-chat #1047/id959\n- #1046: negative duration intransitive exact scope——`昨日2時間困らなかった`/`泳がなかった`/`走らなかった`/`働かなかった` を unsupported modifier fallbackではなく exact negative scopeとして開通。cross-notation、30分、polite、adjunctも closure。bare/different quantityはhonest fallback、same-quantity positiveはcontradiction echo。count/malformed/futureとpositive targetへの polarity+quantity simultaneous correctionは残る ai-chat #1046/id958\n'
assert s.count(old)==1
s=s.replace(old,new,1)
s=s.replace('negative count correction/quantityとnon-movement negative duration correctionは残る ai-chat #1045/id957','negative count correction/quantity、object/suru negative duration、positive intransitive simultaneous correctionは残る ai-chat #1045/id957',1)
s=s.replace('negative count correction/quantityとnon-movement negative duration correctionは残る ai-chat #1044/id956','negative count correction/quantity、object/suru negative duration、positive intransitive simultaneous correctionは残る ai-chat #1044/id956',1)
s=s.replace('negative count correction/quantityとnon-movement negative duration correctionは残る ai-chat #1043/id955','negative count correction/quantity、object/suru negative duration、positive intransitive simultaneous correctionは残る ai-chat #1043/id955',1)
p.write_text(s)
print('docs patched')
