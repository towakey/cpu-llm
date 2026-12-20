from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''- backlog: 未来 wo-drop transport plan(`明日双子連れて行ってくる`)と `連れて来た`/`持って来た` 表記揺れ、他 godan te-ki polite normalization(`買ってきました` 等)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
new='''- backlog: `連れて来た`/`持って来た` 表記揺れ、他 godan te-ki polite normalization(`買ってきました` 等)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''- #1014: 持って transport——`傘持って行った/行かなかった/持ってこなかった/行ってこなかった` 開通。`持ってきました`→`持ちました` normalization と base negative steal も closure ai-chat #1014/id926
'''
new='''- #1015: future wo-drop transport plan——`明日双子連れて行ってくる`/`防寒着持って行ってきます` 開通。長 object polite query の fused-length gap と wo-drop nominal cancellation(`Vるのやめた`)も closure ai-chat #1015/idXXX
- #1014: 持って transport——`傘持って行った/行かなかった/持ってこなかった/行ってこなかった` 開通。`持ってきました`→`持ちました` normalization と base negative steal も closure ai-chat #1014/id926
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
marker='''## 2026-12-17 #1014: 持って transport variants(持って行く/持ってくる/持って行ってくる)
'''
entry='''## 2026-12-17 #1015: future wo-drop transport plan(明日双子連れて行ってくる)

- 問い: #1013/#1014 で past/negative transport は開いたが、未来 plan の wo-drop transport(`明日双子連れて行ってくる`/`明日傘持って行ってきます`)が honest-None のまま残る問題を閉じられるか
- 発見: write 側は drop-wo future lexicon 未登録だけで開いたが、query 側に2つの構造 gap があった。generic future yes/no parser は wo-drop object を verb へ融合させたまま effective length 11 で切るため、`弁当箱持って行ってきますか？`(12 chars)だけ parse 不能だった。さらに wo-drop nominal cancellation(`明日双子連れて行ってくるのやめた`)は topic/action boundary を lexicon 無しに決められず、plan が残ったまま honest fallback になっていた。probe では write regex を query へ流用すると疑問符なし write statement まで query parse し、`はい。` が `その予定は覚えていません。` へ反転する重大 regression も踏んだ
- 設計: `連れて/持って` の simple/round-trip future forms を drop-wo future lexicon へ追加し、write canonical を `XをVる予定` / polite surface へ揃える。query は write regex ではなく疑問符必須の dedicated strict regexで topic/action boundary を lexicon longest-first に決める——これにより長 object+compound action でも object filter 付き exact-action matching へ乗る。cancellation は同じ lexicon boundary を使う nominal-cancel regex を追加し、`XをVるのやめた` だけでなく particleless `XVるのやめた` でも exact plan delete へ到達させる。transport masu compounds は purpose stem ではないので `PURPOSE_MASU_STEMS` 導出から `て` 含有 action を除外し、`連れて行きに行く` 系の false stem 化を防ぐ
- 検証: game1015 fixture(幼児/保護児/寝袋/防寒着/幼犬/防寒具/子牛/保存食/影絵芝居——insertion 前 grep 0)。casual/polite simple/round-trip write が exact/timeless/cross-register query へ echo。wrong time は honest denial、疑問符なし write statement が query parse されないことを pin。explicit cancellation 後の rewrite、particleless cancellation、repeat cancellation fallback、garbage key 非生成を index state で pin。一般 object plan の `影絵芝居見るのやめた` も closure
- 検証: event suite 1616 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 11ms
- 境界: `連れて来た`/`持って来た` 表記揺れ、他動詞の godan te-ki polite normalization は residual。round-trip future から base `連れて行く` への entailment は exact-action contract 外。adjunct/同伴者付き future query の意味論、cancellation の曖昧複数候補解決は対象外

'''
assert s.count(marker)==1
s=s.replace(marker,entry+marker,1)
p.write_text(s)
print('docs patched')
