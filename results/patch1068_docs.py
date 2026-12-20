from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1067: after-particle movement quantity reorder(昨日測時台に2時間行った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1068: duration/length unit-equivalent quantity scope key(1時間=60分、1m=100cm)

- 問い: `昨日60分映画を見た` memoryが `昨日1時間映画を見た？` でechoしないunit conversion gapを閉じられるか。
- 発見: intransitive/suru frameのpositive queryはquantity不一致でもechoするleniencyが意図的設計(echoはverbatim真値surfaceを返すのでtruthful、hard rejectは存在する経験を否定するlying class)。strict照合はobject frame positive照合とnegative exact scopeの2経路のみ。
- 設計: `quantity_notation_scope_key`をcanonical value keyへ。durationは整数tenths-of-minute、lengthは整数micrometer。`時間半`+30min/`分半`+30secも整数でexact。非等価値は不一致のまま。count/個/杯等のnon-convertible unitはnotation正規化のみで無変更。correction replacementはscope key不使用で不変。
- 検証: game1068 fixture(deepcopy isolation)。event suite 1668 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49。CPU bench(warm): cross-unit query avg 6.1ms vs same-unit control 6.3ms、cost差なし、ai-chat #1068/id982
- 境界: count after-particle、count quantity addition/removal、negative count quantity/correction、intransitive/suru positive queryのquantity leniency再評価、pre-object/objectless counter ambiguity、object negative adjunct entailment scopeは残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1067: after-particle movement quantity reorder'''
assert s.count(marker)==1
bullet='''- #1068: duration/length unit-equivalent scope key——`1時間`/`60分`、`1m`/`100cm`等をcanonical value keyで同一quantity claimとして照合。object frame/negative exact scope開通 ai-chat #1068/id982
'''
s=s.replace(marker,bullet+marker,1)
old='negative count quantity、count quantity addition/removal、count after-particle movement、unit conversion、pre-object/objectless counter ambiguity、negative count correction、object negative adjunct entailment scope は残る'
if old in s:
 s=s.replace(old,'negative count quantity、count quantity addition/removal、count after-particle movement、intransitive/suru positive query quantity leniency再評価、pre-object/objectless counter ambiguity、negative count correction、object negative adjunct entailment scope は残る',1)
p.write_text(s)
print('docs1068 inserted')
