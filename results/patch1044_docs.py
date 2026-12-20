from pathlib import Path

handover=Path('docs/handover.md')
s=handover.read_text()
s=s.replace('negative count quantity、quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative duration/count correction は残る','negative count quantity、quantity addition/removal、unit conversion、pre-object/objectless counter ambiguity、negative count correction、movement polarity+quantity simultaneous correction は残る',1)
s=s.replace('negative duration/count correctionとnegative count quantityは残る ai-chat #1043/id955','negative count correction/quantityとmovement polarity+quantity simultaneous correctionは残る ai-chat #1043/id955',1)
s=s.replace('negative duration/count correctionとnegative count quantityは残る ai-chat #1042/id954','negative count correction/quantityは残る ai-chat #1042/id954',1)
s=s.replace('negative duration/count correctionとnegative count quantityは残る ai-chat #1041/id953','negative count correction/quantityは残る ai-chat #1041/id953',1)
s=s.replace('unit conversionとnegative duration/count correction、negative count quantityは残る ai-chat #1040/id952','unit conversionとnegative count correction/quantityは残る ai-chat #1040/id952',1)
marker='- #1043: negative duration movement exact scope——'
entry='- #1044: negative movement quantity correction——`昨日2時間否訂台行かなかった`→`いや、3時間否訂台行かなかった` を independent write/fallbackではなく target quantity replacementへ開通。duration+length、explicit/ni-drop、cross-register、adjunct、へ、fullwidth/multi-kanjiも closure。cross-type、quantity addition、count、malformed、time mismatch、same-quantity noop、movement polarity+quantity simultaneous correctionはhonest fallback。negative count correction/quantityは残る ai-chat #1044\n'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
handover.write_text(s)

log=Path('docs/research-log.md')
s=log.read_text()
marker='## 2026-12-18 #1043: negative duration movement exact scope(昨日2時間否測台行かなかった)\n'
entry='''## 2026-12-18 #1044: negative movement quantity correction(いや、3時間否訂台行かなかった)

- 問い: #1043残件だった negative duration movement quantity correction (`昨日2時間否訂台行かなかった`→`いや、3時間否訂台行かなかった`) を、independent writeや polarity deleteではなく既存 negative movement memory の quantity replacement として開通できるか。
- 発見: correction inputは timelessでも correction contextが `昨日` を補って parseできていたが、negative quantity branchが `intransitive_event_action_parts` がある入力だけに入り、movement input (`に行かなかった`) は branch外で落ちていた。target側も negative length quantity helperが intransitive専用で、movement memoryを quantity-bearing negative targetとして認識しなかった。
- 設計: negative movement targetを `movement_event_action_parts`+leading quantityで認識し、input側 movement parseがある場合も negative quantity branchへ入れる。same topic/time/action surface(register cross-match)/adjunctと、quantity unit class一致(duration同士またはlength同士)を要求してから `duration_replaced_event_text` で quantityだけ置換する。input adjunctなしは既存 correction慣習通り target adjunct維持の弱い証拠として扱い、adjunct不一致や particle不一致は拒否する。cross-type (`2時間`→`30メートル`)、quantity addition、count、malformed numeral、time mismatch、same-quantity noop、positive targetへの polarity+quantity同時変更は開けない。
- 検証: game1044 fixture(deepcopy isolation、否訂台は insertion 前 grep 0)。duration/length、explicit time+explicit particle、kanji/fullwidth notation、polite old/input cross-register、adjunct same/drop、へ-particle replacement、corrected exact query/recallと old-query non-echoを pin。adjunct mismatch、particle mismatch、cross-type、quantity addition、time mismatch、same quantity、count、malformed、positive targetへの polarity+quantity同時変更は non-mutationを pin。positive target same-quantity negative correctionは既存closureを維持。#1043の negative-to-negative quantity correction pinは今回の意図的coverageとして replacement期待へ更新。event suite 1645 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU latency benchmarkはwrite avg 10ms/query avg 11ms。target negative movement quantity correctionは30 request avg 17.7ms (min 15.6/max 34.1)、ai-chat #1044
- 境界: negative count movement write/correction、negative duration/count correction generally outside movement、unit conversion、quantity addition/removal、positive targetへの polarity+quantity simultaneous correction、purpose movementの duration negative、timeless negative movement writeは残る。`30分`/`0.5時間` の単位換算はしない。correction input adjunct省略は target adjunctを保存し、adjunct削除とは解釈しない。

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
log.write_text(s)
print('docs updated')
