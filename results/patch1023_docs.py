from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='## 2026-12-17 #1022: length quantity units(25メートル泳いだ)\n'
entry='''## 2026-12-17 #1023: positive-to-positive quantity correction(いや、50メートル泳いだ)

- 問い: `昨日25メートル泳いだ` の直後に `いや、50メートル泳いだ` / `いや、50メートルだけ` と言う自然な quantity correction を、timeless duplicate を作らず surface replacement へ閉じられるか
- 発見: full-action form は correction target に一致せず positive-correction fallback で timeless `50メートル泳いだ` を追加し、元の `昨日25メートル泳いだ` と二重共存していた。bare form は length unit が correction unit 未登録で honest fallback。さらに length unit を generic quantity correction へ入れると `cm/センチ/キロ` が measurement correction(`身長170cm`/`体重58kg`)と unit collision し、specific measurement handler より先に generic handlerへ入る precedence regression が設計上必要だった。probe では negative quantity(`昨日25メートル泳がなかった`)が wrong key `25メートル泳` に書かれ bare negative query へ届かない既存 corruption も再確認したが、negative polarity scope は本件外
- 設計: bare surface-quantity replacement の unit family を length へ拡張し、object/intransitive 等の既存 replacement helper を reuse する。full-action form は conservative な intransitive 限定 correction として追加する——one live discourse target、same topic、same action surface family、same/omitted time、same/omitted adjunct、both sides numeric duration/length quantity、single-date target のときだけ quantity slot を replacement し、time/count/date/order metadata を引き継ぐ。input quantityなし/target quantityなし/multi-date/negative/future は fallback contract に残す。measurement-specific correctionは generic quantity replacementより前へ移し、`171cmだった` が measurement eventを壊さないことを pin する
- 検証: game1023 fixture(deepcopy isolation、補修紐/身長は insertion 前 grep 0)。full timeless/explicit-time correction、bare `だけ/だった` correction、m unit、adjunct inheritance(`母と`維持)、potential surface維持(`泳げた`)、duration correction(`3分間`→`1時間`)、object length counter(`補修紐を2メートル買った`→`3メートル`)、measurement precedence(`身長170cm`→`171cm`)を index state と query echo で pin。event suite 1624 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 8ms/query avg 15ms(repeat query 12-15ms、初回noiseあり)
- 境界: full-action quantity correction は intransitive のみ。object/movement/suru の full-action form、quantity addition/removal、mismatch action/time の supersede、`3回走った` count correction、negative quantity write/correction、unit conversion は残る。negative quantity wrong-key corruptionは次候補の corruption backlog

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
p=Path('docs/handover.md')
s=p.read_text()
old='length quantity unit は #1022 closure、positive-to-positive quantity correction は残る\n'
new='length quantity unit は #1022 closure、positive-to-positive quantity correction は intransitive full-action+bare replacement closure。negative quantity wrong-key corruption と object/movement/suru full-action quantity correction は残る\n'
assert s.count(old)==1
s=s.replace(old,new,1)
old='- #1022: length quantity units——`25メートル泳いだ`/`100センチ走った` の object化 corruption を closure。unit conversion/quantity correction は残件 ai-chat #1022/id934\n'
new='''- #1023: positive-to-positive quantity correction——`いや、50メートル泳いだ`/`いや、50メートルだけ` が timeless duplicate ではなく surface replacement へ開通。negative quantity corruption は残件
''' + old
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('docs patched template')
