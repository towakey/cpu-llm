from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1210: relative-clause subject inversion guard

- 問い: 連体節subject inversion(`母が作ったパンを食べた`)をclosureできるか。
- 発見: scan 217——explicit-subject reorderが連体節のが/に/でをmain clause subjectと誤認し、`作ったパンを母が食べた`(=母が食べた)の完全意味inversion、`借りた本を友達に読んだ`inversion、`駅で買ったパン`のadjunct再帰属を生成——write-ack lying最悪class(meaning inversion)。
- 設計: 構造判別——が/に/でsegment内に過去verb+名詞+をがあれば連体節(main clause subjectはsegment内に過去verbを持たない)。input guardでhonest-None化。私/僕/俺は既存drop機構が正処理(`私が作ったパンを食べた`→truthful parse)のためlookbehind除外、`母の作ったパン`(の-marked)はinversionしないため対象外。`母がパンを食べた`/`一人でパンを食べた`/`計測館でパンを食べた`等のmain-clause形状は全て無影響をpositive control確認。
- 検証: bools false 0(環境artifact除く)、全battery green。
- 境界: 連体節のtruthful coverage化(修飾節をattributive topicとして正索引)はrelative-clause設計級。`買ったパン`単独attributiveはsurface verbatim+複合keyで既存truthful。

'''
marker='## 2026-12-19 #1209:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1210 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1210: relative-clause subject inversion guard——`母が作ったパンを食べた`→`母が食べた`意味inversion(write-ack lying最悪class)を構造判別でhonest-None化。ai-chat #1210/idXXX\n'
marker2='- #1209:'
assert t.count(marker2)==1
t=t.replace(marker2,bullet+marker2,1)
h.write_text(t)
print('handover1210 updated')
