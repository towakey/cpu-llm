from pathlib import Path

log = Path('docs/research-log.md')
text = log.read_text()
entry = '''## 2026-12-17 #1011: transport negative movement(連れて行かなかった/連れてこなかった)

- 問い: `子供を連れて行かなかった`/`連れて行きませんでした` が honest-None で、既存の `連れてこなかった` 系と非対称な問題を閉じられるか
- 発見: `連れてこなかった` は negative object parser で既に write/query 可能だった。`連れて行かなかった` は parser 自体も通るのに、先立つ mixed-polarity te-chain guard が `連れて`+`行かなかった` を `見て寝なかった` と同じ mixed chain と誤認して遮断していた。さらに positive を含む `連れて行く` compound が pseudo intransitive topic `行き` へも二重 index され、別 object memory まで exact query へ混線 echo する latent corruption を probe で踏んだ。duplicate index がある状態では correction lifecycle も正しく解決しなかった
- 設計: `連れて`+行く の closed past/negative forms を single transport compound として扱う。mixed-polarity chain guard だけはこの compound を exempt し、event_compound_topics でも `行き` stem への chain index を作らない。objectless `行った？` への entailment は exact-action contract 上設けず、transport event は object key にだけ残す
- 検証: game1011 fixture(盲導犬/保護猫/飼い犬/甥/姪/老犬——insertion 前 grep 0)。casual/polite write が exact/timeless/cross-register query へ echo。`連れてこなかった` も exact/polite cross/timeless で regression pin。wrong time と base action(`連れなかった`)は honest fallback、positive query への negative contradiction echo は維持。bare/full positive correction と negative inverse correction の index replacement を pin。`映画を見て寝なかった` は引き続き reject、`行き` key に transport event が混入しないことも pin
- 検証: event suite 1612 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 11ms
- 境界: wo-drop transport negative(`子供連れて行かなかった`)、compound round-trip(`連れて行ってこなかった`)、`持って行かなかった`/`連れて来なかった` 表記揺れは residual。一般 te-chain entailment を objectless movement query へ戻す設計は採用していない

'''
marker = '## 2026-12-17 #1010: directional te-come negative movement(入って/帰って/出てこなかった)\n'
assert text.count(marker) == 1
text = text.replace(marker, entry + marker, 1)
log.write_text(text)

hand = Path('docs/handover.md')
text = hand.read_text()
old = '- backlog: transport negative(`連れて行かなかった`/`連れてこなかった`)と compound round-trip(`連れて行ってこなかった`)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
new = '- backlog: compound round-trip transport(`連れて行ってこなかった`)と wo-drop transport negative(`子供連れて行かなかった`)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '- #1010: directional te-come negative——`入って/帰って/出てこなかった` 開通。godan polite te-ki normalization(`入ってきました`→`入りました`)も修正 ai-chat #1010/id922\n'
new = '- #1011: transport negative——`連れて行かなかった` 開通。`連れてくる` compound の `行き` stem 二重 index corruption と correction lifecycle も closure\n' + old
assert text.count(old) == 1
text = text.replace(old, new, 1)
hand.write_text(text)
print('docs patched')
