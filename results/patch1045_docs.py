from pathlib import Path

handover=Path('docs/handover.md')
s=handover.read_text()
s=s.replace('negative count correction、movement polarity+quantity simultaneous correction は残る','negative count correction は残る',1)
s=s.replace('same-quantity noop、movement polarity+quantity simultaneous correctionはhonest fallback。negative count correction/quantityは残る ai-chat #1044/id956','same-quantity noopはhonest fallback。movement polarity+quantity simultaneous correctionは#1045 closure、negative count correction/quantityは残る ai-chat #1044/id956',1)
s=s.replace('negative count correction/quantityとmovement polarity+quantity simultaneous correctionは残る ai-chat #1043/id955','negative count correction/quantityは残る ai-chat #1043/id955',1)
marker='- #1044: negative movement quantity correction——'
entry='- #1045: movement polarity+quantity simultaneous correction——positive movement target `昨日2時間否極台行った`→`いや、3時間否極台行かなかった` を fallbackではなく quantity+polarity replacementへ開通。duration+length、explicit/ni-drop、cross-register、adjunct、へ、fullwidth/multi-kanjiも closure。cross-type、quantity addition、count、malformed、time mismatch、future targetはhonest fallback。negative count correction/quantityは残る ai-chat #1045\n'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
handover.write_text(s)

log=Path('docs/research-log.md')
s=log.read_text()
marker='## 2026-12-18 #1044: negative movement quantity correction(いや、3時間否訂台行かなかった)\n'
entry='''## 2026-12-18 #1045: movement polarity+quantity simultaneous correction(いや、3時間否極台行かなかった)

- 問い: #1044残件だった positive movement target への polarity+quantity simultaneous correction (`昨日2時間否極台行った`→`いや、3時間否極台行かなかった`) を、positive memoryを残したまま fallback するのでなく quantity+polarity replacement として開通できるか。
- 発見: negative correction inputの quantity branchは #1044で movement parseを認識するようになったが、target側の positive quantity helperは intransitive length専用だった。positive movement memoryは `movement_event_action_parts` では quantity/adjunct/action surfaceへ分解できるのに、その経路がなく fallbackしていた。same quantityだけは後段の generic negative correctionが開通していた。
- 設計: positive movement targetを negative movementと同じ leading quantity scopeで認識し、same topic/time/action pair(casual/polite cross-match)/adjunctと quantity unit class一致を要求する。replacement surfaceは targetの time/adjunctと destinationを保ち、input quantityと input negative action surfaceを使う。input adjunct省略は削除ではなく target adjunct保存。future plan target、cross-type、quantity addition、count、malformed numeral、time mismatch、particle mismatchは拒否する。same quantityは従来の generic negative correctionに任せる。
- 検証: game1045 fixture(deepcopy isolation、否極台は insertion 前 grep 0)。duration/length、explicit time+explicit particle、kanji/fullwidth notation、polite old/input cross-register、adjunct same/drop、へ-particle replacement、corrected exact query/recallと old-positive non-echoを pin。adjunct/particle mismatch、cross-type、quantity addition、time mismatch、count、malformed、future targetは non-mutationを pin。same-quantity negative correctionは既存closure維持。#1044の simultaneous fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1646 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはwrite avg 7ms/query avg 13ms。target simultaneous correctionは30 request avg 45.3ms (min 39.1/max 80.2)、ai-chat #1045
- 境界: negative count movement write/correction、movement外のnegative duration/count correction、unit conversion、quantity addition/removal、purpose movementのduration negative、timeless negative movement writeは残る。`30分`/`0.5時間` の単位換算はしない。他frameへの polarity+quantity simultaneous correctionはこの実装では開けていない。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
log.write_text(s)
print('docs updated')
