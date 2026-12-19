from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-18 #1200: composite/decimal duration

- 問い: composite duration(`1時間45分`)のcorruptionをclosureできるか。
- 発見: scan 185——`昨日1時間45分泳いだ`→key`4`+nonsense surface`昨日4を1時間泳いだ`、`昨日2時間30分泳いだ`→key`3`、`昨日1時間45分映画を見た`→reordered garbage`45分1時間見た`。quantity machineryがcomposite境界でdigit-splitするsystematic corruption。decimal`2.5時間`も同class(`2.` key+garbage)。
- 設計: 意味保存のminute conversion——`X時間Y分`→`(60X+Y)分`をnormalize層で算術変換(`1時間45分`→`105分`)。単位変換哲学(#1068の`60分`=`1時間`等価照合)と整合し、correction/count/negative/future機構に無償compose(probe検証済み)。decimal`.5時間`は`時間半`に正確変換、他decimal(`2.3時間`)はdigit-split corruptionになるためhonest-None guard。minutes>=60のmalformed inputは変換skip。
- 検証: 1799 bools false 0、全battery green。
- 境界: `歩`counter(`2万歩歩いた`)はquantity machinery未対応でhonest-None維持——登録試みたが`1万歩散歩した`fusionが残るためrevert、backlog観察点。`5ページ`はcounter未登録で`5ページを読んだ`insertion——日本語としてvalidでtruthfulだがcount照合外。habitual+quantity(`毎日1時間半走った`)はhonest-None(pre-existing boundary)。

'''
marker='## 2026-12-18 #1199:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log updated')

h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1200: composite/decimal duration——`1時間45分`のdigit-split corruption(`45分1時間見た`等)を意味保存minute conversion(`105分`)でclosure、correction/negative/futureに無償compose。`.5時間`→`時間半`正確変換、他decimal honest-None guard。境界: 歩counter/ページcounter未対応。ai-chat #1200/idXXX\n'
lines=t.split('\n')
for i,l in enumerate(lines):
    if l.startswith('- #1199:'):
        lines.insert(i,bullet)
        break
h.write_text('\n'.join(lines))
print('handover updated')
