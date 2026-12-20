from pathlib import Path
log=Path('docs/research-log.md')
s=log.read_text()
marker='## 2026-12-18 #1050: object negative duration correction(いや、3時間記録映画を見なかった / いや、3時間見た)\n'
entry='''## 2026-12-18 #1051: positive object polarity+quantity simultaneous correction(昨日2時間短篇映画を見た→いや、3時間短篇映画を見なかった)

- 問い: #1050残件だった positive object targetへの polarity+quantity simultaneous correction (`昨日2時間短篇映画を見た`→`いや、3時間短篇映画を見なかった`) を、positive memoryを残したまま fallback するのでなく quantity+polarity replacement として開通できるか。
- 発見: negative correction inputは #1049/#1050で parse可能で、negative target側の object duration correctionもあった。しかし positive object target側は intransitive/movement用 helperだけで、object eventの quantityが action slot (`parts[1]`) に入る shapeを認識しなかった。same quantityの polarity-only correctionと bare quantity retune (`いや、3時間だけ`→positiveのまま quantity置換) は既存経路で開通していた。
- 設計: positive object duration targetを #1050の object quantity partsから認識し、same topic(explicit object入力のみ)/time/action pair(polarity cross-match)/adjunct制約と duration unit class一致を要求する。replacement surfaceは targetの time/object prefix/adjunctを保ち、input quantityと input negative action surfaceを使う。objectless入力は topic未指定の correction inputとして扱い、explicit object入力は同じtopicだけを許す。input adjunct省略は削除ではなく target adjunct保存。quantityが変わる simultaneous correctionだけをこの経路で扱い、same quantityは既存 generic negative correction、bare `だけ`は polarityを変えない既存positive quantity retuneに残す。cross-type、count、malformed numeral、time mismatch、wrong object/action/adjunct、quantity addition、future plan targetは開けない。
- 検証: game1051 fixture(deepcopy isolation。短篇映画は insertion前 grep 0)。explicit/objectless/canonical correction、corrected exact negative query/positive contradiction query/recallと old-positive non-echo、explicit same-time、30分、fullwidth notation、polite input/target cross-register、adjunct same/explicit/drop、clock+adjunct preservation、topic `は`を pin。wrong time/object/action/adjunct、length/count cross-type、malformed numeral、quantity addition、future targetは non-mutation fallbackを pin。same-quantity negative correctionと bare positive quantity retuneは既存closure維持。#1050/#1049の positive target different-quantity negative correction fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1652 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 6-7ms/query avg 12-17ms。target simultaneous correctionは repeated 3xで avg 56.8-59.2ms (object negative-negative control avg 45.3-47.3ms、intransitive simultaneous control avg 44.9-47.0ms)。host noiseでmax 203.0msを観測、ai-chat #1051/id963
- 境界: quantity addition/removal、object negative length/count、negative count、suru negative duration write/correction、unit conversion、timeless negative writeは残る。`30分`/`0.5時間`の単位換算はしない。no-quantity explicit positive inverse (`いや、短篇映画を見た`) は narrow quantity scopeに乗らず independent positive writeが残る境界は未対処。`母と`付き object negative memoryが adjunct省略queryへechoする既存object adjunct leniencyも未変更。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
s=s.replace('positive object targetへの different-quantity negative correction、quantity addition/removal、object negative length/count、negative count、suru negative duration write/correction、unit conversion、timeless negative writeは残る。','quantity addition/removal、object negative length/count、negative count、suru negative duration write/correction、unit conversion、timeless negative writeは残る。positive object targetへの different-quantity negative correctionは#1051 closure。',1)
log.write_text(s)

hand=Path('docs/handover.md')
s=hand.read_text()
old='- #1050: object negative duration correction——`昨日2時間記録映画を見なかった`→`いや、3時間記録映画を見なかった`/`いや、3時間だけ` と positive inverse `いや、3時間見た` を target replacementへ開通。explicit/objectless/canonical、clock/polite/notation/30分/adjunctも closure。guard fail positive quantity correctionの independent writeは抑制。positive target different-quantity negative correctionとno-quantity explicit positive inverseは残る ai-chat #1050/id962\n'
new='''- #1051: positive object polarity+quantity simultaneous correction——`昨日2時間短篇映画を見た`→`いや、3時間短篇映画を見なかった` を target quantity+polarity replacementへ開通。explicit/objectless/canonical、clock/polite/notation/30分/adjunctも closure。wrong time/object/action/adjunct、cross-type、quantity addition、future targetはhonest fallback。no-quantity explicit positive inverseは残る ai-chat #1051/id963
- #1050: object negative duration correction——`昨日2時間記録映画を見なかった`→`いや、3時間記録映画を見なかった`/`いや、3時間だけ` と positive inverse `いや、3時間見た` を target replacementへ開通。explicit/objectless/canonical、clock/polite/notation/30分/adjunctも closure。guard fail positive quantity correctionの independent writeは抑制。positive target different-quantity negative correctionは#1051 closure、no-quantity explicit positive inverseは残る ai-chat #1050/id962
'''
assert s.count(old)==1
s=s.replace(old,new,1)
hand.write_text(s)
print('docs1051 inserted')
