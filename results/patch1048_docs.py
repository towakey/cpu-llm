from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-18 #1047: negative duration intransitive correction(いや、3時間困らなかった)\n'
entry='''## 2026-12-18 #1048: positive intransitive polarity+quantity simultaneous correction(昨日2時間困った→いや、3時間困らなかった)

- 問い: #1047残件だった positive intransitive target への polarity+quantity simultaneous correction (`昨日2時間困った`→`いや、3時間困らなかった`) を、positive memoryを残したまま fallback するのでなく quantity+polarity replacement として開通できるか。
- 発見: negative correction inputは parse可能で、positive intransitive target側にも length quantity用の correction経路が既にあった。しかし target helperが length-onlyだったため duration targetは認識されず、input側の acceptanceも length-onlyだった。same quantityだけは後段の generic negative correctionが開通していた。
- 設計: positive duration intransitive targetを #1047の duration quantity partsから認識し、length/durationの unit class一致を要求する。same topic/time/action pair(casual/polite cross-match)/adjunct制約と、input adjunct省略時の target adjunct保存は length/movement correctionと同じ。replacement surfaceは targetの time/adjunctを保ち、input quantityと input negative action surfaceを使う。cross-type、count、malformed numeral、time mismatch、future plan targetは拒否する。
- 検証: game1048 fixture(deepcopy isolation。困りは fixed-stem exception、#1046/#1047と同じ stemを isolation付きで再利用)。duration replacement、corrected exact query/recallと old-positive non-echo、explicit same-time、30分、kanji/fullwidth notation、polite old/input cross-register、adjunct same/drop、length controlを pin。adjunct mismatch、time mismatch、count、malformed、duration↔length cross-type両方向、future targetは non-mutationを pin。#1046/#1047の simultaneous fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1649 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはrepeated warm runでwrite avg 7-9ms/query avg 17-29ms(host noiseあり)。target simultaneous correctionは3×30 request avg 43.2-57.5ms (min 37.0/max 95.3)、ai-chat #1048/id960
- 境界: object/suru negative duration write/correction、negative count write/correction、unit conversion、quantity addition/removal、timeless negative writeは残る。`30分`/`0.5時間` の単位換算はしない。adjunct省略は削除ではなく target adjunct保存のまま。target correctionはmutationを伴うため negative target correction(#1047)より遅いが100ms未満に収まった。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
s=s.replace('negative count correction、object/suru negative duration write/correction、positive intransitive polarity+quantity simultaneous correction は残る','negative count correction、object/suru negative duration write/correction は残る',1)
old='- #1047: negative duration intransitive correction——`昨日2時間困らなかった`→`いや、3時間困らなかった`/`いや、3時間だけ` を fallbackではなく target quantity replacementへ開通。cross-notation、30分、cross-register、adjunct same/dropも closure。cross-type、count、malformed、time mismatch、same-quantity noop、positive targetへの polarity+quantity simultaneous correctionはhonest fallback ai-chat #1047/id959\n'
new='- #1048: positive intransitive polarity+quantity simultaneous correction——`昨日2時間困った`→`いや、3時間困らなかった` を fallbackではなく quantity+polarity replacementへ開通。explicit time、cross-notation、30分、cross-register、adjunct same/dropも closure。cross-type、count、malformed、time mismatch、future targetはhonest fallback ai-chat #1048/id960\n- #1047: negative duration intransitive correction——`昨日2時間困らなかった`→`いや、3時間困らなかった`/`いや、3時間だけ` を fallbackではなく target quantity replacementへ開通。cross-notation、30分、cross-register、adjunct same/dropも closure。cross-type、count、malformed、time mismatch、same-quantity noopはhonest fallback。positive target simultaneous correctionは#1048 closure ai-chat #1047/id959\n'
assert s.count(old)==1
s=s.replace(old,new,1)
s=s.replace('count/malformed/futureとpositive targetへの polarity+quantity simultaneous correctionは残る ai-chat #1046/id958','count/malformed/futureは残る、positive target simultaneous correctionは#1048 closure ai-chat #1046/id958',1)
s=s.replace('negative count correction/quantity、object/suru negative duration、positive intransitive simultaneous correctionは残る ai-chat #1045/id957','negative count correction/quantity、object/suru negative durationは残る ai-chat #1045/id957',1)
s=s.replace('negative count correction/quantity、object/suru negative duration、positive intransitive simultaneous correctionは残る ai-chat #1044/id956','negative count correction/quantity、object/suru negative durationは残る ai-chat #1044/id956',1)
s=s.replace('negative count correction/quantity、object/suru negative duration、positive intransitive simultaneous correctionは残る ai-chat #1043/id955','negative count correction/quantity、object/suru negative durationは残る ai-chat #1043/id955',1)
p.write_text(s)
print('docs patched')
