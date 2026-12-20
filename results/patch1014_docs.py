from pathlib import Path

log = Path('docs/research-log.md')
text = log.read_text()
entry = '''## 2026-12-17 #1014: 持って transport variants(持って行く/持ってくる/持って行ってくる)

- 問い: #1013 residual の `持って` transport variants——explicit/wo-drop の positive/negative、simple/round-trip te-come を連れて系と同じ truthfulness で開けるか
- 発見: explicit positive `傘を持って行った` は broad object parser で既に通るが、`連れて行く` と同じ pseudo topic `行き` への二重 index corruption があった。negative `持って行かなかった` は mixed-polarity chain guard に遮断されていた。simple/round-trip negative は explicit object なら既存 parser で通った。一方 `持ってきました` は positive te-ki collapse が impossible `持っました` を生成し、そのまま canonical へ保存される latent corruption だった。wo-drop は lexicon 未登録で全落ちし、base `傘持ちませんでした` は proper negative parse がないため positive fallback に steal され、nonsense topic `傘持ちませんで` を返していた
- 設計: transport compound chain recognition を `連れて` から `持って` へ拡張し、mixed-polarity guard exemption と `行き` stem 非index化を共有する。`持ってきました` は positive te-ki collapse contract の core polite `持ちました` へ targeted normalization する。drop-wo lexicon に base `持った/持ちました`、transport/simple/round-trip positive forms を追加し、#1013 の irregular `てき→てこなかった` derivation を reuse する。病院-ending destination fusion guard も `持って` transport へ拡張する
- 検証: game1014 fixture(雨傘/折り畳み傘/水筒/弁当箱/工具箱/救急箱/懐中電灯/携帯扇風機/保温瓶/防災袋/非常食/お守り/星図——insertion 前 grep 0)。explicit/wo-drop casual/polite positive/negative write が canonical memory へ乗り、exact/timeless/cross-register query へ echo。simple positive te-ki は core `持った/持ちました` echo、negative は exact surface 維持。round-trip positive は base positive query への stronger-memory entailment echo、round-trip/simple negative の base query は honest fallback。base negative `保温瓶持ちませんでした` は nonsense topic ではなく exact canonical になることを pin。bare positive correction、round-trip negative inverse correction、simple te-come negative→positive correction(core `持った` collapse)、`行き` index 非混入、`猫病院持って行った` reject を pin
- 検証: event suite 1615 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms
- 境界: 他 godan っ-te object verb の polite te-ki normalization(`買ってきました` 等)は closed targeted forms 外。未来 wo-drop transport plan、`持って来た` 表記揺れ、transportable-object animacy の一般分類は residual。`送って行く`/`運んで行く` 等の他 transport verbs は未展開

'''
marker = '## 2026-12-17 #1013: wo-drop/fused transport negative(子供連れて行かなかった/連れて行ってこなかった)\n'
assert text.count(marker) == 1
text = text.replace(marker, entry + marker, 1)
log.write_text(text)

hand = Path('docs/handover.md')
text = hand.read_text()
old = '- backlog: `持って` transport variants と未来 wo-drop transport plan(`明日双子連れて行ってくる`)、`連れて来た` 表記揺れは残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
new = '- backlog: 未来 wo-drop transport plan(`明日双子連れて行ってくる`)と `連れて来た`/`持って来た` 表記揺れ、他 godan te-ki polite normalization(`買ってきました` 等)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '- #1013: wo-drop/fused transport——`子供連れて行った/行かなかった/行ってきた/行ってこなかった` 開通。irregular te-come negative derivation と `猫病院` fusion guard も closure ai-chat #1013/id925\n'
new = '- #1014: 持って transport——`傘持って行った/行かなかった/持ってこなかった/行ってこなかった` 開通。`持ってきました`→`持ちました` normalization と base negative steal も closure\n' + old
assert text.count(old) == 1
text = text.replace(old, new, 1)
hand.write_text(text)
print('docs patched')
