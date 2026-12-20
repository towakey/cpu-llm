from pathlib import Path

handover=Path('docs/handover.md')
s=handover.read_text()
s=s.replace('pre-object/objectless counter ambiguity、negative duration movement は残る','pre-object/objectless counter ambiguity、negative duration/count correction、negative count quantity は残る',1)
s=s.replace('unit conversionとnegative duration movementは残る ai-chat #1040/id952','unit conversionとnegative duration/count correction、negative count quantityは残る ai-chat #1040/id952',1)
s=s.replace('negative duration movement writeは残る ai-chat #1041/id953','negative duration/count correctionとnegative count quantityは残る ai-chat #1041/id953',1)
s=s.replace('negative duration movementは残る ai-chat #1042/id954','negative duration/count correctionとnegative count quantityは残る ai-chat #1042/id954',1)
marker='- #1042: future ni-drop exact quantity query——'
entry='- #1043: negative duration movement exact scope——`昨日2時間否測台行かなかった` を fake stem/fused topic ではなく bare destination index+canonical `に` negative movement として開通。exact negative/positive contradiction、cross-notation、explicit/drop/polite、adjunct/へ/30分も closure。bare/different quantity は scope 拡大せず honest fallback。no-quantity/length ni-drop destination index、bare `行った？` contradiction echoも修復。negative duration/count correctionとnegative count quantityは残る ai-chat #1043\n'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
handover.write_text(s)

log=Path('docs/research-log.md')
s=log.read_text()
marker='## 2026-12-17 #1042: future ni-drop exact quantity query(明日2時間予測台行く？)\n'
entry='''## 2026-12-18 #1043: negative duration movement exact scope(昨日2時間否測台行かなかった)

- 問い: #1041/#1042 の残件だった negative duration movement (`昨日2時間測時台行かなかった`) を、write-ack lying や過剰 entailment なしに exact negative scope として書き、natural query から届けられるか。
- 発見: explicit negative movement parserは quantity を一律 reject していた。ni-drop negativeは quantity+destination が fused topic になり、quantityなしでも fake stem `行き` に index されて destination recall へ届かなかった。さらに unsupported modifier gate が duration/count negative movementを一律に閉じていた。matcher側の exact negative quantity scopeは length-onlyで、数値表記 cross-matchも length-onlyだった。explicit length negative movementは既に write可能だったが、同じく fake stem `行き` 側へ落ちていた。purpose movement (`2時間映画見に行かなかった`) に quantity を残すと意味がずれるため、単に通すだけでは unsafe だった。
- 設計: explicit negative movementでは wellformed length/duration quantityだけを受け、canonical eventに quantityを残す。purpose-splitを伴う quantity movementは conservative に rejectする。ni-drop negativeは positive frameと同じ companion/clock/manner/tadj/quantity extractionを行い、bare destination topicへ indexする。これにより no-quantityとlength ni-drop/explicit negative movementの fake stem indexも修正した。unsupported modifier gateは、実際に parseできた movementの leading quantityが wellformed durationの場合だけ通し、count/degree/nonmovement negativeは従来通り fallbackにする。negative exact scopeは length+durationへ広げ、`quantity_notation_scope_key` の notation equalityで `2時間`/`二時間`/`２時間` を跨ぐ。stored surfaceは書き換えない。bare positive stem query (`行った？`) では destination index化で失われる contradiction evidenceを避けるため、negative movement eventだけを scanして既存の truthful echoを維持する。malformed `十十時間` は writeしない。
- 検証: game1043 fixture(deepcopy isolation、否測台は insertion 前 grep 0)。ni-drop/explicit writeが canonical `に`+bare destination index、exact/drop/explicit/fullwidth/multi-kanji/polite query cross-match、same-quantity positive contradiction echo、different/bare quantityの non-overanswer、recall、adjunct/へ/30分、plain ni-drop destination recall、ni-drop/explicit length destination index、positive→negative correction replacementを pin。count negative、future negative、malformed numeral、negative-to-negative quantity correctionは honest fallback/non-mutationを pin。#1041/#1037/#599の旧 intentional fallback/fake stem pinは今回の coverage/index修正へ更新。event suite 1644 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはfinal write avg 7ms/query avg 59ms。host noiseは大きいが、target exact negative duration queryも30 request avg 66.6-88.9msに収まった。preではnegative duration memory自体がwriteされないためtarget direct pre/post比較は invalid；standard benchの既存pathでは regression evidenceなし、ai-chat #1043
- 検証メモ: UTC date rolloverで、bare weekday fixturesが同日には direction distinctionを持たないこと、`17日後` time queryが absolute `1月4日` memoryと衝突することが露出した。production semanticsではなく test brittleなので、weekday fixturesを dynamic non-today weekdayへ、multi-future assertionを unordered extra memoryを許す ordered block containmentへ修正した。
- 境界: negative duration/length movement quantity correction (`いや、3時間否測台行かなかった`) は correction machineryが length/intransitive中心のため honest fallbackのまま。negative count movement (`2回行かなかった`)、duration/count negative correction generally、unit conversion、quantity addition/removal、purpose movementの duration negative、timeless negative movement writeは残る。`30分`/`0.5時間` の単位換算はしない。destination名そのものが quantityで始まる rare nounは quantity優先で解釈する。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
log.write_text(s)
print('docs updated')
