from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1058: negative duration suru write exact scope(昨日2時間確認しなかった)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1059: negative suru quantity correction(いや、3時間確認しなかった / いや、3時間だけ)

- 問い: #1058残件だった negative suru quantity correction(`昨日2時間確認しなかった`→`いや、3時間確認しなかった` / `いや、3時間だけ`)を target replacementへ開通できるか。
- 発見: negative correction pipelineは intransitive/movement/objectの negative quantity target branchを持つが suruはなく、bare duration correction chainも suru partsを認識しなかった。suru negative memoryの shapeは `time+adjunct+quantity+topic+negative_action` で、intransitiveと同じ prefix quantity配置のため `split_event_action_quantity` がそのまま使えた。
- 設計: `negative_duration_quantity_suru_event_parts` helperを追加し、negative correction pipelineの input parseへ `suru_event_action_parts`、target branchへ negative suru、bare duration correction chainへ suru partsを追加。same topic/time/action/adjunctの single-date negative targetだけを strict duration同士で replacementし、target register/time/adjunct/clockを保つ。count/length/malformed numeral、wrong time/action/adjunctは開けない。
- 検証: game1059 fixture(deepcopy isolation。確認/練習は fixed stem lexicon nounで static grep 0にできない既存例外)。full-action/bare `だけ`、polite cross-register両方向、explicit same-time、kanji/fullwidth/30分、adjunct drop/same/wrong、clock preservation、replacement後の new exact query echo/old query fallback/positive same-quantity contradiction echo/recallを pin。wrong time/action/adjunct、count、length、malformed、same-quantity noopは non-mutation/fallbackを pin。event suite 1660 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm)は full-action correction avg 132.1ms、bare correction avg 117.1ms。object negative control avg 47.6msより高いが negative pipeline surrogate scan cost(#1058 backlog)と同根でCPU実用範囲、ai-chat #1059/id973
- 境界: positive inverse(`いや、3時間確認した`)は independent positive writeで negative memoryと矛盾併存する残件(#1050でobjectはclosure)。positive targetへの polarity+quantity simultaneous correction、negative length/count suru、unit conversionは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1058: negative duration suru write exact scope'''
assert s.count(marker)==1
bullet='''- #1059: negative suru quantity correction——`昨日2時間確認しなかった`→`いや、3時間確認しなかった`/`いや、3時間だけ` を target replacementへ開通。polite/notation/30分/adjunct/clock closure。positive inverse矛盾併存と positive target polarity+quantity simultaneousは残る ai-chat #1059/id973
'''
s=s.replace(marker,bullet+marker,1)
p.write_text(s)
print('docs1059 inserted')
