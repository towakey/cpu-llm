from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-18 #1075: purpose-form movement destination compound-index(映画を見に計測館に行った)
'''
assert s.count(marker)==1
entry='''## 2026-12-18 #1076: location adjunct compound-index+root fix 3件(計測館で映画を見た)

- 問い: `計測館で映画を見た`/`計測館で泳いだ`/`見るため`目的形が場所keyから辿れず`計測館の経験は？`否定するwrite-ack lyingを解消できるか。
- 設計: で-location/ため-destinationをcompound-index。echoはverbatimを返すのでtruthful。te-form/chain markerはfalse positive除外、chain surfaceはclause混在のため対象外。
- root発見3件: (1)correction guardがcompound-indexをmulti-eventと混同し訂正不能化→guardはchain-only `_core`に分離、(2)削除/rewriteがmain keyのみ更新しcompound keyに旧surface leak→全key掃除+再index、(3)`topic_for_event`がdict順先hitをprimary誤認→compound派生key除外で同定。query側occasion-は変換のwrite/query非対称も修正。
- 検証: game1076 fixture。event suite 1676 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、loc write 4.9ms vs 4.5ms、ai-chat #1076/id990
- 境界: chain surface内loc抽出(要clause分割)、instrumental `で`もindex(道具使用は真の出来事)、たり plain query entailment、design-level各件は残る。

'''
s=s.replace(marker,entry+marker,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
marker='''- #1075: purpose-form movement destination compound-index'''
assert s.count(marker)==1
bullet='''- #1076: location adjunct compound-index——`計測館で映画を見た`を場所keyへ。correction guard混同/compound leak/topic_for_event primary誤認のroot bug 3件修正 ai-chat #1076/id990
'''
s=s.replace(marker,bullet+marker,1)
old='たり memoryへのplain query entailment(object frame共通)、adjunct付きたり(`母と泳いだりした`はhonest-None)'
if old in s:
 s=s.replace(old,'chain surface内のloc抽出(要clause分割)、たり memoryへのplain query entailment(object frame共通)、adjunct付きたり(`母と泳いだりした`はhonest-None)',1)
p.write_text(s)
print('docs1076 inserted')
