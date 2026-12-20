from pathlib import Path

log = Path('docs/research-log.md')
text = log.read_text()
entry = '''## 2026-12-17 #1010: directional te-come negative movement(入って/帰って/出てこなかった)

- 問い: #1009 residual の movement te-come negative——`部屋に入ってこなかった`/`家に帰ってこなかった`/`部屋から出てこなかった` が honest-None のまま残る問題を閉じられるか
- 発見: negative surrogate に3動詞の polarity pair がないだけで、movement write/query 構造自体は reuse できた。ただし correction lifecycle probe で normalization の latent bug を踏んだ——positive directional te-ki は core positive へ畳む設計だが、godan っ-te polite の `入ってきました`/`帰ってきました` を単純 suffix replacement すると impossible `入っました`/`帰っました` になり、full correction `いや、入ってきました` が honest fallback へ落ちていた
- 設計: movement negative lexicon に `入ってこなかった`/`帰ってこなかった`/`出てこなかった` と polite pair を追加。positive surrogate は canonical core(`入った`/`帰った`/`出た`)でよい——positive directional te-ki は既存 contract で core event へ畳む一方、negative surface は exact に保存し、plain negative(`入らなかった`)とは混同しない。normalization では入/帰の polite te-ki だけ先に正しい masu stem(`入りました`/`帰りました`)へ畳み、full correction と positive write を core canonical へ載せる
- 検証: game1010 fixture(北坑道/山荘/地下倉庫/西坑道/東坑道/湖畔荘/地下書庫——exact-string pin で collision 回避)。casual/polite write が exact/timeless/cross-register query へ echo。wrong time、plain negative、wrong particle(に/から)は honest fallback。positive query への negative contradiction echo は維持。bare/full correction の双方向 polarity replacement を index state で pin——full positive correction は directional nuance を落とした core canonical(`入りました`)を保存する
- 検証: event suite 1611 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 15ms
- 境界: `連れて行ってこなかった` は positive frame 自体がなく、連れて行く/連れてくる transport negative は object schema を要するため不採用(negative result)。一般 object verb の godan te-ki polite normalization(`買ってきました`)は今回の movement closed forms 外。`持ってこなかった`/`連れてこなかった` の fused transport coverage は residual

'''
marker = '## 2026-12-17 #1009: fused negative round-trip purpose movement(映画見に行ってこなかった)\n'
assert text.count(marker) == 1
text = text.replace(marker, entry + marker, 1)
log.write_text(text)

hand = Path('docs/handover.md')
text = hand.read_text()
old = '- backlog: 他 movement round-trip negative(`入ってこなかった`/`連れて行ってこなかった`)の fused coverage は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
new = '- backlog: transport negative(`連れて行かなかった`/`連れてこなかった`)と compound round-trip(`連れて行ってこなかった`)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '- #1009: fused negative round-trip——`映画見に行ってこなかった` 開通。te-くる negative cross-register equivalence も補強 ai-chat #1009/id921\n'
new = '- #1010: directional te-come negative——`入って/帰って/出てこなかった` 開通。godan polite te-ki normalization(`入ってきました`→`入りました`)も修正\n' + old
assert text.count(old) == 1
text = text.replace(old, new, 1)
hand.write_text(text)
print('docs patched')
