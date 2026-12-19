from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
entry='''## 2026-12-19 #1211: te-manner movement particle strip

- 問い: te-manner movement fusion(`歩いて学校に行った`)をcoverage化できるか。
- 発見: scan 217——`歩いて学校に行った`→junk key`歩いて学校`、`走って計測館に行った`→`走って計測館`のwrite-ack lying corruption。に/へ-marked movement frameにmanner slot不在で、で-ending manner(`泳いで`)はplace patternの accidentで正処理されるが、て-ending(歩いて/走って)は融合。一方casual ni-drop frame(`歩いて学校行った`)はfull manner list保持で正しくcanonical化し、surfaceににを再挿入する。
- 設計: normalizeでparticle strip変換——`歩いて/走って+destination+に/へ+movement verb`のに/へを剥がしni-drop frameに乗せる。canonical surfaceはに再挿入されるため意味保存round trip。lookaheadはpast/future/negative全movement verbに拡張し、negative(`行かなかった`)/future(`行く`/`行きます`)も開通。destination-less(`歩いて行った`)/object frame(`歩いてパンを食べた`)は非該当で無影響。
- 検証: bools false 0(環境artifact除く)、全battery green。
- 境界: 他て-manner語(走って以外——`飛んで`/`転がって`等)は未対応。車で/自転車で等ので-endingはplace pattern経由で既存開通。

'''
marker='## 2026-12-19 #1210:'
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('log1211 updated')
h=Path('docs/handover.md')
t=h.read_text()
bullet='- #1211: te-manner movement particle strip——`歩いて学校に行った`junk key fusionをni-drop frame乗せ換え変換でcoverage化(past/future/negative開通)。ai-chat #1211/idXXX\n'
marker2='- #1210:'
assert t.count(marker2)==1
t=t.replace(marker2,bullet+marker2,1)
h.write_text(t)
print('handover1211 updated')
