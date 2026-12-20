from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1073: postposed wo-drop suru quantity reorder(昨日確認3回した)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1074: intransitive/suru たり-listing write(昨日泳いだりした)

- 問い: `泳いだりした`/`確認したりした`のfake topic corruption(`泳いだり`/`確認したり`)を解消できるか。
- 設計: たり-formは非網羅列挙だがactivity発生はassertするため、verbatim surfaceを正しいactivity topic下へindex(object frame既存たり設計と整合)。write専用branch+query側lexicon登録。plain queryは両frameでhonest fallbackの一貫設計。chained/未知verbはhonest-None。
- 実装注意: 初版は`りした`形状のみでmatchし`荷造りした`等り-ending suru nounを破壊(game819 pin conflictで検出)。stem末尾た/だ限定で解消。
- 検証: game1074 fixture(deepcopy isolation)。event suite 1674 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、ai-chat #1074/id988
- 境界: たり memoryへのplain query entailment(object frame共通)、adjunct付きたり、purpose-form movement destination compound-index欠落、count lifecycle根本、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1073: postposed wo-drop suru quantity reorder'''
assert s.count(marker)==1
bullet='''- #1074: intransitive/suru たり-listing write——`泳いだりした`のfake topic corruptionを正しいactivity topic下へ。`りした`形状overreachで`荷造りした`を破壊しかけたのをstem末尾た/だ限定で修正 ai-chat #1074/id988
'''
s=s.replace(marker,bullet+marker,1)
old='purpose-form movement destination compound-index欠落(`映画を見に計測館に行った`→`計測館の経験は？`否定)、intransitive たり-form fake topic corruption(`泳いだりした`)、negative count movement write'
if old in s:
 s=s.replace(old,'purpose-form movement destination compound-index欠落(`映画を見に計測館に行った`→`計測館の経験は？`否定)、たり memoryへのplain query entailment(object frame共通)、adjunct付きたり(`母と泳いだりした`はhonest-None)、negative count movement write',1)
p.write_text(s)
print('docs1074 inserted')
