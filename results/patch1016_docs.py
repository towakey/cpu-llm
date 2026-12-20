from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: `連れて来た`/`持って来た` 表記揺れ、他 godan te-ki polite normalization(`買ってきました` 等)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
new='''- backlog: 他 godan te-ki polite normalization(`買ってきました` 等)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''- #1015: future wo-drop transport plan——`明日双子連れて行ってくる`/`防寒着持って行ってきます` 開通。長 object polite query の fused-length gap と wo-drop nominal cancellation(`Vるのやめた`)も closure ai-chat #1015/id927
'''
new='''- #1016: transport 来 orthography——`連れて来た`/`持って来る` 系を standard くる surface へ canonicalize。negative/future/correction/cancellation も cross-orthography 到達 ai-chat #1016/idXXX
- #1015: future wo-drop transport plan——`明日双子連れて行ってくる`/`防寒着持って行ってきます` 開通。長 object polite query の fused-length gap と wo-drop nominal cancellation(`Vるのやめた`)も closure ai-chat #1015/id927
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-17 #1015: future wo-drop transport plan(明日双子連れて行ってくる)
'''
entry='''## 2026-12-17 #1016: transport 来 orthographic variants(連れて来た/持って来る)

- 問い: `連れて来た`/`持って来た` の漢字表記が、既存ひらがな auxiliary surface(`連れてきた`/`持ってくる`)と別 memory として分かれ、wo-drop では write 自体が落ちる表記揺れを閉じられるか
- 発見: explicit `を` 付き past は generic object parser が漢字 surface のまま保存するため write-ack はあるが、ひらがな query と canonical が一致しない分断 memory だった。wo-drop positive/negative/future は lexicon 未登録で honest-None。漢字 `来` は negative/future で stem が変わる(`来なかった→こなかった`、`来る→くる`)ため単純文字置換では不正。さらに future yes/no parser は normalize_event_text を通らないので、write が正規化されていても orthographic query 側だけ generic fused parse へ落ちる gap があった
- 設計: transport compound 限定の orthography normalizer を追加し、`連れて/持って(+行って)+来` の ending ごとに正しいくる系 surface へ写す(`来た→きた`、`来ました→きました`、`来なかった→こなかった`、`来ませんでした→きませんでした`、`来る→くる`、`来ます→きます`)。normalize は positive te-ki collapse より前に置くため、simple te-come positive は既存 contract 通り core `連れた/持った` へ畳み、round-trip `行って来た` は exact round-trip を保つ。future yes/no parser でも同じ narrow normalizer だけを適用し、full normalization の副作用は入れない
- 検証: game1016 fixture(幼鳥/雛鳥/子鹿/若犬/仔鹿/子羊/子馬/保温袋/救急袋/防寒帽/非常灯/乾燥食/仔山羊——insertion 前 grep 0)。simple/round-trip positive、negative、polite negative、future、cross-orthographic exact/timeless/polite query が canonical echo。`持って来ました` は core `持ちました`、round-trip correction `いや、連れて行って来なかった` は standard negative canonical、future orthographic cancellation `行って来るのやめた` は exact plan delete を pin
- 検証: event suite 1617 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms
- 境界: standalone movement `行って来た` と一般 object verb の `買って来た` 系は対象外。simple positive te-come が core event へ畳まれるのは既存 contract で、directional nuance は残さない。`連れて来たい` 等の desire/complex form は orthography normalize されても parser coverage は従来通り

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs patched')
