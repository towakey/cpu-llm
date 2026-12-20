from pathlib import Path
log=Path('docs/research-log.md')
s=log.read_text()
marker='## 2026-12-18 #1049: object negative duration exact scope(昨日2時間立体映画を見なかった)\n'
entry='''## 2026-12-18 #1050: object negative duration correction(いや、3時間記録映画を見なかった / いや、3時間見た)

- 問い: #1049残件だった object negative duration correction (`昨日2時間記録映画を見なかった`→`いや、3時間記録映画を見なかった` / `いや、3時間だけ`) を target replacementへ開通できるか。あわせて different-quantity positive inverse (`いや、3時間見た`) が independent positive writeを残す corruption を止められるか。
- 発見: negative correction input自体は #1049で parse可能だったが、target側 helperが intransitive/movementだけを見て object eventを認識なかった。object eventでは quantityが action slot (`parts[1]`) に入るため、既存の prefix-slot helperでは分解できない。positive inverseは same quantityだけ generic correctionが開通していたが、different quantityや guard mismatchでは `positive_correction_fallback_write` が correction-prefixed positiveを独立な truth assertionとして書き、negative memoryと矛盾する positive memoryを残していた。
- 設計: object eventの quantity/adjunct/actionを prefix+action両slotから分解する helperを置き、duration quantityに限定して negative targetを認識する。negative-negative correctionでは same topic(explicit object入力のみ)/time/action pair(register cross-match)/adjunct制約と duration unit class一致を要求し、quantityが変わる場合だけ既存surfaceの quantityを置換する。objectless入力は topic未指定の adjunctとして扱い、explicit object入力は同じtopicだけを許す。bare `だけ`/`だった` も同じscopeに載せる。positive inverseは polarity変更なので same quantityでも replacementを許し、targetの time/object prefix/adjunctを保って input quantity/action surfaceへ作り替える。guard failの quantity付きpositive correctionを independent writeすると矛盾が残るため、scoped negative object duration targetがある間は fallback writeを止めて honest fallbackにする。cross-type、count、malformed numeral、wrong time/adjunct/action、positive targetへの different-quantity negative correctionは開けない。
- 検証: game1050 fixture(deepcopy isolation。記録映画は insertion前 grep 0)。negative-negative explicit/objectless/canonical/bare `だけ`/`だった`、positive inverse explicit/objectless/canonical、corrected exact query/recallと old-query non-echo、clock preservation、30分、fullwidth notation、polite input/target cross-register、adjunct same/dropを pin。wrong time/adjunct/action、same-quantity negative noop、length/count cross-type、malformed numeral、positive target different-quantity negative correctionは non-mutation fallbackを pin。#1049の negative/bare correction fallback pinは今回の意図的coverageとして replacement期待へ更新。event suite 1651 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkは standard write avg 6-13ms/query avg 15-23ms。target correctionは negative-negative avg 58.7ms、positive inverse avg 50.5ms (intransitive negative control 17.9ms、object positive-positive control 19.2ms)で100ms以下、ai-chat #1050/id962
- 境界: positive object targetへの different-quantity negative correction、quantity addition/removal、object negative length/count、negative count、suru negative duration write/correction、unit conversion、timeless negative writeは残る。`30分`/`0.5時間`の単位換算はしない。no-quantity explicit positive inverse (`いや、記録映画を見た`) は narrow quantity scopeに乗らず independent positive writeが残ることを確認したが今回は未対処。`母と`付き object negative memoryが adjunct省略queryへechoする既存object adjunct leniencyも未変更で、negativeではentailment方向が逆なので truthfulness検討候補として残す。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
log.write_text(s)

hand=Path('docs/handover.md')
s=hand.read_text()
s=s.replace('negative count correction、object negative duration correction、suru negative duration write/correction、object negative adjunct entailment scope は残る','negative count correction、suru negative duration write/correction、object negative adjunct entailment scope、object negative no-quantity explicit positive inverse independent write は残る',1)
old='- #1049: object negative duration exact scope——`昨日2時間立体映画を見なかった` を object-first canonical exact negative memoryへ開通。leading/canonical/polite/30分/cross-notation/topic`は`/companion adjunct位置違いとsame-quantity positive contradictionも closure。bare/different quantityはhonest fallback。count/malformed/future/attributive/duplicate/wo-drop/suruとnegative duration correctionは残る ai-chat #1049/id961\n'
new='''- #1050: object negative duration correction——`昨日2時間記録映画を見なかった`→`いや、3時間記録映画を見なかった`/`いや、3時間だけ` と positive inverse `いや、3時間見た` を target replacementへ開通。explicit/objectless/canonical、clock/polite/notation/30分/adjunctも closure。guard fail positive quantity correctionの independent writeは抑制。positive target different-quantity negative correctionとno-quantity explicit positive inverseは残る ai-chat #1050/id962
- #1049: object negative duration exact scope——`昨日2時間立体映画を見なかった` を object-first canonical exact negative memoryへ開通。leading/canonical/polite/30分/cross-notation/topic`は`/companion adjunct位置違いとsame-quantity positive contradictionも closure。bare/different quantityはhonest fallback。count/malformed/future/attributive/duplicate/wo-drop/suruは残る、negative duration correctionは#1050 closure ai-chat #1049/id961
'''
assert s.count(old)==1
s=s.replace(old,new,1)
hand.write_text(s)
print('docs1050 inserted')
