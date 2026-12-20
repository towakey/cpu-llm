from pathlib import Path

handover=Path('docs/handover.md')
s=handover.read_text()
s=s.replace('negative count quantity、quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction は残る','negative count quantity、quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、non-movement negative duration correction は残る',1)
s=s.replace('negative count correction/quantityは残る ai-chat #1045/id957','negative count correction/quantityとnon-movement negative duration correctionは残る ai-chat #1045/id957',1)
s=s.replace('negative count correction/quantityは残る ai-chat #1044/id956','negative count correction/quantityとnon-movement negative duration correctionは残る ai-chat #1044/id956',1)
s=s.replace('negative count correction/quantityは残る ai-chat #1043/id955','negative count correction/quantityとnon-movement negative duration correctionは残る ai-chat #1043/id955',1)
marker='- #1045: movement polarity+quantity simultaneous correction——'
entry='- #1046: negative duration intransitive exact scope——`昨日2時間困らなかった`/`泳がなかった`/`走らなかった`/`働かなかった` を unsupported modifier fallbackではなく exact negative scopeとして開通。cross-notation、30分、polite、adjunctも closure。bare/different quantityはhonest fallback、same-quantity positiveはcontradiction echo。count/malformed/futureとnegative duration correctionは残る ai-chat #1046\n'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
handover.write_text(s)

log=Path('docs/research-log.md')
s=log.read_text()
marker='## 2026-12-18 #1045: movement polarity+quantity simultaneous correction(いや、3時間否極台行かなかった)\n'
entry='''## 2026-12-18 #1046: negative duration intransitive exact scope(昨日2時間困らなかった)

- 問い: positive duration intransitive (`昨日2時間泳いだ`) が既に開通しているのに、negative counterpart (`昨日2時間泳がなかった`) が write fallbackのままなのは何故か。length negative exact scope (#1024) と movement duration scope (#1043) の設計で、intransitive duration negativeも narrow exact scopeとして開通できるか。
- 発見: `parse_negative_intransitive_write` は quantityを length-onlyに制限していた。さらに unsupported modifier gateが duration/count tokenを見ると一律rejectし、#1043の例外は movement action partsだけを見ていたため intransitive durationを通さなかった。matcher側の negative exact quantity scopeと notation cross-matchは #1043で length+durationへ一般化済みで、writeを正しく開ければ query側の追加設計は不要だった。
- 設計: intransitive negative writeでは wellformed length/duration quantityだけを受け、countや malformed numeralは拒否する。unsupported modifier gateでは movement/intransitiveどちらの action partsからも leading quantityを取り、wellformed durationの場合だけ例外通過する。stored surfaceは入力 notationを保ち、exact negative queryだけが notation keyで cross-matchする。bare/different quantity queryには意味を広げない。positive same-quantity queryは従来通り negative surfaceを contradiction evidenceとしてechoする。
- 検証: game1046 fixture(deepcopy isolation。困りは fixed-stem exceptionで insertion 前 grep 0)。exact/fullwidth/multi-kanji cross-match、30分、polite casual cross-query、adjunct付き、recall、different/bare non-overanswer、same/different positive scopeを pin。`泳がなかった`/`走らなかった`/`働かなかった` の direct parseも pin。count/future/malformedは non-write、negative duration correctionと positive targetへの polarity+quantity simultaneous correctionは non-mutationを pin。#1024の `3分間泳がなかった` fallback pinは今回のcoverageとして write/parse成功へ更新。event suite 1647 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはwrite avg 8ms/query avg 12ms。target exact negative duration intransitive queryは30 request avg 17.4ms (min 10.9/max 41.3)、ai-chat #1046
- 境界: negative duration intransitive correction (`いや、3時間困らなかった`)、positive targetへの polarity+quantity simultaneous correction、object negative duration、negative count write/correction、unit conversion、quantity addition/removal、timeless negative writeは残る。`30分`/`0.5時間` の単位換算はしない。 adjunctなし queryは adjunct付き memoryへ届かない既存scopeを維持する。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
log.write_text(s)
print('docs updated')
