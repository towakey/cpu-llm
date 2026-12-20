from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1074: intransitive/suru たり-listing write(昨日泳いだりした)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1075: purpose-form movement destination compound-index(映画を見に計測館に行った)

- 問い: `映画を見に計測館に行った`がobject keyのみでdestinationから辿れず`計測館の経験は？`否定するwrite-ack lyingを解消できるか。
- 意味発見: purpose達成は不確かだがgoing自体はsurfaceがassertする。従来は不確かな側にのみindexし確実な側を落とす逆転だった。
- 設計: event_compound_topicsでdestination抽出しverbatim surfaceをdestination key下にもindex。echoはverbatimを返すためtruthful。positive/negative/future予定/round-trip全variant。
- 検証: game1075 fixture(deepcopy isolation)。event suite 1675 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、write 4.6ms vs control 4.4ms、ai-chat #1075/id989
- 境界: たり plain query entailment、adjunct付きたり、negative count movement write、count lifecycle根本、design-level各件は残る。これで#1073 scan matrixの3件はclosure。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1074: intransitive/suru たり-listing write'''
assert s.count(marker)==1
bullet='''- #1075: purpose-form movement destination compound-index——`映画を見に計測館に行った`をdestination keyにもindex。#1073 scan 3件closure ai-chat #1075/id989
'''
s=s.replace(marker,bullet+marker,1)
old='purpose-form movement destination compound-index欠落(`映画を見に計測館に行った`→`計測館の経験は？`否定)、たり memoryへのplain query entailment'
if old in s:
 s=s.replace(old,'たり memoryへのplain query entailment',1)
p.write_text(s)
print('docs1075 inserted')
